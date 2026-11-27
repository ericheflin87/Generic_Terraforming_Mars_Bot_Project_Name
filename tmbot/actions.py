"""Value of using a blue-card (or corporation) action right now, in M€-now units.

Before this module every action scored a flat 3.0, because data/behavior.json has no action
entries. In game s8b15e9776bbb that let Gary use Utopia Invest every generation and cut his own
M€ production four times in gens 1-4. data/actions.json (tools/export_actions.py) now holds the
declared action of each card; this module turns it into a net value:
    gains (via the evaluator's behavior_value) - what the action spends.
Actions written as custom code on the server get a text-based estimate.
"""
import json, os, re
from .briefing import DATA_DIR

_acts = None
_or_titles = None

# Value of one resource on a card with no VP for it (payment floaters, fuel asteroids, ...)
RES_PLAIN = {"microbe": 1.0, "animal": 1.5, "floater": 2.0, "asteroid": 2.0, "science": 1.5,
             "data": 1.0, "fighter": 2.0, "camp": 1.0, "seed": 2.0}


def actions():
    global _acts
    if _acts is None:
        try:
            with open(os.path.join(DATA_DIR, "actions.json"), encoding="utf-8") as f:
                _acts = json.load(f).get("cards", {})
        except Exception:
            _acts = {}
    return _acts


def or_title_behaviors():
    """Sub-option title -> behavior, from every card action that offers a choice
    (e.g. Utopia Invest's 'Decrease M€ production')."""
    global _or_titles
    if _or_titles is None:
        _or_titles = {}
        for rec in actions().values():
            o = (rec.get("action") or {}).get("or") or {}
            for b in o.get("behaviors") or []:
                if b.get("title"):
                    _or_titles.setdefault(_norm(b["title"]), b)
    return _or_titles


def _norm(t):
    t = (t or "").lower().replace("m€", "mc").replace("m�", "mc")
    return re.sub(r"\s+", " ", t).strip()


def _evaluator():
    from . import evaluator as ev  # late import: evaluator imports this module
    return ev


def _card_res_type(name):
    rec = actions().get(name) or {}
    rt = rec.get("resourceType")
    if not rt:
        rt = (_evaluator().behaviors().get(name) or {}).get("resourceType")
    return (rt or "").lower() or None


def _card_vp(name):
    rec = actions().get(name) or {}
    vp = rec.get("vp")
    if vp is None:
        vp = (_evaluator().behaviors().get(name) or {}).get("vp")
    return vp


def resource_vp(name):
    """VP that one more resource on this card is worth at game end."""
    vp = _card_vp(name)
    if isinstance(vp, dict) and "resourcesHere" in vp:
        if "each" in vp:
            return float(vp["each"])
        return 1.0 / float(vp.get("per") or 1)
    return 0.0


def resource_value(name, st):
    """M€-now value of one more resource on card `name`."""
    vpr = resource_vp(name)
    plain = RES_PLAIN.get(_card_res_type(name) or "", 1.0)
    if vpr > 0:
        return max(plain * 0.5, st.mc(vpr))
    return plain


def _best_own_card_for(rtype, st, exclude=None):
    rtype = (rtype or "").lower()
    best = None
    for c in st.me.get("tableau") or []:
        n = c.get("name")
        if n == exclude or _card_res_type(n) != rtype:
            continue
        v = resource_value(n, st)
        if best is None or v > best:
            best = v
    return best


import threading as _threading
_PROSPECT = _threading.local()  # .on while pricing an action we don't own yet: cost it, don't check we can pay (seats run in threads)


def prospect_value(name, st):
    """Net M€-now value of one use of `name`'s action, priced as if we can pay for it. For buying
    and drafting the card; action_value answers "can I use it now"."""
    rec = actions().get(name)
    if not rec:
        return None
    _PROSPECT.on = True
    try:
        if "action" not in rec:
            return action_value(name, st)
        b = rec["action"]
        opts = [dict(o) for o in ((b.get("or") or {}).get("behaviors") or [])] or [b]
        best = None
        for o in opts:
            v = behavior_net(o, st, name)
            if v is None:
                continue
            v = min(v, PROSPECT_CAP) * _use_rate(o.get("spend"), st)
            best = v if best is None else max(best, v)
        return best
    finally:
        _PROSPECT.on = False


PROSPECT_CAP = 10.0  # one use of an action is never priced above this (AI Central's two cards are ~7)


def _use_rate(spend, st):
    """Share of generations we can pay an action's resource cost from production (4 energy a use
    with 3 energy production is not one use a generation; Steelworks priced at 100 M€ that way)."""
    r = 1.0
    me = st.me
    for k, n in (spend or {}).items():
        if not isinstance(n, (int, float)) or n <= 0 or k not in ("steel", "titanium", "plants", "energy", "heat"):
            continue
        prod = me.get(k + "Production") or 0
        if k == "heat":
            prod += me.get("energyProduction") or 0
        r = min(r, (prod + 0.25) / n)
    return max(0.15, min(1.0, r))


