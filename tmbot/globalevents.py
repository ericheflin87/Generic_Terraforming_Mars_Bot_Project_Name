"""Turmoil global events: what one more point of influence is worth when the next event resolves.

The event in `turmoil.current` resolves at the end of this generation (after production), the one
in `turmoil.coming` a generation later. Nearly every event pays or spares something per influence,
and the bots ignored that: Nov 13 live game, War on Earth (-4 TR, each influence prevents 1) was
current, Host had 1 influence and a 5 M EUR delegate into the dominant party would have saved a TR.

Influence (server Turmoil.getInfluence): +1 chairman, +1 leader of the dominant party, +1 for a
non-leader delegate in the dominant party, plus card bonuses.
"""


def _parties(st):
    t = st.g.get("turmoil") or {}
    out = {}
    for p in t.get("parties") or []:
        if not isinstance(p, dict):
            continue
        counts = {}
        for d in p.get("delegates") or []:
            if isinstance(d, dict):
                counts[d.get("color")] = int(d.get("number") or d.get("count") or 1)
            elif isinstance(d, str):
                counts[d] = counts.get(d, 0) + 1
        out[p.get("name")] = {"leader": p.get("partyLeader"), "counts": counts}
    return out


def base_influence(parties, dominant, chairman, color):
    n = 1 if chairman == color else 0
    d = parties.get(dominant)
    if d:
        mine = d["counts"].get(color, 0)
        if d["leader"] == color:
            n += 1 + (1 if mine >= 2 else 0)
        elif mine >= 1:
            n += 1
    return n


def influence(st, color=None):
    """Influence of a player now. The server's number includes card bonuses."""
    t = st.g.get("turmoil") or {}
    color = color or st.my_color
    p = next((x for x in st.players if x.get("color") == color), None) or {}
    if isinstance(p.get("influence"), (int, float)):
        return int(p["influence"])
    return base_influence(_parties(st), t.get("dominant"), t.get("chairman"), color)


def place_delta(st, party_name):
    """Change in our influence if we put one delegate into party_name now."""
    t = st.g.get("turmoil") or {}
    me = st.my_color
    parties = _parties(st)
    if party_name not in parties:
        return 0
    dom = t.get("dominant")
    before = base_influence(parties, dom, t.get("chairman"), me)
    p = parties[party_name]
    p["counts"][me] = p["counts"].get(me, 0) + 1
    lead = p["leader"]
    if lead != me and p["counts"][me] > p["counts"].get(lead, 0):
        p["leader"] = me

    def size(n):
        return sum(parties[n]["counts"].values()) if n in parties else 0
    if party_name != dom and size(party_name) > size(dom):
        dom = party_name
    return base_influence(parties, dom, t.get("chairman"), me) - before


def _tags(p):
    return p.get("tags") or {}


def _rank_tr(st, score, extra, first, second):
    """TR from a 'most / 2nd most' count (ties are friendly), with `extra` added to our score."""
    mine = score(st.me_p) + extra
    others = sorted((score(p) for p in st.players if p.get("color") != st.my_color), reverse=True)
    if not others or mine >= others[0]:
        return first
    if len(others) < 2 or mine >= others[1]:
        return second
    return 0.0


def _ocean_adjacent_tiles(st):
    adj, sp = st.adjacency(), st.spaces
    n = 0
    for sid, s in sp.items():
        if s.get("tileType") is None or s.get("color") != st.my_color:
            continue
        if any((sp.get(a) or {}).get("spaceType") == "ocean" for a in adj.get(sid, [])):
            n += 1
    return n


