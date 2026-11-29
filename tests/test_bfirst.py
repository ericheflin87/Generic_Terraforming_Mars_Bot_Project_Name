"""Build our colony before trading on the same tile (knob bfirst), pe8f711a6ae1 gen 4."""
import json
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tmbot import evaluator as ev, colonies as col  # noqa: E402

HERE = os.path.dirname(__file__)


def _brain(knobs):
    with open(os.path.join(HERE, "fixtures", "turmoil_war_on_earth.json"), encoding="utf-8") as fh:
        v = json.load(fh)
    b = ev.Brain(6, {}, random.Random(1))
    b.knobs = dict(knobs)
    b.observe(v)  # installs the knobs for this thread: use right away
    return b


def test_build_first_only_for_our_best_affordable_build():
    b = _brain({"bfirst": 1})
    st = b.st
    _, best = col.best_build(st)
    others = [m["name"] for m in col.active_models(st) if m["name"] != best]
    for name in others:
        assert not b._build_first(st, name)   # never defers a trade for a build elsewhere
    st.me["megacredits"] = 0
    if best:
        assert not b._build_first(st, best)   # can't pay for the build: trade as usual


if __name__ == "__main__":
    test_build_first_only_for_our_best_affordable_build()
    print("ok")
