"""Milestone planning (knob msp): value cards and tiles by how far they move us toward an open
milestone we can win the race for.

Nov 13, s4647908fc9f7: Eric took all three milestones by gen 8 (Terran, Hoverlord, Sponsor) and
that was the turn the game flipped (31 -> 54 VP in two generations). In 17 recorded games the
bots claimed only when they happened to qualify; a milestone was never even offered to either
bot in that game. The old lane bonus (evaluator_v1.plan_lanes) only parsed tag milestones, and
only once we were 40% of the way there.

Progress is counted per milestone name from the public table, for every player, so the race
against the nearest opponent is known. The server sends no milestone scores in the player view.
"""
import math

from .briefing import all_cards

MS_VP = 5.0
CITY_T = (2, 3, 20, 37, 43)
GREENERY_T = (0,)
OCEAN_T = (1,)


def _tags(p):
    return p.get("tags") or {}


def _tiles(st, color):
    city = green = special = 0
    for s in (st.spaces or {}).values():
        if s.get("color") != color or s.get("tileType") is None:
            continue
        t = s["tileType"]
        if t in CITY_T:
            city += 1
        elif t in GREENERY_T:
            green += 1
        elif t not in OCEAN_T:
            special += 1
    return city, green, special


def _moon_tiles(st, color):
    m = st.g.get("moon") or {}
    return sum(1 for s in m.get("spaces") or [] if s.get("color") == color and s.get("tileType") is not None)


def _floaters(p):
    n = 0
    for c in p.get("tableau") or []:
        if str((all_cards().get(c.get("name")) or {}).get("resourceType") or "").lower() == "floater":
            n += c.get("resources") or 0
    return n


def _cards_20(p):
    return sum(1 for c in p.get("tableau") or []
               if ((all_cards().get(c.get("name")) or {}).get("cost") or 0) >= 20
               and (all_cards().get(c.get("name")) or {}).get("type") not in ("corporation", "prelude", "ceo"))


def _project_cards(p):
    return sum(1 for c in p.get("tableau") or []
               if (all_cards().get(c.get("name")) or {}).get("type") in ("automated", "active"))


def _with_reqs(p):
    return sum(1 for c in p.get("tableau") or []
               if (all_cards().get(c.get("name")) or {}).get("requirements")
               and (all_cards().get(c.get("name")) or {}).get("type") in ("automated", "active", "event"))


PRODS = ("megacreditProduction", "steelProduction", "titaniumProduction", "plantProduction",
         "energyProduction", "heatProduction")


def _tagc(*names):
    return lambda st, p: sum(_tags(p).get(t, 0) for t in names) + _tags(p).get("wild", 0) * (len(names) == 1)


# name -> (threshold, counter(st, player)), as the server defines them (data/milestones.json)
def _defs(st):
    tr_need = 26 if st.g.get("turmoil") else 35
    return {
        "Terran": (5, _tagc("earth")),
        "Rim Settler": (3, _tagc("jovian")),
        "Builder": (8, _tagc("building")),
        "Ecologist": (4, _tagc("plant", "microbe", "animal")),
        "Hoverlord": (7, lambda st, p: _floaters(p)),
        "Sponsor": (3, lambda st, p: _cards_20(p)),
        "Tycoon": (15, lambda st, p: _project_cards(p)),
        "Tactician": (5, lambda st, p: _with_reqs(p)),
        "Legend": (5, lambda st, p: _tags(p).get("event", 0)),
        "Diversifier": (8, lambda st, p: sum(1 for k, n in _tags(p).items()
                                             if n and k not in ("event", "wild", "clone")) + _tags(p).get("wild", 0)),
        "Specialist": (10, lambda st, p: max((p.get(k) or 0) for k in PRODS)),
        "Energizer": (6, lambda st, p: p.get("energyProduction") or 0),
        "Generalist": (6, lambda st, p: sum(1 for k in PRODS if (p.get(k) or 0) >= 1)),
        "Mayor": (3, lambda st, p: _tiles(st, p["color"])[0]),
        "Gardener": (3, lambda st, p: _tiles(st, p["color"])[1]),
        "Landshaper": (3, lambda st, p: sum(1 for x in _tiles(st, p["color"]) if x)),
        "Lunarchitect": (6, lambda st, p: _moon_tiles(st, p["color"])),
        "Terraformer": (tr_need, lambda st, p: p.get("terraformRating") or 20),
        "Planner": (16, lambda st, p: p.get("cardsInHandNbr") or 0),
    }


def open_races(st):
    """[(name, threshold, our count, best opponent count)] for milestones still worth chasing."""
    cached = getattr(st, "_ms_races", None)
    if cached is not None:
        return cached
    out = []
    ms = st.g.get("milestones") or []
    if sum(1 for m in ms if m.get("playerName") or m.get("color")) < 3:
        defs = _defs(st)
        for m in ms:
            if m.get("playerName") or m.get("color"):
                continue
            d = defs.get(m.get("name"))
            if not d:
                continue
            thr, f = d
            try:
                mine = f(st, st.me_p)
                opp = max([f(st, p) for p in st.players if p.get("color") != st.my_color] or [0])
            except Exception:
                continue
            out.append((m["name"], thr, mine, opp))
    st._ms_races = out
    return out


