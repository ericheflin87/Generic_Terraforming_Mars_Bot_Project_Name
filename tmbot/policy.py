"""Difficulty-aware policy. Phase-1/early-Phase-3 heuristics: a simple scorer + softmax temperature
+ human-like mistake model. Real evaluator (engine value, lookahead) is Phase 3/5 work."""
import math, random
from .moves import RandomPolicy, text

# level -> (softmax temperature, mistake probability)
LEVELS = {1: (3.0, 0.35), 2: (2.0, 0.25), 3: (1.2, 0.12), 4: (0.7, 0.06), 5: (0.4, 0.02), 6: (0.15, 0.0)}

ACTION_WEIGHTS = [  # substring of option title (lowercase) -> base score
    ("pass for this generation", -6), ("end turn", -3), ("do nothing", -4), ("skip", -2),
    ("convert", 4), ("greenery", 4), ("play project card", 5), ("claim a milestone", 6),
    ("fund an award", 2), ("perform an action", 4), ("standard project", 1), ("trade", 3),
    ("sell patents", -1), ("raise temperature", 3), ("don't", -1),
]


class HeuristicPolicy(RandomPolicy):
    def __init__(self, level, briefing, rng=None):
        super().__init__(rng or random.Random())
        self.level = level
        self.temp, self.mistake = LEVELS[level]
        self.briefing = briefing
        self.mistakes_made = []

    def _softmax_pick(self, scores):
        m = max(scores)
        w = [math.exp((s - m) / self.temp) for s in scores]
        r, acc = self.rng.random() * sum(w), 0.0
        for i, x in enumerate(w):
            acc += x
            if r <= acc:
                return i
        return len(scores) - 1

    def _score_option(self, o):
        t = text(o.get("title")).lower() + " " + text(o.get("buttonLabel")).lower()
        s = 0.0
        for key, v in ACTION_WEIGHTS:
            if key in t:
                s += v
        return s

    def choose_or(self, node, ctx):
        scores = [self._score_option(o) for o in node["options"]]
        # believable mistakes: forget blue-card actions / milestones, pass too early
        if self.rng.random() < self.mistake:
            for i, o in enumerate(node["options"]):
                t = text(o.get("title")).lower()
                if "milestone" in t or "perform an action" in t:
                    scores[i] -= 8
                    self.mistakes_made.append("overlooked: " + t)
        return self._softmax_pick(scores)

    def card_value(self, name):
        c = self.briefing.card(name) if self.briefing else None
        if not c:
            return 0.0
        vp = c.get("victoryPoints")
        vp = vp if isinstance(vp, (int, float)) else 1.0 if vp else 0.0
        cost = c.get("cost", 10) or 0
        return 3.0 * vp - 0.15 * cost + (1.5 if c.get("hasAction") else 0) + 1.0

    def choose_project(self, cards, ctx):
        me = ctx["me"]
        budget = me.get("megacredits", 0) + me.get("steel", 0) * 2 + me.get("titanium", 0) * 3 + me.get("heat", 0)
        cands = [c for c in cards if c.get("calculatedCost", 0) <= budget] or cards
        scores = [self.card_value(c["name"]) for c in cands]
        if self.rng.random() < self.mistake:  # overvalue flashy expensive cards
            scores = [s + 0.1 * (c.get("calculatedCost", 0)) for s, c in zip(scores, cands)]
        return cands[self._softmax_pick(scores)]

    def choose_cards(self, node, ctx):
        cards = [c for c in node["cards"] if not c.get("isDisabled")]
        lo, hi = node.get("min", 0), min(node.get("max", 1), len(cards))
        lo = min(lo, hi)
        title = text(node.get("title")).lower()
        ranked = sorted(cards, key=lambda c: -(self.card_value(c["name"]) + self.rng.gauss(0, self.temp)))
        if "buy" in title:
            mc = ctx["me"].get("megacredits", 0)
            n = max(lo, min(hi, int(mc // 3 // 2) if self.rng.random() > self.mistake else hi))
        else:
            n = max(lo, min(hi, 1 if lo == 0 and hi > 0 else lo))
        return [c["name"] for c in ranked[:n]]
