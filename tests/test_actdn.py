"""Weak card actions priced by what they do (knob actdn), s2ade4eb8c2d5."""
import json
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tmbot import evaluator as ev  # noqa: E402

HERE = os.path.dirname(__file__)


def _values(knobs, cards):
    with open(os.path.join(HERE, "fixtures", "turmoil_war_on_earth.json"), encoding="utf-8") as fh:
        v = json.load(fh)
    b = ev.Brain(6, {}, random.Random(1))
    b.knobs = dict(knobs)
    b.observe(v)  # installs the knobs for this thread: score right away
    return {c: ev.card_value(c, b.st) for c in cards}


CARDS = ("Dirigibles", "Vermin", "Acquired Company", "Atmo Collectors")


def test_weak_actions_fall_below_plain_income():
    off, on = _values({"actdn": 0}, CARDS), _values({"actdn": 1}, CARDS)
    assert off["Dirigibles"] > off["Acquired Company"]      # the bug: an add-a-floater action beat +3 M EUR
    assert on["Dirigibles"] < on["Acquired Company"]
    assert on["Vermin"] < off["Vermin"]


def test_income_and_strong_actions_unchanged():
    off, on = _values({"actdn": 0}, CARDS), _values({"actdn": 1}, CARDS)
    assert abs(on["Acquired Company"] - off["Acquired Company"]) < 1e-6
    assert abs(on["Atmo Collectors"] - off["Atmo Collectors"]) < 1e-6   # worth more than 3 a use


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
