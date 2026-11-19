"""Underworld (rules/underworld.md): corruption, identifying and excavating underground tokens.

Before this module the bots read none of it: a card's "+1 corruption" (-1 VP at game end) and its
"excavate 2" both scored 0, the Excavate standard project counted as "+2 M€", and excavation spaces
were picked with the Mars city/greenery logic, which knows nothing about tokens.

Game view fields (server SpaceModel / PublicPlayerModel): a Mars space may carry
`undergroundResource` (the token, once identified) and `excavator` (the colour that dug it);
a player carries `underworldData` = {corruption, tokens, ...}.
"""
import re

AVG_TOKEN = 3.5     # M€-now of an unknown token (the bag is mostly 1-2 resources, some production/TR)
IDENTIFY = 0.6      # seeing a token is worth a little: it steers our next excavation


def corruption(p):
    u = p.get("underworldData") or {}
    return int(u.get("corruption") or p.get("corruption") or 0)


def corruption_cost(st):
    """M€-now cost of 1 corruption: -1 VP at game end, softened because it can be spent later
    (blocking attacks, cards that pay out for it)."""
    return 0.85 * st.mc(1.0)


def token_value(st, tok):
    """M€-now value of claiming an underground token, from its server name ('steel2', 'mcprod1'...)."""
    if not tok:
        return AVG_TOKEN
    if isinstance(tok, dict):
        tok = tok.get("token") or tok.get("name") or ""
    t = str(tok).lower()
    if t in ("nothing", "none", ""):
        return 0.0
    n = int((re.findall(r"\d+", t) or ["1"])[0])
    prod = "prod" in t
    if "corruption" in t:
        return -n * corruption_cost(st)
    if t == "tr" or t.startswith("tr"):
        return st.tr_value()
    if "ocean" in t and "per" not in t:
        return st.global_value("oceans") if st.ocean_left > 0 else 1.0
    kind = next((k for k in ("megacredit", "mc", "steel", "titanium", "plant", "energy", "heat",
                             "card", "data", "microbe") if k in t), None)
    if prod and kind:
        res = {"mc": "megacredits", "megacredit": "megacredits", "plant": "plants"}.get(kind, kind)
        if res in ("megacredits", "steel", "titanium", "plants", "energy", "heat"):
            return st.prod_value(res, n)
    if kind in ("mc", "megacredit"):
        return float(n)
    if kind == "steel":
        return n * float(st.me.get("steelValue") or 2) * 0.85
    if kind == "titanium":
        return n * float(st.me.get("titaniumValue") or 3) * 0.9
    if kind == "plant":
        return n * 1.4
    if kind in ("energy", "heat"):
        return n * 0.6
    if kind == "card":
        from .evaluator import card_draw_value
        return n * card_draw_value(st)
    if kind in ("data", "microbe"):
        return n * 1.0
    return 2.0 if "per" in t else AVG_TOKEN  # "per X" tokens and anything new: a typical token


def _known_tokens(st):
    vals = []
    for s in st.g.get("spaces") or []:
        if s.get("undergroundResource") and not s.get("excavator"):
            vals.append(token_value(st, s.get("undergroundResource")))
    return vals


def excavate_value(st, n=1):
    """Expected value of excavating n spaces: the best identified tokens open to us, else a typical one."""
    known = sorted(_known_tokens(st), reverse=True)
    v = 0.0
    for i in range(int(n)):
        v += max(known[i], AVG_TOKEN) if i < len(known) else AVG_TOKEN
    return v


def behavior_value(ub, st):
    """Value of a behavior's `underworld` block."""
    if not isinstance(ub, dict):
        return 0.0
    from . import countable as cnt
    v = 0.0
    c = ub.get("corruption")
    if c is not None:
        k = c if isinstance(c, (int, float)) else (cnt.count(c, st) if cnt.modelled(c) else 1)
        v -= k * corruption_cost(st)
    e = ub.get("excavate")
    if e is not None:
        k = e if isinstance(e, (int, float)) else ((e or {}).get("count") or 1)
        v += excavate_value(st, k)
    i = ub.get("identify")
    if i is not None:
        if isinstance(i, dict):
            k = i.get("count") or 1
            v += k * IDENTIFY + (i.get("claim") or 0) * AVG_TOKEN
        else:
            v += float(i) * IDENTIFY
    return v


def space_value(st, sid):
    """Choosing a space to excavate: its token (if identified) plus the space's own bonus,
    which excavating also pays."""
    from .evaluator_v1 import BONUS_V
    s = st.spaces.get(sid) or {}
    v = token_value(st, s.get("undergroundResource")) if s.get("undergroundResource") else AVG_TOKEN
    return v + 0.3 * sum(BONUS_V.get(b, 0.5) for b in s.get("bonus", []))


def identify_space_value(st, sid):
    """Choosing a space to identify: next to our tiles/excavations (where we can dig) and unknown."""
    s = st.spaces.get(sid) or {}
    if s.get("undergroundResource"):
        return -1.0
    adj = st.adjacency().get(sid, [])
    me = st.my_color
    near = sum(1 for n in adj if (st.spaces.get(n) or {}).get("color") == me
               or (st.spaces.get(n) or {}).get("excavator") == me)
    return 1.0 + near
