"""Values that depend on the table: "1 M€ production per Earth tag" (Cartel), "1 VP per Jovian tag"
(Io Mining Industries), "1 energy production per city" (Energy Saving).

The exported card behaviors write these as countables ({"tag": "earth"}, {"cities": {}}, ...), and
the valuation used to skip anything that wasn't a plain number. So Medical Lab, Cartel, Satellites,
Insects, Power Grid, Zeppelins, Miranda Resort and ~30 others had their production scored at 0, and
every "VP per tag" card got the same flat guess however many of the tags we had. Those are the cards
that pay for building on what you already have.

count() follows the server's Counter (src/server/behavior/Counter.ts):
- tags: the player's own tags (wild tags included) plus this card's own tags while it is unplayed;
  `others` / `all` add opponents' raw tags
- cities / greeneries: everybody's unless `all` is false
- `each` multiplies, `per` divides (rounded down for things counted now)
For VP counted at the end of the game (at_end=True), the count also includes what will arrive in the
generations left: the player's tag rate, and the table's rate of new cities and greeneries.
"""
from .briefing import all_cards
from . import triggers as trg

CITY_TILES = (2, 3, 20, 37, 43)  # city, Capital, ocean city, Red City, New Holland (server TileType)
GREENERY_TILES = (0, 36)         # greenery, wetlands
MOON_TILES = {"mine": (29, 33, 35), "habitat": (30, 32), "road": (31, 34)}


def _tags_of(name):
    c = all_cards().get(name) or {}
    return [t for t in (c.get("tags") or []) if t]


def _own_tag(p, tag, raw=False):
    t = p.get("tags") or {}
    n = t.get(tag) or 0
    if tag == "event":
        return n
    if not raw:
        n += t.get("wild") or 0
    return n


def _spaces(st, moon=False):
    if moon:
        return ((st.g.get("moon") or {}).get("spaces")) or []
    return st.g.get("spaces") or []


def _tile_count(st, types, color=None, where=None, moon=False):
    n = 0
    for s in _spaces(st, moon):
        if s.get("tileType") not in types:
            continue
        if color is not None and s.get("color") != color:
            continue
        if where == "onmars" and s.get("spaceType") == "colony":
            continue
        if where == "offmars" and s.get("spaceType") != "colony":
            continue
        n += 1
    return n


def _gen(st):
    return max(1, int(st.g.get("generation", 1) or 1))


def _future(st, now, prior_per_gen):
    """Tiles of one kind that will arrive by the end: the observed rate blended with a prior."""
    gen = _gen(st)
    G = max(0.0, st.gens_left - 0.5)
    seen = now / max(2.0, gen)
    w = min(1.0, gen / 6.0)
    return ((1 - w) * prior_per_gen + w * max(seen, 0.5 * prior_per_gen)) * G


DISTINCT_SKIP = ("event", "wild", "clone")


def ahead(st):
    """Generations until a card being drafted or bought now actually gets played. During the action
    phase the card is played now (0); while drafting/buying it is played a generation or two later,
    and the tags played meanwhile count too (Satellites drafted with 1 space tag is played with 3)."""
    if (st.g.get("phase") or "action") in ("action", "end", "solar", "production"):
        return 0.0
    return min(1.5, max(0.0, st.gens_left - 1.0))


HAND_SHARE = 0.6  # chance a card in hand gets played


def _hand_tags(st, tag, name=None):
    """This tag on the cards we hold (not `name`), weighted by the chance each gets played."""
    view = getattr(st, "view", None) or {}
    n = 0
    for h in view.get("cardsInHand") or []:
        hn = h.get("name")
        if hn and hn != name and (all_cards().get(hn) or {}).get("type") != "event":
            n += sum(1 for t in _tags_of(hn) if t == tag)
    return HAND_SHARE * n


def _future_own(st, tag, p, gens, name):
    """Our tags of this kind arriving over `gens` generations: the usual rate, but at least the
    ones already in hand (a hand of Jovian cards means Jovian tags are coming)."""
    if gens <= 0 or tag == "event":
        return 0.0
    base = trg.tag_rate(st, tag, p) * gens
    if p is st.me:
        base = max(base, min(1.0, gens) * _hand_tags(st, tag, name))
    return base


