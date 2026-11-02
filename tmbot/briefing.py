"""Rules briefing: must complete (status READY) before a seat may submit any move."""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES_DIR = os.path.join(ROOT, "rules")
DATA_DIR = os.path.join(ROOT, "data")

VARIANT_FLAGS = ["draftVariant", "initialDraftVariant", "solarPhaseOption", "twoCorpsVariant",
                 "soloTR", "fastModeOption", "escapeVelocity"]
_cards = None


def all_cards():
    global _cards
    if _cards is None:
        with open(os.path.join(DATA_DIR, "cards.json")) as f:
            _cards = {c["name"]: c for c in json.load(f)}
    return _cards


class RulesBriefing:
    def __init__(self, player_view):
        g = player_view["game"]
        self.opts = g["gameOptions"]
        self.player_count = len(player_view["players"])
        self.board = self.opts.get("boardName")
        self.modules = ["base"] + [k for k, v in self.opts.get("expansions", {}).items() if v]
        self.variants = [k for k in VARIANT_FLAGS if self.opts.get(k)]
        if self.player_count == 1:
            self.variants.append("soloTR" if self.opts.get("soloTR") else "solo")
        self.digests, self.missing = {}, []
        for name in self.modules + self.variants + ["milestones_awards"]:
            p = os.path.join(RULES_DIR, f"{'soloTR' if name == 'solo' else name}.md")
            if os.path.exists(p):
                with open(p) as f:
                    self.digests[name] = f.read()
            else:
                self.missing.append(name)
        banned = set(self.opts.get("bannedCards", []))
        mods = set(self.modules)
        self.card_pool = {n: c for n, c in all_cards().items()
                          if c.get("module") in mods and n not in banned}
        for n in self.opts.get("includedCards", []):
            if n in all_cards():
                self.card_pool[n] = all_cards()[n]
        def _desc(fname):
            with open(os.path.join(DATA_DIR, fname)) as f:
                return {x["name"]: x.get("description", "") for x in json.load(f)}
        md, ad = _desc("milestones.json"), _desc("awards.json")
        self.milestones = [m.get("name") for m in g.get("milestones", [])]
        self.milestone_rules = {n: md.get(n, "") for n in self.milestones}
        self.award_rules = {a.get("name"): ad.get(a.get("name"), "") for a in g.get("awards", [])}
        with open(os.path.join(DATA_DIR, "colonies.json")) as f:
            cols = {c["name"]: c for c in json.load(f)}
        self.colonies = {c.get("name"): cols.get(c.get("name"), {}) for c in g.get("colonies", [])}
        self.awards = [a.get("name") for a in g.get("awards", [])]
        from .evaluator_v1 import board_max
        mx = board_max(g)
        self.end_conditions = ["oxygen %d" % mx["oxygen"], "temperature %d" % mx["temperature"],
                               "oceans %d" % mx["oceans"]]
        if self.opts.get("requiresVenusTrackCompletion"):
            self.end_conditions.append("venus %d" % mx["venus"])
        if self.opts.get("requiresMoonTrackCompletion"):
            self.end_conditions.append("moon rates maxed")
        self.status = "READY"

    def card(self, name):
        return all_cards().get(name)

    def summary(self):
        exp = [m for m in self.modules if m != "base"] or ["base only"]
        s = (f"{self.board}, {self.player_count}p, expansions: {', '.join(exp)}; "
             f"variants: {', '.join(self.variants) or 'none'}; "
             f"milestones: {', '.join(self.milestones)}; awards: {', '.join(self.awards)}; "
             f"{len(self.card_pool)} cards in pool; "
             + (f"colonies: {', '.join(self.colonies)}; " if self.colonies else "") +
             f" ends when {', '.join(self.end_conditions)}.")
        if self.missing:
            s += f" WARNING no rules digest for: {', '.join(self.missing)} (reduced strength)."
        return s
