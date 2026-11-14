"""Attacks (knob tgt): who gets hit, what the damage is worth, and no more skipped plant removal."""
import copy
import json
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tmbot import evaluator as ev  # noqa: E402
from tmbot import moves  # noqa: E402

HERE = os.path.dirname(__file__)


def _view():
    # 3 players, gen 9. We are yellow (TR 36). Blue and red both have TR 27; blue has 37 cards
    # played to red's 26 and is the real leader. Opponents' VP are hidden, as at Eric's table.
    with open(os.path.join(HERE, "fixtures", "turmoil_war_on_earth.json"), encoding="utf-8") as fh:
        return json.load(fh)


def _brain(view, knobs):
    b = ev.Brain(6, {}, random.Random(1))
    b.knobs = dict(knobs)
    b.observe(view)
    return b


def _opt(b, title):
    return b.option_value({"type": "option", "title": title}, {})


def test_leader_is_the_player_with_the_engine_not_the_tr():
    b = _brain(_view(), {"tgt": 1})
    st = b.st
    proj = {p["color"]: ev.projected_score(p, st) for p in st.players}
    assert proj["blue"] > proj["red"] + 10
    assert ev.opp_weight(st, "blue") == 0.75
    assert abs(ev.opp_weight(st, "red") - 0.375) < 1e-9
    assert ev.opp_weight(st, "yellow") < 0


def test_plant_removal_is_taken_and_aimed_at_the_leader():
    off = _brain(_view(), {"tgt": 0})
    # the bug: removal priced as our own loss, so skipping won
    assert _opt(off, "Remove 3 plants from blue") < _opt(off, "Skip removing plants")
    on = _brain(_view(), {"tgt": 1})
    blue, red = _opt(on, "Remove 3 plants from blue"), _opt(on, "Remove 1 plants from red")
    skip, own = _opt(on, "Skip removing plants"), _opt(on, "Remove 2 plants from yellow")
    assert blue > red > skip > own


def test_protected_plants_are_not_worth_hitting():
    v = _view()
    for p in v["players"]:
        if p["color"] == "blue":
            p["protectedResources"]["plants"] = "on"
    on = _brain(v, {"tgt": 1})
    assert _opt(on, "Remove 3 plants from blue") == 0.0
    assert _opt(on, "Remove 1 plants from red") > 0.0


def test_two_player_damage_counts_in_full():
    v = _view()
    v["players"] = [p for p in v["players"] if p["color"] != "red"]
    on = _brain(v, {"tgt": 1})
    assert ev.opp_weight(on.st, "blue") == 1.0


def test_attack_with_nobody_to_hit_is_worth_nothing_or_less():
    v = _view()
    for p in v["players"]:
        if p["color"] != "yellow":
            p["plants"] = 0
            p["plantProduction"] = 0
    v["thisPlayer"]["plantProduction"] = 2
    for p in v["players"]:
        if p["color"] == "yellow":
            p["plantProduction"] = 2
    on = _brain(v, {"tgt": 1})
    assert ev.attack_value({"removeAnyPlants": 3}, on.st) == 0.0
    # "decrease any plant production 2" with only us owning any: it lands on us
    assert ev.attack_value({"decreaseAnyProduction": {"type": "plants", "count": 2}}, on.st) < 0
    off = _brain(copy.deepcopy(v), {"tgt": 0})
    assert ev.behavior_value({"removeAnyPlants": 3}, off.st) == 1.5   # the flat value it replaces


def test_target_choice_goes_to_the_leader_and_never_to_us():
    on = _brain(_view(), {"tgt": 1})
    node = {"type": "player", "players": ["yellow", "red", "blue"],
            "title": {"message": "Select player to decrease ${0} production by ${1} step(s)",
                      "data": [{"type": 0, "value": "plants"}, {"type": 1, "value": "1"}]}}
    assert on.choose_player(node, {}) == "blue"
    assert moves.build(node, on, {"me": on.st.me})["player"] == "blue"
    # stealing: the player who has the M EUR, when the leader has none
    v = _view()
    for p in v["players"]:
        p["megacredits"] = {"blue": 0, "red": 9, "yellow": 5}[p["color"]]
    on = _brain(v, {"tgt": 1})
    node = {"type": "player", "players": ["red", "blue"], "title": "Select player to remove up to 4 M€ from"}
    assert on.choose_player(node, {}) == "red"


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
