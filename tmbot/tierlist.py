"""Community tier-list scores as a small prior (data/tier_scores.json, tools/export_tierlist.py).

The rollout evaluator only sees what data/behavior.json and data/actions.json describe; it misses
tag synergies, effects and combos that experienced players price in. The tier list (0-100, format
3P / WGT / all expansions) captures that judgement. It is used as a nudge of about +-4 M€, so the
live table still decides.
"""
import json, os, re
from .briefing import DATA_DIR

W = float(os.environ.get("TMBOT_TIER_W", 0.12))  # M€ per tier point away from the midpoint
MID = 62.0  # roughly the average rated card

_scores = None


def _key(name):
    return re.sub(r"[^a-z0-9]", "", (name or "").lower())


def scores():
    global _scores
    if _scores is None:
        try:
            with open(os.path.join(DATA_DIR, "tier_scores.json"), encoding="utf-8") as f:
                raw = json.load(f).get("cards", {})
        except Exception:
            raw = {}
        _scores = {_key(n): v.get("score") for n, v in raw.items()}
    return _scores


def score(name):
    return scores().get(_key(name))


def bonus(name, st=None, weight=None):
    """M€ nudge for a card/corp/prelude/CEO. 0 when unrated."""
    s = score(name)
    if s is None:
        return 0.0
    w = W if weight is None else weight
    b = (float(s) - MID) * w
    # Late in the game a card's long-run reputation matters less than what it does right now
    if st is not None and getattr(st, "gens_left", 5) <= 2:
        b *= 0.4
    return b