def spend_cost(spend, st, card=None):
    """M€-now cost of an action's `spend` block. None when we can't pay it."""
    if not spend:
        return 0.0
    if getattr(_PROSPECT, "on", False):
        mw = st.money_weight()
        unit = {"megacredits": 1.0, "steel": st.me.get("steelValue") or 2, "titanium": st.me.get("titaniumValue") or 3,
                "plants": 1.6, "energy": 1.0, "heat": 0.5 if st.temp_left else 0.2}
        cost = 0.0
        for k, n in spend.items():
            if not isinstance(n, (int, float)):
                continue
            if k in unit:
                cost += n * unit[k] * mw
            elif k == "resourcesHere" and card:
                cost += n * resource_value(card, st)
        return cost
    me = st.me
    cost = 0.0
    mw = st.money_weight()
    for k, n in spend.items():
        if not isinstance(n, (int, float)):
            continue
        if k == "megacredits":
            pay = me.get("megacredits", 0) or 0
            if spend.get("canUseTitanium"):
                pay += (me.get("titanium") or 0) * (me.get("titaniumValue") or 3)
            if spend.get("canUseSteel"):
                pay += (me.get("steel") or 0) * (me.get("steelValue") or 2)
            if pay < n:
                return None
            cost += n * mw
        elif k in ("steel", "titanium", "plants", "energy", "heat"):
            have = me.get(k) or 0
            if have < n:
                return None
            unit = {"steel": me.get("steelValue") or 2, "titanium": me.get("titaniumValue") or 3,
                    "plants": 1.6, "energy": 1.0, "heat": 0.5 if st.temp_left else 0.2}[k]
            if k == "plants" and st.oxy_left <= 0:
                unit = 1.0
            cost += n * unit * mw
        elif k == "corruption":
            from . import underworld as uw
            if uw.corruption(me) < n:
                return None
            cost -= n * uw.corruption_cost(st)  # shedding corruption is worth its end-game VP
        elif k == "resourcesHere" and card:
            # Nov 16 bench game g76695fa4067d: Icy Impactors with 0 asteroids and 2 M€ scored as
            # "spend 1 asteroid, place an ocean". The server offered the card anyway, then sent a
            # prompt with no options, and the game hung for good.
            have = next((c.get("resources") or 0 for c in (me.get("tableau") or []) if c.get("name") == card), None)
            if have is not None and have < n:
                return None
            cost += n * resource_value(card, st)
    return cost


def behavior_net(b, st, card=None):
    """Value of one declared action behavior (gains minus spend). None when unaffordable."""
    if not b:
        return 0.0
    ev = _evaluator()
    c = spend_cost(b.get("spend"), st, card)
    if c is None:
        return None
    gain_b = {k: v for k, v in b.items() if k not in ("spend", "title", "addResources", "addResourcesToAnyCard",
                                                      "removeResourcesFromAnyCard", "or", "autoSelect")}
    v = ev.behavior_value(gain_b, st)
    n_add = b.get("addResources")
    if isinstance(n_add, (int, float)) and card:
        v += n_add * resource_value(card, st)
    anyc = b.get("addResourcesToAnyCard")
    if isinstance(anyc, dict):
        cnt = anyc.get("count", 1) if isinstance(anyc.get("count", 1), (int, float)) else 1
        best = _best_own_card_for(anyc.get("type"), st, exclude=None if not anyc.get("mustBeOtherCard") else card)
        v += cnt * (best if best is not None else 0.3)
    if b.get("or"):
        opts = [behavior_net(o, st, card) for o in (b["or"].get("behaviors") or [])]
        opts = [o for o in opts if o is not None]
        if not opts:
            return None
        v += max(opts)
    return v - c


_TXT_SPEND = re.compile(r"spend (\d+) (m€|m�|mc|steel|titanium|energy|plants?|heat)")


def _imperative_value(name, rec, st):
    """Rough value for actions written as custom server code, from their card text."""
    ev = _evaluator()
    t = (rec.get("text") or "").lower()
    v = 0.0
    if "draw" in t and "card" in t:
        v += ev.card_draw_value(st)
    if "this card" in t and ("add" in t or "put" in t):
        v += resource_value(name, st)
    elif "add" in t and ("another card" in t or "any card" in t):
        rt = next((r for r in RES_PLAIN if r in t), None)
        best = _best_own_card_for(rt, st, exclude=name) if rt else None
        v += best if best is not None else 0.5
    if ("raise" in t or "increase" in t) and ("temperature" in t or "oxygen" in t or "venus" in t):
        v += 0.6 * st.tr_value()
    if "ocean" in t:
        v += 0.6 * st.global_value("oceans")
    m = _TXT_SPEND.search(t.replace("m€", "m€"))
    if m:
        n, what = int(m.group(1)), m.group(2)
        key = {"m€": "megacredits", "m�": "megacredits", "mc": "megacredits", "plant": "plants"}.get(what, what)
        c = spend_cost({key: n}, st, name)
        if c is None:
            return None
        v -= c
    return v if v != 0.0 else 3.0  # unknown: keep the old flat estimate


def action_value(name, st):
    """Net M€-now value of using `name`'s action once now. None if we can't pay for it."""
    rec = actions().get(name)
    if not rec:
        return 3.0
    if "action" in rec:
        return behavior_net(rec["action"], st, name)
    if rec.get("imperative"):
        return _imperative_value(name, rec, st)
    return 3.0


def or_option_value(title, st):
    """Value of a sub-option offered after starting an action (e.g. 'Decrease M€ production'),
    or None if the title isn't one of the known action choices."""
    b = or_title_behaviors().get(_norm(title))
    if b is None:
        return None
    return behavior_net(b, st)
