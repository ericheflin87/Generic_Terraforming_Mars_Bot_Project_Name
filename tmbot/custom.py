"""Cards whose real effect the exported data doesn't carry.

The server writes many cards in code rather than as a declared behavior, so the export shows them
as doing little or nothing: Interplanetary Trade came through as "+1 M€ production" (it is +1 per
different tag), Venus Trade Hub and Standard Technology as blank cards, Robotic Workforce as
nothing at all. Template bench, 216 games: the bots drafted these 10-20% of the times they saw
them and priced most below zero, while Eric had Standard Technology on the table in 7 of 8 games
and took 5 M€ production a game from Interplanetary Trade.

extra(name, st) is the M€-now value of the part the data misses (knob `cust`). It adds to what
card_value already counts, so each entry prices only the missing piece.
"""
from .briefing import all_cards


def _ev():
    from . import evaluator
    return evaluator


def _tags(st):
    return st.me.get("tags") or {}


def _tableau(st):
    return [c.get("name") for c in (st.me.get("tableau") or [])]


def _hand(st):
    return [c.get("name") for c in ((getattr(st, "view", None) or {}).get("cardsInHand") or [])]


def _stream(st):
    """M€-now value of 1 M€ arriving every generation left."""
    return max(0.0, st.prod_value("megacredits", 1) / max(1e-6, getattr(st, "lam", 1.0)))


def _prod(st, kind, n):
    ev = _ev()
    return st.prod_value(kind, n) * float(ev.knob("kp", ev.KP))


def _building_boxes(st, extra_names=()):
    """Value of each of our building cards' production boxes (positive ones), best first."""
    ev = _ev()
    out = []
    cards = all_cards()
    for n in list(_tableau(st)) + list(extra_names):
        if "building" not in (cards.get(n, {}).get("tags") or []):
            continue
        prod = ((ev.behaviors().get(n) or {}).get("behavior") or {}).get("production")
        if not isinstance(prod, dict):
            continue
        v = 0.0
        for k, amt in prod.items():
            amt = ev._resolve(amt, st, n)
            if amt:
                v += _prod(st, k, amt)
        if v > 0:
            out.append(v)
    return sorted(out, reverse=True)


def _sp_left(st):
    """Standard projects we will still buy: almost none until the last 8 generations, then 1-6 a
    generation (template bench, per bot: 0.3 through gen 10, 1.2 / 1.9 / 2.6 / 3.2 / 4.1 / 5.0 / 6.2
    in the last seven)."""
    per = [6.0, 5.0, 4.1, 3.2, 2.6, 1.9, 1.2, 0.7]
    G = st.gens_left
    tot, k = 0.0, 0
    while k < G:
        w = min(1.0, G - k)
        tot += w * (per[k] if k < len(per) else 0.3)
        k += 1
    return tot


def _colonies_in_play(st):
    return sum(len(m.get("colonies") or []) for m in (st.g.get("colonies") or []))


def _my_colonies(st):
    return sum((m.get("colonies") or []).count(st.my_color) for m in (st.g.get("colonies") or []))


def _trades_per_gen(st):
    if not (st.g.get("colonies") or []):
        return 0.0
    fleets = max(1, int(st.me.get("fleetSize") or 1))
    e = st.me.get("energyProduction") or 0
    return min(fleets, 0.45 + 0.15 * min(e, 3) + 0.5 * (fleets - 1))


def _interplanetary_trade(st):
    t = _tags(st)
    distinct = sum(1 for k, n in t.items() if n and k not in ("event", "wild"))
    distinct += int(t.get("wild") or 0)
    if not t.get("space"):
        distinct += 1
    # tags still to come before we play it don't count; tags after it never do
    return _prod(st, "megacredits", max(0, min(distinct, 12) - 1))