def count(spec, st, name=None, at_end=False, p=None):
    """How many of `spec` the player (default: us) has, playing card `name`.
    Returns a float; 0 for countables not modelled here.

    While drafting or buying, a production card counting tags need not be played next generation:
    a Satellites can wait in hand until the space tags are down. The count is then the best over
    when it gets played, scaled by the share of production phases still left at that point."""
    if isinstance(spec, (int, float)):
        return float(spec)
    if not isinstance(spec, dict):
        return 0.0
    p = p if p is not None else st.me
    A0 = 0.0 if at_end or p is not st.me else ahead(st)
    if not A0:
        return _count(spec, st, name, at_end, p, 0.0)
    G = max(1.0, st.gens_left - 0.5)
    best = 0.0
    a = A0
    while a <= G - 1.0 + 1e-9:
        best = max(best, _count(spec, st, name, at_end, p, a) * (G - a + A0) / G)
        a += 1.0
    return max(best, _count(spec, st, name, at_end, p, A0))


def _count(spec, st, name, at_end, p, A):
    color = p.get("color")
    total = 0.0
    G = max(0.0, st.gens_left - 0.5)
    if spec.get("distinctTags"):
        # Interplanetary Trade: one per different tag type in play, this card's own included;
        # each wild tag can stand in for one more type
        t = p.get("tags") or {}
        kinds = {k for k, n in t.items() if n and k not in DISTINCT_SKIP}
        if name is not None:
            kinds |= {x for x in _tags_of(name) if x not in DISTINCT_SKIP}
        total += len(kinds) + (t.get("wild") or 0)
        if A:
            # new types still to come before it is played
            missing = [k for k in trg._base_rate() if k not in kinds and k not in DISTINCT_SKIP]
            total += min(len(missing), sum(trg.tag_rate(st, k, p) for k in missing) * A)
    if "tag" in spec:
        tags = spec["tag"] if isinstance(spec["tag"], list) else [spec["tag"]]
        others = spec.get("others") is True
        if not others:
            for tag in tags:
                total += _own_tag(p, tag, raw=at_end)
                if name is not None:
                    total += sum(1 for t in _tags_of(name) if t == tag)
                total += _future_own(st, tag, p, G if at_end else A, name)
        if spec.get("all") is True or others:
            for o in st.players:
                if o.get("color") == color:
                    continue
                for tag in tags:
                    total += _own_tag(o, tag, raw=True)
                    if at_end and tag != "event":
                        total += trg.tag_rate(st, tag, o) * G
                    elif A and tag != "event":
                        total += trg.tag_rate(st, tag, o) * A  # opponents keep playing tags too
    if "cities" in spec:
        where = (spec.get("cities") or {}).get("where")
        mine_only = spec.get("all") is False
        now = _tile_count(st, CITY_TILES, color if mine_only else None, where)
        total += now
        if at_end:
            total += _future(st, now, 0.3 if mine_only else 0.3 * st.np)
    if "greeneries" in spec:
        mine_only = spec.get("all") is False
        now = _tile_count(st, GREENERY_TILES, color if mine_only else None)
        total += now
        if at_end:
            total += _future(st, now, 0.6 if mine_only else 0.6 * st.np)
    if "oceans" in spec:
        total += float(st.g.get("oceans") or 0)
    if "colonies" in spec:
        if spec.get("all"):
            total += sum(len(c.get("colonies") or []) for c in st.g.get("colonies") or [])
        else:
            total += float(p.get("coloniesCount") or 0)
    if "floaters" in spec:
        for c in p.get("tableau") or []:
            cn = c.get("name") if isinstance(c, dict) else c
            if (all_cards().get(cn) or {}).get("resourceType") == "Floater":
                total += (c.get("resources") or 0) if isinstance(c, dict) else 0
    mo = spec.get("moon")
    if isinstance(mo, dict):
        md = st.g.get("moon") or {}
        for k in ("habitatRate", "miningRate", "logisticRate"):
            if k in mo:
                total += float(md.get(k) or md.get(k.replace("logistic", "logistics")) or 0)
        for k, types in MOON_TILES.items():
            if k in mo:
                total += _tile_count(st, types, moon=True)
    if spec.get("eventsPlayed"):
        total += _own_tag(p, "event")
    if isinstance(spec.get("each"), (int, float)):
        total *= spec["each"]
    if isinstance(spec.get("per"), (int, float)) and spec["per"] > 0:
        total = total / spec["per"] if (at_end or A) else float(int(total // spec["per"]))
    return total


def modelled(spec):
    """True when count() understands this countable (so callers keep their old guess otherwise)."""
    if isinstance(spec, (int, float)):
        return True
    if not isinstance(spec, dict) or "nextToThis" in spec or "resourcesHere" in spec:
        return False
    return any(k in spec for k in ("tag", "cities", "greeneries", "oceans", "colonies", "floaters", "moon", "eventsPlayed", "distinctTags"))


def vp_scalers(p):
    """(card, tag, per) for every "VP per tag" card in a player's tableau."""
    from .evaluator_v1 import behaviors
    out = []
    for c in p.get("tableau") or []:
        cn = c.get("name") if isinstance(c, dict) else c
        vp = (behaviors().get(cn) or {}).get("vp")
        if vp is None:
            vp = (all_cards().get(cn) or {}).get("victoryPoints")
        if isinstance(vp, dict) and "tag" in vp and not vp.get("others") and not vp.get("all"):
            tags = vp["tag"] if isinstance(vp["tag"], list) else [vp["tag"]]
            for t in tags:
                out.append((cn, t, vp.get("per") or 1))
    return out


def scaler_bonus(name, st):
    """VP this card's tags add to "VP per tag" cards we already own (a Jovian tag next to Io Mining
    Industries is worth a VP more), in M€-now. Events don't count: their tags leave play."""
    c = all_cards().get(name) or {}
    if c.get("type") == "event":
        return 0.0
    tags = _tags_of(name)
    if not tags:
        return 0.0
    vp = 0.0
    for host, t, per in vp_scalers(st.me):
        if host == name:
            continue
        vp += sum(1 for x in tags if x == t) / per
    return st.mc(vp) if vp else 0.0


def hand_synergy(name, st, prod_value, share=0.5):
    """What playing `name` first adds to cards still in hand whose production counts tags
    (Satellites, Cartel, Medical Lab, Insects...), in M€-now. Those count tags when played, so
    every matching tag laid down before them is one more step of production. Weighted by `share`,
    the chance the held card is played later. Cards counting tiles or others' tags are skipped."""
    from .evaluator_v1 import behaviors
    c = all_cards().get(name) or {}
    if c.get("type") == "event":
        return 0.0
    tags = _tags_of(name)
    if not tags:
        return 0.0
    v = 0.0
    for h in (st.view.get("cardsInHand") or []):
        hn = h.get("name")
        if not hn or hn == name:
            continue
        prod = ((behaviors().get(hn) or {}).get("behavior") or {}).get("production") or {}
        for kind, spec in prod.items():
            if not isinstance(spec, dict) or "tag" not in spec or spec.get("others") or spec.get("all"):
                continue
            want = spec["tag"] if isinstance(spec["tag"], list) else [spec["tag"]]
            k = sum(1 for t in tags if t in want or (t == "wild" and "event" not in want))
            if k:
                v += share * prod_value(kind, k / (spec.get("per") or 1))
    return v


def wild_flex(name, st):
    """A wild tag ("?") is whichever tag helps most when it is needed: it fills the missing tag of a
    tag requirement and adds to every "per tag" count. hand_synergy() and the table counts take the
    counts; this prices the requirement side: cards in hand one or two tags short of their
    requirement, plus a small option value for cards still to come. M€-now."""
    if "wild" not in _tags_of(name) or (all_cards().get(name) or {}).get("type") == "event":
        return 0.0
    G = max(0.0, st.gens_left - 0.5)
    tags = st.me.get("tags") or {}
    v = 0.0
    for h in (st.view.get("cardsInHand") or []) if getattr(st, "view", None) else []:
        for r in ((all_cards().get(h.get("name")) or {}).get("requirements") or []):
            t, need = r.get("tag"), r.get("count") or 1
            if not t or r.get("max"):
                continue
            short = need - (tags.get(t) or 0) - (tags.get("wild") or 0)
            if 1 <= short <= 2:
                v += 3.0 / short
    return min(9.0, v) + min(5.0, 0.6 * G)