def p_claim(st, need, opp_need):
    """Chance we claim a milestone `need` steps away while the nearest opponent is `opp_need` away.
    Steps arrive about one a generation once worked on; slots close by gen 7-9 at Eric's table."""
    if need <= 0:
        return 1.0
    horizon = max(1.0, min(st.gens_left, 6.0))
    reach = math.exp(-max(0.0, need - 1) / (0.8 * horizon))        # can we get there in time
    race = (opp_need + 0.5) / (need + opp_need + 1.0)               # before them
    if opp_need <= 0:
        race = 0.05                                                 # they can claim on their turn
    return reach * race


def _steps(name, card, st, beh):
    """How many steps toward milestone `name` playing `card` gives."""
    c = all_cards().get(card) or {}
    tags = c.get("tags") or []
    typ = c.get("type")
    b = beh or {}
    one = {
        "Terran": tags.count("earth"), "Rim Settler": tags.count("jovian"),
        "Builder": tags.count("building"),
        "Ecologist": sum(tags.count(t) for t in ("plant", "microbe", "animal")),
        "Legend": 1 if typ == "event" else 0,
        "Tycoon": 1 if typ in ("automated", "active") else 0,
        "Tactician": 1 if c.get("requirements") and typ in ("automated", "active", "event") else 0,
        "Sponsor": 1 if (c.get("cost") or 0) >= 20 and typ in ("automated", "active", "event") else 0,
        "Hoverlord": 1.5 if str(c.get("resourceType") or "").lower() == "floater" and c.get("hasAction") else 0,
        "Mayor": 1 if "city" in b else 0,
        "Gardener": 1 if "greenery" in b else 0,
        "Lunarchitect": len(b["moon"]) if isinstance(b.get("moon"), dict) else 0,
    }
    if typ == "event" and name in ("Terran", "Rim Settler", "Builder", "Ecologist"):
        return 0  # event tags don't stay in play
    if name in one:
        return one[name]
    prod = b.get("production") or {}
    if name == "Specialist":
        key = {"megacredits": "megacreditProduction", "plants": "plantProduction"}
        best = max(PRODS, key=lambda k: st.me.get(k) or 0)
        for r, n in prod.items():
            if key.get(r, "%sProduction" % r) == best and isinstance(n, (int, float)):
                return max(0, n)
        return 0
    if name == "Energizer":
        n = prod.get("energy")
        return max(0, n) if isinstance(n, (int, float)) else 0
    if name == "Generalist":
        return sum(1 for r, n in prod.items() if isinstance(n, (int, float)) and n > 0
                   and (st.me.get({"megacredits": "megacreditProduction", "plants": "plantProduction"}.get(r, "%sProduction" % r)) or 0) < 1)
    if name == "Diversifier":
        have = {k for k, n in _tags(st.me).items() if n}
        return len({t for t in tags if t not in have and t not in ("event", "wild", "clone")}) if typ != "event" else 0
    if name == "Landshaper":
        city, green, special = _tiles(st, st.my_color)
        return (("city" in b and not city) + ("greenery" in b and not green) + ("tile" in b and not special))
    if name == "Terraformer":
        g = b.get("global") or {}
        return (b.get("tr") or 0 if isinstance(b.get("tr"), (int, float)) else 0) + sum(
            n for n in g.values() if isinstance(n, (int, float))) + ("ocean" in b) + ("greenery" in b)
    return 0


def slot_value(st):
    """VP-equivalent of winning one milestone: our 5 VP plus what it denies the table."""
    deny = 1.0 if st.np <= 2 else 0.5
    return MS_VP * (1.0 + deny)


def progress_value(st, card=None, beh=None):
    """M EUR-now value of the milestone progress a card (or a bare behavior, for a standard
    project) gives us."""
    races = open_races(st)
    if not races:
        return 0.0
    if card is not None and beh is None:
        from .evaluator_v1 import behaviors
        beh = behaviors().get(card, {}).get("behavior")
    v = 0.0
    for name, thr, mine, opp in races:
        k = _steps(name, card, st, beh) if card else _steps_beh(name, st, beh)
        if not k:
            continue
        need, opp_need = thr - mine, thr - opp
        if need <= 0:
            continue  # already claimable: the claim itself is scored elsewhere
        gain = p_claim(st, need - k, opp_need) - p_claim(st, need, opp_need)
        v += max(0.0, gain) * slot_value(st)
    return st.mc(v)


def _steps_beh(name, st, beh):
    b = beh or {}
    if name == "Mayor":
        return 1 if "city" in b else 0
    if name == "Gardener":
        return 1 if "greenery" in b else 0
    if name == "Lunarchitect":
        return len(b["moon"]) if isinstance(b.get("moon"), dict) else 0
    if name == "Landshaper":
        city, green, special = _tiles(st, st.my_color)
        return ("city" in b and not city) + ("greenery" in b and not green)
    if name == "Terraformer":
        g = b.get("global") or {}
        return sum(n for n in g.values() if isinstance(n, (int, float))) + ("ocean" in b) + ("greenery" in b)
    return 0
