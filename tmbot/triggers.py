"""Tag-triggered effects, parsed from the cards' render data.

"When you play a Jovian tag, increase your M€ production 1 step" (Saturn Systems), "When you play an
Earth tag, draw a card" (Point Luna), "When you play a space event, gain 3 M€ and 3 heat" (Optimal
Aerobraking)... The exported behaviors have none of these: the server implements them in code. The
card's render data draws them in one regular shape: [tag items] : [gains].

Two uses:
  tableau_bonus(name, st)       what this card's tags earn from triggers already in our tableau
  own_trigger_value(name, st)   what this card's own trigger earns over the rest of the game
"""
from functools import lru_cache

from .briefing import all_cards

STOCK = ("megacredits", "heat", "plants", "steel", "titanium", "energy")


def _effects(node, out):
    if isinstance(node, dict):
        if node.get("is") == "effect":
            out.append(node.get("rows") or [])
            return
        for v in node.values():
            _effects(v, out)
    elif isinstance(node, list):
        for v in node:
            _effects(v, out)


def _parse(rows):
    """One effect -> {tags, all, any_player, gains} or None when it isn't a tag trigger."""
    if len(rows) < 3 or not isinstance(rows[0], list) or not isinstance(rows[2], list):
        return None
    if not any(isinstance(x, dict) and x.get("type") == ":" for x in rows[1] or []):
        return None
    tags, any_mode, any_player = [], False, False
    for x in rows[0]:
        if not isinstance(x, dict):
            continue
        if x.get("is") == "symbol":
            if x.get("type") == "/":
                any_mode = True
                continue
            return None
        if x.get("type") != "tag":
            return None  # city / ocean / cost triggers: not a tag trigger
        tags.append(x.get("tag"))
        any_player = any_player or bool(x.get("anyPlayer"))
    if not tags:
        return None
    gains, discard = {}, False
    for x in rows[2]:
        if not isinstance(x, dict):
            continue
        t = x.get("type")
        if x.get("is") == "symbol":
            if t == "OR":
                break  # "A or B": count the first option
            if t == "-":
                discard = True
            continue
        if x.get("anyPlayer"):
            continue  # paid to the player who played the tag, not to us
        amt = x.get("amount", 1)
        if t in STOCK:
            if not isinstance(amt, (int, float)) or amt <= 0:
                return None  # a discount ("pay 3 M€ less"): cardDiscount already covers it
            gains[t] = gains.get(t, 0) + amt
        elif t == "cards":
            gains["cards"] = gains.get("cards", 0) + (amt if isinstance(amt, (int, float)) else 1)
        elif t == "resource" and x.get("resource"):
            gains["here"] = gains.get("here", 0) + 1
        elif x.get("is") == "production-box":
            for row in x.get("rows") or []:
                for y in row:
                    if isinstance(y, dict) and y.get("type") in STOCK and isinstance(y.get("amount"), (int, float)):
                        k = "prod:" + y["type"]
                        gains[k] = gains.get(k, 0) + y["amount"]
    if discard and "cards" in gains:
        gains["cards"] = 0.3  # discard one, draw one: a filter, not a new card
    if not gains:
        return None
    return {"tags": tags, "all": len(tags) > 1 and not any_mode, "any_player": any_player, "gains": gains}


@lru_cache(maxsize=None)
def triggers(name):
    rd = ((all_cards().get(name) or {}).get("metadata") or {}).get("renderData") or {}
    out = []
    _effects(rd, out)
    return tuple(t for t in (_parse(r) for r in out) if t)


def card_tags(name):
    c = all_cards().get(name) or {}
    tags = [t for t in (c.get("tags") or []) if t]
    if c.get("type") == "event" and "event" not in tags:
        tags.append("event")
    return tags


def fires(trig, tags):
    if trig["all"]:
        return all(t in tags for t in trig["tags"])
    return sum(1 for t in tags if t in trig["tags"])


def _here_value(host, st):
    """One resource added to the trigger's own card."""
    c = all_cards().get(host) or {}
    vp = c.get("victoryPoints")
    if isinstance(vp, dict):
        per = vp.get("per") or 1
        return st.mc(1.0 / per)
    return 0.6


def gain_value(trig, host, st):
    from . import colonies as col
    from .evaluator import card_draw_value
    v = 0.0
    for k, n in trig["gains"].items():
        if k in STOCK:
            v += n * col.stock_unit(st, k)
        elif k == "cards":
            v += n * card_draw_value(st)
        elif k == "here":
            v += n * _here_value(host, st)
        elif k.startswith("prod:"):
            v += st.prod_value(k[5:], n)
    return v


def tableau_bonus(name, st, tableau=None):
    """M€-now this card's tags earn from triggers on cards we already have (corps included).
    Triggers whose gain is a resource on a VP card are counted too: Arklight wants plant tags."""
    tags = card_tags(name)
    if not tags:
        return 0.0
    v = 0.0
    for c in (tableau if tableau is not None else (st.me.get("tableau") or [])):
        host = c.get("name") if isinstance(c, dict) else c
        for trig in triggers(host):
            n = fires(trig, tags)
            if n:
                v += n * gain_value(trig, host, st)
    return v


@lru_cache(maxsize=None)
def _base_rate():
    """Share of project cards carrying each tag (events count as an 'event' tag)."""
    from collections import Counter
    cnt, n = Counter(), 0
    for name, c in all_cards().items():
        if c.get("type") not in ("automated", "active", "event"):
            continue
        n += 1
        for t in set(card_tags(name)):
            cnt[t] += 1
    return {t: k / max(1, n) for t, k in cnt.items()}


def tag_rate(st, tag, p=None):
    """Tags of this kind a player puts into play per generation: their tableau so far blended with
    the deck's share at ~2.5 cards a generation."""
    p = p or st.me
    gen = max(1, int(st.g.get("generation", 1) or 1))
    have = (p.get("tags") or {}).get(tag, 0) or 0
    if tag == "event":
        have = sum(1 for c in p.get("tableau") or [] if (all_cards().get(c.get("name")) or {}).get("type") == "event")
    prior = _base_rate().get(tag, 0.0) * 2.5
    seen = have / max(2.0, gen)
    w = min(1.0, gen / 6.0)
    return (1 - w) * prior + w * max(seen, 0.5 * prior)


def own_trigger_value(name, st):
    """Expected value of this card's own tag triggers for the rest of the game."""
    trigs = triggers(name)
    if not trigs:
        return 0.0
    G = max(0.0, st.gens_left - 0.5)
    v = 0.0
    for trig in trigs:
        players = [st.me] + (list(st.opps) if trig["any_player"] else [])
        if trig["all"]:
            # "space event": the rarer tag bounds it
            rate = sum(min(tag_rate(st, t, p) for t in trig["tags"]) for p in players)
        else:
            rate = sum(tag_rate(st, t, p) for t in trig["tags"] for p in players)
        # later firings are worth less; production gains are already time-discounted by prod_value
        v += rate * G * 0.8 * gain_value(trig, name, st)
    return v
