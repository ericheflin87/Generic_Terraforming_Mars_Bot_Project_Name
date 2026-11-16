"""Milestone planning (knob msp): progress per player, the race model, and the card bonus."""
import json
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tmbot import evaluator as ev  # noqa: E402
from tmbot import milestones as ms  # noqa: E402

HERE = os.path.dirname(__file__)


def _view(open_all=True):
    # 3 players, gen 9. We are yellow: 1 greenery and 1 special tile, no city.
    with open(os.path.join(HERE, "fixtures", "turmoil_war_on_earth.json"), encoding="utf-8") as fh:
        v = json.load(fh)
    if open_all:
        for m in v["game"]["milestones"]:
            m.pop("playerName", None)
            m.pop("color", None)
    return v


def _brain(v, knobs):
    b = ev.Brain(6, {}, random.Random(1))
    b.knobs = dict(knobs)
    b.observe(v)
    return b


def test_progress_is_counted_for_every_player():
    st = _brain(_view(), {"msp": 1}).st
    races = {r[0]: r for r in ms.open_races(st)}
    assert races["Landshaper"][1:] == (3, 2, 2)      # greenery + special tile, no city yet
    assert races["Terran"][1] == 5
    assert "Lobbyist" not in races                    # not modelled: left to the old code


def test_race_model():
    st = _brain(_view(), {"msp": 1}).st
    assert ms.p_claim(st, 0, 3) == 1.0
    assert ms.p_claim(st, 1, 3) > ms.p_claim(st, 2, 3) > ms.p_claim(st, 4, 3)
    assert ms.p_claim(st, 1, 0) < 0.1                 # they can claim on their next turn
    assert ms.p_claim(st, 2, 6) > ms.p_claim(st, 2, 2)


def test_a_city_that_completes_landshaper_is_worth_more():
    # knobs are per thread and installed by observe(), so score each brain right after building it
    on = _brain(_view(), {"msp": 1})
    city_on, heat_on = ev.card_value("Underground City", on.st), ev.card_value("Heat Trappers", on.st)
    want = on.st.mc((1 - ms.p_claim(on.st, 1, 1)) * ms.slot_value(on.st))
    off = _brain(_view(), {"msp": 0})
    city_off, heat_off = ev.card_value("Underground City", off.st), ev.card_value("Heat Trappers", off.st)
    # one step left, nearest opponent one step away: p goes 0.5 -> 1 of 7.5 VP (5 + half denied)
    assert abs((city_on - city_off) - want) < 0.5
    # a card that moves no open race is unchanged
    assert abs(heat_on - heat_off) < 1e-6


def test_no_bonus_once_three_are_claimed():
    on = _brain(_view(open_all=False), {"msp": 1})   # the fixture has three claimed
    assert ms.open_races(on.st) == []
    assert ms.progress_value(on.st, "Underground City") == 0.0


def test_city_standard_project_counts_toward_landshaper():
    on = _brain(_view(), {"msp": 1})
    assert ms.progress_value(on.st, None, {"city": {}}) > 0
    assert ms.progress_value(on.st, None, {"production": {"energy": 1}}) == 0.0


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