def unit_value(st, name):
    """M EUR-now value of +1 influence when event `name` resolves (0 = it changes nothing)."""
    if not name:
        return 0.0
    from .evaluator import card_draw_value
    me, tg = st.me, _tags(st.me)
    inf = influence(st)
    ti = float(me.get("titaniumValue") or 3) * 0.9
    card = card_draw_value(st)
    tr = st.tr_value()

    def loss(per, count, cap=5):
        # "lose `per` for each X (max cap, then reduced by influence)"
        return per if min(cap, count) > inf else 0.0

    tableau = me.get("tableau") or []
    floater_card = any("floater" in str(c.get("resourceType") or "").lower() for c in tableau)
    hand = me.get("cardsInHandNbr") or 0
    plants = (me.get("plants") or 0) + (me.get("plantProduction") or 0)
    try:
        ocean_adj = _ocean_adjacent_tiles(st)
    except Exception:
        ocean_adj = 0
    distinct = sum(1 for k, n in tg.items() if n and k not in ("event", "wild", "clone")) + (tg.get("wild") or 0)
    table = {
        "Jovian Tax Rights": ti,
        "Microgravity Health Problems": loss(3, me.get("coloniesCount") or 0),
        "Cloud Societies": 2.0 if floater_card else 0.0,
        "Corrosive Rain": card,
        "Venus Infrastructure": 2.0,
        "Sponsored Projects": card,
        "Asteroid Mining": ti,
        "Generous Funding": 2.0,
        "Successful Organisms": 2.0,
        "Productivity": 1.8,
        "Homeworld Support": 2.0,
        "Volcanic Eruptions": st.prod_value("heat", 1),
        "Diversity": 10.0 if distinct + inf == 8 else 0.0,
        "Improved Energy Templates": st.prod_value("energy", 1) if ((tg.get("power") or 0) + inf) % 2 == 1 else 0.0,
        "Interplanetary Trade": 2.0,
        "Celebrity Leaders": 2.0,
        "Spin-Off Products": 2.0,
        "Aquifer Released by Public Council": 3.8,
        "Scientific Community": 1.0,
        "Strong Society": 2.0,
        "Global Dust Storm": loss(2, tg.get("building") or 0),
        "Eco Sabotage": 2.0 if plants > 3 + inf else 0.0,
        "Miners On Strike": loss(ti, tg.get("jovian") or 0),
        "Mud Slides": loss(4, ocean_adj),
        "Riots": loss(4, me.get("citiesCount") or 0),
        "Sabotage": 1.8,
        "Snow Cover": card,
        "Pandemic": loss(3, tg.get("building") or 0),
        "War on Earth": tr if inf < 4 else 0.0,
        "Paradigm Breakdown": 2.0,
        "Dry Deserts": 2.5,
        "Red Influence": st.prod_value("megacredits", 1),
        "Solarnet Shutdown": loss(3, sum(1 for c in tableau if c.get("cardType") == "active")),
        "Solar Flare": loss(3, tg.get("space") or 0),
        "Leadership Summit": card,
        "Balanced Development": 2.0,
        "Space Race to Mars": 1.0,
        "Constant Struggle": 1.0 if inf < 10 else 0.0,
        "Tired Earth": loss(2, tg.get("earth") or 0) if plants > 0 else 0.0,
        "Fair Trade Complaint": 2.0 if hand - 6 > 2 * inf else 0.0,
        "Seismic Predictions": loss(2, tg.get("building") or 0, 7),
    }
    if name in table:
        return max(0.0, float(table[name]))
    if name == "Election":
        def sc(p):
            return influence(st, p.get("color")) + (_tags(p).get("building") or 0) + (p.get("citiesCount") or 0)
        return tr * (_rank_tr(st, sc, 1, 2, 1) - _rank_tr(st, sc, 0, 2, 1))
    if name == "Revolution":
        # Earth tags PLUS influence: the most loses 2 TR, the second 1. Influence hurts here.
        def sc(p):
            return influence(st, p.get("color")) + (_tags(p).get("earth") or 0)
        if sc(st.me_p) + 1 < 1:
            return 0.0
        return -tr * (_rank_tr(st, sc, 1, 2, 1) - _rank_tr(st, sc, 0, 2, 1))
    return 0.0


def delegate_bonus(st, party_name):
    """Extra value of a delegate in party_name from the events about to resolve."""
    t = st.g.get("turmoil") or {}
    if not t or getattr(st, "final_round", False):
        return 0.0
    d = place_delta(st, party_name)
    if not d:
        return 0.0
    # The current event resolves this generation. The coming one resolves a generation later,
    # when the parties may look different.
    v = 0.9 * unit_value(st, t.get("current"))
    if st.gens_left > 1.5:
        v += 0.4 * unit_value(st, t.get("coming"))
    return d * v


AVG_EVENT_UNIT = 2.0  # M EUR one influence is worth at a typical global event (most pay or spare 1-3)


def permanent_influence_value(st):
    """M EUR-now value of +1 influence for the rest of the game (Event Analysts, Pallas's build bonus):
    the event resolving this generation, the one coming next, and a typical event every generation
    after that."""
    t = st.g.get("turmoil") or {}
    if not t or getattr(st, "final_round", False):
        return 0.0
    G = max(0.0, st.gens_left - 0.5)
    v = 0.9 * unit_value(st, t.get("current"))
    if G > 1:
        v += 0.8 * unit_value(st, t.get("coming"))
    if G > 2:
        v += 0.8 * AVG_EVENT_UNIT * (G - 2)
    return v
