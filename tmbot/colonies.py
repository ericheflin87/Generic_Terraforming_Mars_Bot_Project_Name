"""What colonies are worth to us: a trade, a colony bonus, a new colony, a fleet, a trade-offset card.

Covers every colony the server can deal (data/colonies.json; a test checks it against the server's
ColonyName list) and every ColonyBenefit type. Values are M€-now, like the rest of the evaluator.

Game sf9935008c881 is why this exists: trades scored a flat ~14 whatever they gave, and the colony
was picked at random. Schlit traded 25 times (108 M€ + energy/titanium/floaters), 5 of them with
Iapetus at a track position that pays nothing, while every trade paid colony bonuses to Katya and Eric.
"""
import json
import os

from .briefing import DATA_DIR, all_cards

# ColonyBenefit enum order (src/common/colonies/ColonyBenefit.ts)
BENEFITS = [
    "ADD_RESOURCES_TO_CARD", "ADD_RESOURCES_TO_VENUS_CARD", "COPY_TRADE", "DRAW_CARDS",
    "DRAW_CARDS_AND_BUY_ONE", "DRAW_CARDS_AND_DISCARD_ONE", "DRAW_CARDS_AND_KEEP_ONE",
    "GAIN_CARD_DISCOUNT", "GAIN_PRODUCTION", "GAIN_RESOURCES", "GAIN_SCIENCE_TAG", "GAIN_TR", "GAIN_VP",
    "INCREASE_VENUS_SCALE", "LOSE_RESOURCES", "OPPONENT_DISCARD", "PLACE_OCEAN_TILE", "STEAL_RESOURCES",
    "GAIN_INFLUENCE", "PLACE_DELEGATES", "GIVE_MC_PER_DELEGATE", "GAIN_SCIENCE_TAGS_AND_CLONE_TAG",
    "RAISE_PLANETARY_TRACK", "PLACE_HAZARD_TILE", "ERODE_SPACES_ADJACENT_TO_HAZARDS",
    "GAIN_MC_PER_HAZARD_TILE", "DRAW_EARTH_CARD", "WGT_RAISE_GLOBAL_PARAMETER", "GAIN_MC_FOR_EARTH_TAGS",
]
MAX_TRACK = 6
MAX_PER_TILE = 3
GIFT_WEIGHT = 0.35  # a colony bonus we hand an opponent by trading on their tile

_DATA = None


def data():
    global _DATA
    if _DATA is None:
        with open(os.path.join(DATA_DIR, "colonies.json"), encoding="utf-8") as f:
            _DATA = {c["name"]: c for c in json.load(f)}
    return _DATA


def _ev():
    from . import evaluator  # late import: evaluator imports this module
    return evaluator


def _at(x, i):
    if isinstance(x, list):
        return x[max(0, min(i, len(x) - 1))] if x else None
    return x


def _tableau(st):
    return [c.get("name") for c in (st.me.get("tableau") or [])]


def is_helion(st):
    return "Helion" in _tableau(st)


def stock_unit(st, res):
    """M€-now value of one unit of a stock resource."""
    ev = _ev()
    if res == "megacredits":
        return 1.0
    if res == "heat":
        if is_helion(st):
            return 1.0  # Helion spends heat as M€
        return ev.behavior_value({"stock": {"heat": 1}}, st)
    if res == "energy":
        # energy left over turns into heat at production
        return 0.8 if st.energy_demand() > (st.me.get("energyProduction") or 0) else max(0.3, stock_unit(st, "heat"))
    if res == "plants":
        return ev.behavior_value({"stock": {"plants": 1}}, st)
    if res == "steel":
        return float(st.me.get("steelValue") or 2) * 0.85
    if res == "titanium":
        return float(st.me.get("titaniumValue") or 3) * 0.9
    return 1.0


def card_resource_value(st, rtype, n, venus_only=False):
    """Resources added to one of our cards: worth what the best holder turns them into."""
    if n <= 0:
        return 0.0
    rtype = (rtype or "").lower()
    best = 0.0
    for name in _tableau(st):
        c = all_cards().get(name) or {}
        rt = (c.get("resourceType") or "").lower()
        if not rt or (rtype and rt != rtype):
            continue
        if venus_only and "venus" not in (c.get("tags") or []):
            continue
        vp = c.get("victoryPoints")
        per = 0.6  # stored for an action or effect
        if isinstance(vp, dict) and "resourcesHere" in vp:
            per = st.mc(1.0 / max(1, vp.get("per", 1) or 1))
        elif c.get("hasAction"):
            per = 1.5
        best = max(best, per)
    return n * best


