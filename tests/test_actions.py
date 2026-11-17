"""Card actions the bot must not start: ones whose every branch it cannot pay for."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tmbot import actions as acts  # noqa: E402
from tmbot import evaluator as ev  # noqa: E402

HERE = os.path.dirname(__file__)


def _view():
    # Bench game g76695fa4067d, gen 5: 2 M€, no titanium, Icy Impactors holding 0 asteroids.
    # The bot started the card's action and the server answered with a prompt that had no options.
    with open(os.path.join(HERE, "fixtures", "icy_impactors_empty.json"), encoding="utf-8") as fh:
        v = json.load(fh)
    v["waitingFor"] = None
    return v


def test_action_needing_resources_the_card_lacks_is_unaffordable():
    st = ev.State(_view())
    assert acts.action_value("Icy Impactors", st) is None


def test_same_action_is_affordable_with_an_asteroid_on_the_card():
    v = _view()
    for c in v["thisPlayer"]["tableau"]:
        if c["name"] == "Icy Impactors":
            c["resources"] = 1
    for p in v["players"]:
        if p["color"] == v["thisPlayer"]["color"]:
            for c in p.get("tableau") or []:
                if c["name"] == "Icy Impactors":
                    c["resources"] = 1
    assert acts.action_value("Icy Impactors", ev.State(v)) is not None


def test_road_piracy_steal_stays_within_the_card_limit():
    # 16 rejections in 96 bench games: the bot asked for each opponent's whole stock
    from tmbot import moves

    class P:
        level = 6
    node = {"type": "and", "title": {"message": "Steal ${0} titanium", "data": [{"type": 1, "value": "4"}]},
            "options": [{"type": "amount", "min": 0, "max": 3, "title": "blue"},
                        {"type": "amount", "min": 0, "max": 26, "title": "red"}]}
    out = moves.build(node, P(), {"me": {}})
    amounts = [r["amount"] for r in out["responses"]]
    assert sum(amounts) == 4 and amounts == [0, 4], amounts
    node["title"] = {"message": "Steal ${0} steel", "data": [{"type": 1, "value": "6"}]}
    node["options"][1]["max"] = 5
    amounts = [r["amount"] for r in moves.build(node, P(), {"me": {}})["responses"]]
    assert amounts == [1, 5], amounts
