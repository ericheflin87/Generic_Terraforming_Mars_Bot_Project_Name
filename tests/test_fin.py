"""Last-generation scoring (knob fin), trades that pay nothing (knob tradefloor), delegates and
the global event about to resolve (knob gev), and payments for cards with reserved units."""
import copy
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tmbot import evaluator as ev  # noqa: E402
from tmbot import globalevents as ge  # noqa: E402
from tmbot import moves  # noqa: E402
from tmbot.knobs import install  # noqa: E402

HERE = os.path.dirname(__file__)


def _view():
    with open(os.path.join(HERE, "fixtures", "fin_2p_final.json"), encoding="utf-8") as fh:
        return json.load(fh)


def _live():
    with open(os.path.join(HERE, "fixtures", "turmoil_war_on_earth.json"), encoding="utf-8") as fh:
        return json.load(fh)


def test_fin_city_is_worth_its_adjacent_greeneries():
    install({"fin": 1})
    try:
        st = ev.State(_view())
        assert st.gens_left <= 1.05
        city = ev.behavior_value({"city": {}}, st)
        green = ev.behavior_value({"greenery": {}}, st)
        # exact: a city scores the greeneries next to its best legal space, a greenery at least 1 VP
        assert abs(city - st.mc(ev.fin_city_vp(st))) < 1e-6
        assert green >= st.mc(1.0) - 1e-6
        assert ev.fin_city_vp(st) <= 6
    finally:
        install({})
    st = ev.State(_view())
    assert ev.behavior_value({"city": {}}, st) > 35  # the flat value this replaces (3.4 VP in 2p)


def test_fin_production_cards_score_nothing():
    install({"fin": 1})
    try:
        st = ev.State(_view())
        assert ev.card_value("Solar Wind Power", st) < 2.5      # production and 2 titanium
        assert ev.card_value("Advanced Alloys", st) < 0.5
        assert abs(ev.card_value("Earth Catapult", st) - st.mc(2)) < 1.0   # 2 VP, no discount stream
        assert ev.card_value("Windmills", st) >= st.mc(1) - 1e-6
    finally:
        install({})


def test_fin_money_is_priced_by_the_best_standard_project():
    install({"fin": 1})
    try:
        v = _view()
        v["thisPlayer"]["megacredits"] = 60
        st = ev.State(v)
        rho = st.money_weight()
        assert abs(rho - max(0.05, 0.9 * st.mc(max(ev.fin_greenery_vp(st) / 23, ev.fin_city_vp(st) / 25)))) < 1e-6
        v["thisPlayer"]["megacredits"] = 5
        assert ev.State(v).money_weight() == 0.05   # nothing left to buy: spend it on anything
    finally:
        install({})


def test_gev_delegate_into_dominant_party_saves_tr():
    install({"gev": 0})
    st = ev.State(_live())
    t = st.g["turmoil"]
    assert t["current"] == "War on Earth" and ge.influence(st) == 1
    assert ge.place_delta(st, t["dominant"]) == 1
    assert ge.place_delta(st, "Greens") == 0
    assert abs(ge.unit_value(st, "War on Earth") - st.tr_value()) < 1e-6
    base = ev._party_place_value(st, t["dominant"])
    greens_off = ev._party_place_value(st, "Greens")
    install({"gev": 1})
    try:
        st2 = ev.State(_live())
        assert ev._party_place_value(st2, t["dominant"]) > base + 0.8 * st2.tr_value()
        assert abs(ev._party_place_value(st2, "Greens") - greens_off) < 1e-6
    finally:
        install({})


def test_gev_influence_already_covers_the_event():
    v = _live()
    for p in v["players"] + [v["thisPlayer"]]:
        if p["color"] == v["thisPlayer"]["color"]:
            p["influence"] = 4
    st = ev.State(v)
    assert ge.unit_value(st, "War on Earth") == 0.0


def test_reserved_units_do_not_pay_for_the_card():
    me = {"megacredits": 5, "steel": 7, "titanium": 4, "steelValue": 2, "titaniumValue": 3, "heat": 0, "plants": 0}
    node = {"type": "projectCard", "paymentOptions": {},
            "cards": [{"name": "Mare Serenitatis Mine", "calculatedCost": 17}]}

    class P:
        alt_first = True

        def choose(self, seq, ctx):
            return list(seq)[0]

    resp = moves.build(node, P(), {"me": me})
    pay = resp["payment"]
    assert pay["steel"] <= 6 and pay["titanium"] <= 2   # 1 steel and 2 titanium stay for the card
    assert pay["megacredits"] + 2 * pay["steel"] + 3 * pay["titanium"] >= 17


def test_tradefloor_blocks_a_trade_that_pays_nothing():
    install({"tradefloor": 1})
    try:
        v = copy.deepcopy(_live())
        import random
        brain = ev.Brain(6, {}, random.Random(1))
        brain.observe(v)
        o = {"title": "Trade with a colony tile", "options": []}
        net, _ = ev.col.best_trade(brain.st, None)
        if net < 0:
            assert brain.option_value(o, {}) <= -50.0
    finally:
        install({})


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