def benefit_value(st, kind, qty, resource=None, colony=None, for_build=False):
    """Value of one ColonyBenefit with quantity `qty`."""
    ev = _ev()
    name = BENEFITS[kind] if isinstance(kind, int) and 0 <= kind < len(BENEFITS) else kind
    qty = qty if isinstance(qty, (int, float)) else 1
    if qty == 0 and name not in ("COPY_TRADE",):
        return 0.0
    if name == "ADD_RESOURCES_TO_CARD":
        return card_resource_value(st, (colony or {}).get("cardResource"), qty)
    if name == "ADD_RESOURCES_TO_VENUS_CARD":
        return card_resource_value(st, None, qty, venus_only=True)
    if name == "COPY_TRADE":
        # Mercury's build bonus: the trade bonus of any colony tile at its current position
        return max([trade_gain(st, m, include_bonuses=False) for m in active_models(st)
                    if m.get("name") != "Mercury"] or [0.0])
    if name == "DRAW_CARDS":
        return qty * ev.card_draw_value(st)
    if name == "DRAW_CARDS_AND_BUY_ONE":
        return 0.4 * ev.card_draw_value(st)  # reveal 1, may pay 3 to keep
    if name == "DRAW_CARDS_AND_DISCARD_ONE":
        return 1.0
    if name == "DRAW_CARDS_AND_KEEP_ONE":
        return ev.card_draw_value(st) * (1.0 + 0.12 * (qty - 1))
    if name == "GAIN_CARD_DISCOUNT":
        return 1.5 * qty  # this generation's remaining card plays
    if name == "GAIN_PRODUCTION":
        return st.prod_value(resource or "megacredits", qty)
    if name == "GAIN_RESOURCES":
        return qty * stock_unit(st, resource or "megacredits") * (st.money_weight() if resource == "megacredits" else 1.0)
    if name == "GAIN_SCIENCE_TAG":
        return 3.5 * qty
    if name == "GAIN_SCIENCE_TAGS_AND_CLONE_TAG":
        return 8.0
    if name == "GAIN_TR":
        return qty * st.tr_value()
    if name == "GAIN_VP":
        return st.mc(qty)
    if name == "INCREASE_VENUS_SCALE":
        return qty * st.global_value("venus")
    if name == "LOSE_RESOURCES":
        return -qty * stock_unit(st, resource or "megacredits")
    if name == "OPPONENT_DISCARD":
        return 1.0 if st.np > 1 else 0.0
    if name == "PLACE_OCEAN_TILE":
        return ev.behavior_value({"ocean": {}}, st) if st.ocean_left > 0 else 0.0
    if name == "STEAL_RESOURCES":
        res = resource or "megacredits"
        have = max([int(p.get(res, 0) or 0) for p in st.opps] or [0])
        return min(qty, have) * stock_unit(st, res) * 1.2  # theirs lost too
    if name == "GAIN_INFLUENCE":
        from . import globalevents
        return qty * globalevents.permanent_influence_value(st)
    if name == "PLACE_DELEGATES":
        return qty * max(0.0, ev._delegate_action_value(st, True)) if st.g.get("turmoil") else 0.0
    if name == "GIVE_MC_PER_DELEGATE":
        return float(_my_delegates(st))
    if name == "RAISE_PLANETARY_TRACK":
        return 1.5 * qty if (st.g.get("gameOptions") or {}).get("expansions", {}).get("pathfinders") else 0.0
    if name in ("PLACE_HAZARD_TILE", "GAIN_MC_PER_HAZARD_TILE"):
        return 0.5
    if name == "ERODE_SPACES_ADJACENT_TO_HAZARDS":
        return 1.5 * qty
    if name == "DRAW_EARTH_CARD":
        return qty * ev.card_draw_value(st)
    if name == "WGT_RAISE_GLOBAL_PARAMETER":
        return 0.3 * qty  # nobody gets TR; it only moves the end closer
    if name == "GAIN_MC_FOR_EARTH_TAGS":
        return float(int(((st.me.get("tags") or {}).get("earth") or 0) // 3))
    return 0.0


def _my_delegates(st):
    n = 0
    for party in ((st.g.get("turmoil") or {}).get("parties") or []):
        for d in party.get("delegates") or []:
            col = d.get("color") if isinstance(d, dict) else d
            cnt = d.get("number", 1) if isinstance(d, dict) else 1
            if col == st.my_color:
                n += cnt
    return n


def active_models(st):
    return [m for m in (st.g.get("colonies") or []) if m.get("isActive", True) and m.get("name") in data()]


def _behaviors():
    return _ev().behaviors()


def trade_offset(st):
    return sum(int(((_behaviors().get(n) or {}).get("behavior") or {}).get("colonies", {}).get("tradeOffset") or 0)
               for n in _tableau(st))


def trade_discount(st):
    return sum(int(((_behaviors().get(n) or {}).get("behavior") or {}).get("colonies", {}).get("tradeDiscount") or 0)
               for n in _tableau(st))


def colony_bonus_value(st, name):
    c = data().get(name) or {}
    b = c.get("colony") or {}
    return benefit_value(st, b.get("type"), b.get("quantity", 1), b.get("resource"), c)


def trade_gain(st, model, include_bonuses=True, position=None):
    """What we get from trading with this tile now (before paying the fee)."""
    name = model.get("name")
    c = data().get(name)
    if not c:
        return 0.0
    t = c.get("trade") or {}
    pos = model.get("trackPosition", 1) if position is None else position
    if position is None:
        off = trade_offset(st)
        if off:
            # Offset is optional per step on 'ask' tiles: take the better of the two positions
            pos_hi = min(MAX_TRACK, pos + off)
            if c.get("shouldIncreaseTrack") == "yes":
                pos = pos_hi
            else:
                lo = benefit_value(st, t.get("type"), _at(t.get("quantity"), pos), _at(t.get("resource"), pos), c)
                hi = benefit_value(st, t.get("type"), _at(t.get("quantity"), pos_hi), _at(t.get("resource"), pos_hi), c)
                pos = pos_hi if hi >= lo else pos
    pos = max(0, min(MAX_TRACK, int(pos)))
    v = benefit_value(st, t.get("type"), _at(t.get("quantity"), pos), _at(t.get("resource"), pos), c)
    if include_bonuses:
        owners = model.get("colonies") or []
        bonus = colony_bonus_value(st, name)
        mine = sum(1 for o in owners if o == st.my_color)
        theirs = len(owners) - mine
        v += mine * bonus - theirs * GIFT_WEIGHT * max(0.0, bonus)
    return v


def tradeable(st):
    return [m for m in active_models(st) if not m.get("visitor")]


def fee_options(st):
    """(cost in M€-now, label) for each way we can pay a trade fee now."""
    me = st.me
    d = trade_discount(st)
    out = []
    mc_fee = max(0, 9 - d)
    if (me.get("megacredits") or 0) + ((me.get("heat") or 0) if is_helion(st) else 0) >= mc_fee:
        out.append((mc_fee * st.money_weight(), "megacredits"))
    e_fee = max(0, 3 - d)
    if (me.get("energy") or 0) >= e_fee:
        out.append((e_fee * stock_unit(st, "energy"), "energy"))
    t_fee = max(0, 3 - d)
    if (me.get("titanium") or 0) >= t_fee:
        out.append((t_fee * stock_unit(st, "titanium"), "titanium"))
    for c in me.get("tableau") or []:
        n, r = c.get("name"), (c.get("resources") or 0)
        if n == "Titan Floating Launch-pad" and r >= 1:
            out.append((2.5, "floater"))  # 1 floater + the card's action this generation
        elif n == "Darkside Smugglers' Union":
            out.append((1.0, "free"))  # uses the card's action
        elif n == "Collegium Copernicus" and r >= max(0, 3 - d):
            out.append((max(0, 3 - d) + 1.0, "data"))
    return out


def fee_unit_cost(st, kind, n):
    if kind in ("megacredits", "m€", "mc"):
        return n * st.money_weight()
    if kind.startswith("floater"):
        return n * 1.5
    if kind in ("data", "supply chain"):
        return n * 1.0
    return n * stock_unit(st, kind)


DENY_WEIGHT = 0.25   # share of an opponent's would-be trade we count as ours when we reset the track
WAIT_DISCOUNT = 0.8  # a step-higher trade next generation, discounted for delay and someone else taking it


def trade_timing(st, model):
    """Tile-ranking adjustment for trading here now (not part of the trade's own value):
    + denial: our trade resets the marker, taking the high payout away from opponents' fleets;
    - waiting: the marker climbs a step each generation, so a low tile may pay more next time."""
    name = model.get("name")
    if not data().get(name):
        return 0.0
    pos = int(model.get("trackPosition", 1))
    floor = len(model.get("colonies") or [])
    adj = 0.0
    rivals = [p for p in st.players if p.get("color") != st.my_color]
    if rivals and pos > floor:
        drop = trade_gain(st, model, False, pos) - trade_gain(st, model, False, floor)
        open_fleets = sum(max(0, int(p.get("fleetSize") or 1) - int(p.get("tradesThisGeneration") or 0))
                          for p in rivals)
        tiles = max(1, len(tradeable(st)))
        adj += DENY_WEIGHT * max(0.0, drop) * min(1.0, open_fleets / tiles)
    if st.gens_left > 1.5 and pos < MAX_TRACK:
        later = trade_gain(st, model, False, pos + 1) * WAIT_DISCOUNT - trade_gain(st, model, False, pos)
        adj -= max(0.0, later) * 0.5  # only half: we still trade somewhere else now
    return adj


def best_trade(st, models=None):
    """(net value, colony name) of the best trade available now; net = gain - cheapest fee.
    Tiles are ranked with trade_timing; the returned net is the trade's own value."""
    fees = fee_options(st)
    if not fees:
        return (-99.0, None)
    fee = min(f for f, _ in fees)
    best, best_rank = (-99.0, None), -1e9
    for m in (models if models is not None else tradeable(st)):
        v = trade_gain(st, m) - fee
        r = v + trade_timing(st, m)
        if r > best_rank:
            best, best_rank = (v, m.get("name")), r
    return best


def per_gen_stream(st):
    """M€-now value of receiving 1 M€ at every production phase left (later payments are worth less)."""
    return max(0.0, st.prod_value("megacredits", 1))


def _expected_trades_per_gen(st, model):
    """How often anyone trades with this tile per generation (pays our colony bonus)."""
    fleets = 0
    for p in st.players:
        fleets += max(1, int(p.get("fleetSize") or 1))
    tiles = max(1, len(active_models(st)))
    return 0.75 * fleets / tiles


def build_value(st, model):
    """A new colony on this tile: build bonus now, plus our colony bonus each time anyone trades
    there, plus a higher track floor for our own trades."""
    name = model.get("name")
    c = data().get(name)
    if not c:
        return 0.0
    owners = model.get("colonies") or []
    if len(owners) >= MAX_PER_TILE:
        return -99.0
    b = c.get("build") or {}
    v = benefit_value(st, b.get("type"), _at(b.get("quantity"), len(owners)), _at(b.get("resource"), len(owners)), c,
                      for_build=True)
    future = per_gen_stream(st)
    v += _expected_trades_per_gen(st, model) * future * 0.8 * max(0.0, colony_bonus_value(st, name))
    # each colony raises the track's reset floor: our later trades there start one step higher
    pos = model.get("trackPosition", 1)
    if len(owners) + 1 > pos:
        lift = trade_gain(st, model, include_bonuses=False, position=len(owners) + 1) - \
               trade_gain(st, model, include_bonuses=False, position=len(owners))
        v += max(0.0, lift) * 0.4 * future
    if v > 0:
        v *= float(_ev().knob("colw", 1.0))
    return v


def best_build(st):
    best = (-99.0, None)
    for m in active_models(st):
        owners = m.get("colonies") or []
        if len(owners) >= MAX_PER_TILE or st.my_color in owners:
            continue
        v = build_value(st, m)
        if v > best[0]:
            best = (v, m.get("name"))
    return best


def fleet_value(st):
    """An extra trade fleet: one more trade every generation left."""
    net, _ = best_trade(st, active_models(st))
    per = max(0.0, net if net > -50 else 0.0) * 0.8
    return per * per_gen_stream(st)


def colonies_behavior_value(cb, st):
    """Value of a card behavior's `colonies` block (buildColony / addTradeFleet / tradeOffset / tradeDiscount)."""
    if not isinstance(cb, dict):
        return 0.0
    v = 0.0
    if "buildColony" in cb:
        bv, _ = best_build(st)
        v += max(0.0, bv)
    if "addTradeFleet" in cb:
        v += fleet_value(st)
    fleets = max(1, int(st.me.get("fleetSize") or 1))
    future = per_gen_stream(st)
    if cb.get("tradeOffset"):
        off = int(cb["tradeOffset"])
        gains = []
        for m in active_models(st):
            p = max(len(m.get("colonies") or []), 1)
            gains.append(trade_gain(st, m, False, min(MAX_TRACK, p + off)) - trade_gain(st, m, False, p))
        if gains:
            v += 0.8 * fleets * future * sorted(gains)[-1]
    if cb.get("tradeDiscount"):
        v += 0.8 * fleets * future * int(cb["tradeDiscount"]) * 0.9
    return v


def choose_colony(st, names, title):
    """Pick a colony from a SelectColony prompt by what the prompt is for."""
    models = {m.get("name"): m for m in (st.g.get("colonies") or [])}
    t = (title or "").lower()
    def score(n):
        m = models.get(n) or {"name": n, "trackPosition": 1, "colonies": []}
        if "trade income" in t:
            return trade_gain(st, m, include_bonuses=False)
        if "trade" in t:
            return trade_gain(st, m) + trade_timing(st, m)
        if "remove" in t:
            # take a tile off the board: the one that helps us least / opponents most
            mine = (m.get("colonies") or []).count(st.my_color)
            return -(mine * 10 + trade_gain(st, m, False))
        if "decrease" in t:
            return -trade_gain(st, m, False)
        if "increase" in t or "track" in t:
            # moving a track up: worth it on tiles we'll trade with or own
            mine = (m.get("colonies") or []).count(st.my_color)
            return trade_gain(st, m, False, min(MAX_TRACK, m.get("trackPosition", 1) + 1)) + mine
        return build_value(st, m)  # "Select where to build a colony" and friends
    return max(names, key=score)
