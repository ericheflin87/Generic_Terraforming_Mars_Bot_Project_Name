"""Yes/no prompts from other players' moves (Dec 9): the generic scorer always said no."""
import json
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tmbot import evaluator as ev  # noqa: E402

HERE = os.path.dirname(__file__)


def _brain():
    with open(os.path.join(HERE, "fixtures", "turmoil_war_on_earth.json"), encoding="utf-8") as fh:
        v = json.load(fh)
    b = ev.Brain(6, {}, random.Random(1))
    b.observe(v)
    return b


def _v(b, title, typ="option"):
    return b.option_value({"type": typ, "title": title}, {})


def test_block_with_corruption():
    # blocking spends 1 corruption (+1 VP at the end) and stops the attack
    b = _brain()
    assert _v(b, "Block with corruption") > _v(b, "Do not block")


def test_st_joseph_pay_2_to_draw():
    b = _brain()
    assert _v(b, "Pay 2 M€ to draw a card", "payment") > _v(b, "Do not buy a card")


def test_spending_corruption_beats_spending_money():
    b = _brain()
    assert _v(b, "Spend 1 corruption to gain 3 of the same standard resource.") > \
        _v(b, "Spend 1 M€ to gain 1 standard resource.")


def test_neptunian_and_comet_for_venus():
    b = _brain()
    assert _v(b, "Spend 5 M€ for one energy production and hydroelectric resource", "payment") > \
        _v(b, "Do not use card effect")
    assert _v(b, "Select player to remove up to 4 M€ from", "player") > _v(b, "Do not remove M€")
    assert _v(b, "Pay 2 M€ to draw a card", "payment") > _v(b, "Do nothing")   # Curiosity II


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