def _robotic(st, n_boxes):
    boxes = _building_boxes(st)
    if len(boxes) < n_boxes:
        boxes += [0.8 * b for b in _building_boxes(st, _hand(st))[len(boxes):]]
    v = sum(boxes[:n_boxes])
    if v <= 0:
        v = 0.35 * _prod(st, "megacredits", 2) * n_boxes  # a target usually turns up
    return v


def _steal_prod(kind):
    def f(st):
        opp = max([int(p.get(kind + "Production") or 0) for p in st.opps] or [0])
        if opp <= 0:
            return 0.0
        return _prod(st, kind, 1) * 1.15  # ours up, the leader's down
    return f


def _venus_trade_hub(st):
    return 3.0 * _trades_per_gen(st) * _stream(st)


def _homeostasis(st):
    if st.temp_left <= 0:
        return 0.0
    hp = (st.me.get("heatProduction") or 0) + 2 + 0.6 * (st.me.get("energyProduction") or 0)
    mine = min(st.temp_left * 0.6, (hp / 8.0 + 0.25) * max(0.0, st.gens_left - 0.5))
    return 3.0 * mine * 0.8


def _standard_technology(st):
    return 3.0 * _sp_left(st) * 0.55  # late money is worth about half of money now


def _influence(st):
    if not st.g.get("turmoil"):
        return 0.0
    return 2.2 * _stream(st)  # ruling-party bonuses and global events both count influence


def _colonial_representation(st):
    return _influence(st) + 3.0 * 0.6 * max(0.0, 2.0 - _my_colonies(st)) * min(1.0, st.gens_left / 8.0)


def _quantum(st):
    n = _colonies_in_play(st) + 1.0 * min(3.0, st.gens_left / 4.0)
    return _prod(st, "megacredits", min(12.0, n))


def _community_services(st):
    cards = all_cards()
    n = sum(1 for c in _tableau(st) if cards.get(c, {}).get("type") in ("automated", "active", "prelude")
            and not (cards.get(c, {}).get("tags") or []))
    return _prod(st, "megacredits", n)


def _arctic_algae(st):
    ev = _ev()
    return ev.behavior_value({"stock": {"plants": 2}}, st) * st.ocean_left * 0.8


def _discount(amount):
    def f(st):
        return amount * 0.85 if st.gens_left > 1.05 else amount * 0.5
    return f


def _wg_project(st):
    chair = ((st.g.get("turmoil") or {}).get("chairman")) == st.my_color
    return 22.0 * min(1.0, st.gens_left / 8.0) * (1.0 if chair else 0.35)


def _urbanized(st):
    ev = _ev()
    return 0.7 * ev.behavior_value({"city": {}}, st)


def _mining_area(st):
    return 0.5 * (_prod(st, "steel", 1) + _prod(st, "titanium", 1)) + 1.0


def _hermetic(st):
    return 4.0  # 1 M€ per empty area next to our tiles


def _flat(v):
    return lambda st: v


def _luna_project_office(st):
    ev = _ev()
    return 2 * 1.5 * ev.card_draw_value(st) if st.gens_left > 2 else 0.0


def _cutting_edge(st):
    ev = _ev()
    return 2.0 * 0.35 * ev.cards_per_gen(st) * _stream(st)  # about a third of the cards we play have a requirement


def _insulation(st):
    hp = st.me.get("heatProduction") or 0
    if st.temp_left > 3 or hp <= 0:
        return 0.0
    return max(0.0, _prod(st, "megacredits", hp) - _prod(st, "heat", hp))


def _colony_card(st):
    """Minority Refuge / Pioneer Settlement: a colony for 2 M€ production (the data has neither)."""
    from . import colonies as col
    bv, _ = col.best_build(st)
    return max(0.0, bv) - _prod(st, "megacredits", 2)


def _productive_outpost(st):
    from . import colonies as col
    return sum(max(0.0, col.colony_bonus_value(st, m.get("name"))) * (m.get("colonies") or []).count(st.my_color)
               for m in (st.g.get("colonies") or []))


def _cities_to_come(st):
    """City tiles the whole table still places: few early, 1-3 a generation at the end."""
    return min(16.0, 1.2 * max(0.0, st.gens_left - 0.5))


def _rover_construction(st):
    return 2.0 * _cities_to_come(st) * 0.6


def _immigrant_city(st):
    # +1 M€ production per city placed after it; most cities land in the last few generations,
    # so each one pays about 2.5 times, in late money
    return 1.4 * _cities_to_come(st)


def _alloys(steel, ti):
    def f(st):
        me = st.me
        per_gen = steel * ((me.get("steelProduction") or 0) + 0.4) + ti * ((me.get("titaniumProduction") or 0) + 0.3)
        return max(0.0, _prod(st, "megacredits", per_gen) - _prod(st, "megacredits", 1.2))  # 1.2 is what the flat rule gives
    return f


def _viral_enhancers(st):
    ev = _ev()
    rate = sum(trg_rate(st, t) for t in ("plant", "microbe", "animal"))
    return 1.6 * rate * max(0.0, st.gens_left - 0.5)


def trg_rate(st, tag):
    from . import triggers as trg
    try:
        return float(trg.tag_rate(st, tag))
    except Exception:
        return 0.2


def _olympus(st):
    ev = _ev()
    return 0.5 * trg_rate(st, "science") * ev.card_draw_value(st) * max(0.0, st.gens_left - 0.5)


def _sponsored_academies(st):
    ev = _ev()
    return (2.0 - 0.35 * (st.np - 1)) * ev.card_draw_value(st)


TABLE = {
    "Minority Refuge": _colony_card,
    "Pioneer Settlement": _colony_card,
    "Productive Outpost": _productive_outpost,
    "Rover Construction": _rover_construction,
    "Immigrant City": _immigrant_city,
    "Advanced Alloys": _alloys(1, 1),
    "Mercurian Alloys": _alloys(0, 1),
    "Lunar Steel": _alloys(1, 0),
    "Rego Plastics": _alloys(1, 0),
    "Viral Enhancers": _viral_enhancers,
    "Olympus Conference": _olympus,
    "Sponsored Academies": _sponsored_academies,
    "Astra Mechanica": _flat(6.0),
    "Adaptation Technology": _flat(6.0),
    "Interplanetary Trade": _interplanetary_trade,
    "Robotic Workforce": lambda st: _robotic(st, 1),
    "Cyberia Systems": lambda st: _robotic(st, 2),
    "Great Escarpment Consortium": _steal_prod("steel"),
    "Power Supply Consortium": _steal_prod("energy"),
    "Energy Tapping": _steal_prod("energy"),
    "Asteroid Mining Consortium": _steal_prod("titanium"),
    "Venus Trade Hub": _venus_trade_hub,
    "Homeostasis Bureau": _homeostasis,
    "Standard Technology": _standard_technology,
    "Colonial Representation": _colonial_representation,
    "Event Analysts": _influence,
    "Quantum Communications": _quantum,
    "Community Services": _community_services,
    "Arctic Algae": _arctic_algae,
    "Conscription": _discount(16),
    "Indentured Workers": _discount(8),
    "WG Project": _wg_project,
    "Urbanized Area": _urbanized,
    "Mining Area": _mining_area,
    "Hermetic Order of Mars": _hermetic,
    "Research Coordination": _flat(5.0),
    "Luna Project Office": _luna_project_office,
    "Cutting Edge Technology": _cutting_edge,
    "Insulation": _insulation,
}
# these get the flat "ongoing effect we don't model" allowance today; the table replaces it
REPLACES_FLAT = {"Standard Technology", "Venus Trade Hub", "Colonial Representation", "Event Analysts"}


def extra(name, st):
    f = TABLE.get(name)
    if not f:
        return 0.0
    try:
        return float(f(st))
    except Exception:
        return 0.0
