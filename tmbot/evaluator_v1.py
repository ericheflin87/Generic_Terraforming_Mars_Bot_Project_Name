# BACKUP: the original phase/threshold evaluator (v1). Kept so it can be benchmarked or restored.
"""Phase 3+5: state-aware move evaluation (MC-equivalent values) + planning, graded by level.

All values are "megacredit equivalents". Card effects come from the repo's own behavior data
(data/behavior.json, exported from the server's card classes), so the bot knows what each card does.
"""
import json, math, os, random, re
from .briefing import DATA_DIR, all_cards
from .moves import RandomPolicy, text
from . import ceo as ceo_mod
from .knobs import knob

_beh = None


_beh_fixed = None


def behaviors():
    """Card behaviors exported from the server's card definitions, with the corrections from
    playing each card on the server (data/behavior_probed.json, tools/merge_probed.py) on top:
    the export misses production costs, cities and whole effects written as custom code."""
    global _beh, _beh_fixed
    if _beh is None:
        # Seats run in threads. _beh is published last: it used to be set first, and a second seat
        # arriving mid-load got _beh_fixed = None and crashed its first draft pick (Nov 16 benches).
        with open(os.path.join(DATA_DIR, "behavior.json")) as f:
            raw = json.load(f)
        fixed = {k: dict(v) for k, v in raw.items()}
        path = os.path.join(DATA_DIR, "behavior_probed.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                for name, b in json.load(f).items():
                    fixed[name] = dict(fixed.get(name) or {}, behavior=b)
        # Interplanetary Trade's "1 M€ production per different tag" is custom server code the export
        # misses (behavior null), so it scored as a 27 M€ card returning nothing
        it = fixed.get("Interplanetary Trade") or {}
        if not it.get("behavior"):
            fixed["Interplanetary Trade"] = dict(it, behavior={"production": {"megacredits": {"distinctTags": True}}})
        _beh_fixed = fixed
        _beh = raw
    return _beh_fixed if knob("fx", 1) else _beh


# level -> knobs. temp: softmax noise (MC units). mistake: chance per decision of a human slip.
# plan: within-generation planning + endgame race model. know: how much of the card text it "reads".
LEVELS = {
    1: dict(temp=12.0, mistake=0.40, plan=False, know=0.3),
    2: dict(temp=7.0, mistake=0.28, plan=False, know=0.55),
    3: dict(temp=4.0, mistake=0.16, plan=False, know=0.8),
    4: dict(temp=3.0, mistake=0.10, plan=True, know=0.9, full=False),
    5: dict(temp=2.0, mistake=0.05, plan=True, know=1.0, full=False),
    6: dict(temp=0.05, mistake=0.0, plan=True, know=1.0, full=True),
}
PROD_V = dict(megacredits=1.0, steel=1.7, titanium=2.4, plants=2.0, energy=1.5, heat=0.9)
STOCK_V = dict(megacredits=1.0, steel=2.0, titanium=3.0, plants=1.6, energy=1.0, heat=0.8)
BONUS_V = {0: 3, 1: 2, 2: 1.8, 3: 3.5, 4: 0.8, 6: 1, 9: 1}
SP_TABLE = [  # substring of standard-project card name -> effect
    ("Power Plant", {"production": {"energy": 1}}), ("Asteroid", {"global": {"temperature": 1}}),
    ("Aquifer", {"ocean": {}}), ("Greenery", {"greenery": {}}), ("City", {"city": {}, "production": {"megacredits": 1}}),
    ("Air Scrapping", {"global": {"venus": 1}}), ("Buffer Gas", {"tr": 1}), ("Build Colony", {"colony": 1}),
    ("Excavate", {"underworld": {"excavate": 1}}),
]


# Global parameter maximums. Amazonis Planitia (every game Eric plays) has longer tracks:
# +14 C, 18% oxygen, 11 oceans, Venus 33% (server: MAX_*_AMAZONIS in common/constants.ts).
STANDARD_MAX = dict(temperature=8, oxygen=14, oceans=9, venus=30)
AMAZONIS_MAX = dict(temperature=14, oxygen=18, oceans=11, venus=33)


def board_max(g):
    board = str((g.get("gameOptions") or {}).get("boardName") or "").lower()
    return AMAZONIS_MAX if "amazonis" in board else STANDARD_MAX


class State:
    def __init__(self, view):
        self.view, g = view, view["game"]
        self.g, self.me = g, view["thisPlayer"]
        self.np = max(1, len(view["players"]))
        self.max = mx = board_max(g)
        self.temp_left = max(0, (mx["temperature"] - g.get("temperature", -30) + 1) // 2)
        self.oxy_left = max(0, mx["oxygen"] - g.get("oxygenLevel", 0))
        self.ocean_left = max(0, mx["oceans"] - g.get("oceans", 0))
        self.venus_left = (max(0, (mx["venus"] - g.get("venusScaleLevel", 0) + 1) // 2)
                           if "venusScaleLevel" in g else 0)
        steps = self.temp_left + self.oxy_left + self.ocean_left
        mo = g.get("moon") or {}
        self.moon_left = 0
        if g.get("gameOptions", {}).get("requiresMoonTrackCompletion") and mo:
            # API uses logisticRate; some fixtures use logisticsRate — accept either
            self.moon_left = sum(
                max(0, 8 - (mo.get(k) or mo.get(alt) or 0))
                for k, alt in (("habitatRate", "habitatRate"),
                               ("miningRate", "miningRate"),
                               ("logisticRate", "logisticsRate"))
            )
            steps += self.moon_left
        if g.get("gameOptions", {}).get("requiresVenusTrackCompletion"):
            # game cannot end until Venus is done; Venus moves slower (few raisers) so weight it fully
            steps = max(steps, 0) + self.venus_left
        wgt = 1 if g.get("gameOptions", {}).get("solarPhaseOption") else 0
        rate = 2.2 + 1.6 * min(self.np, 5) + wgt
        if self.np == 1:
            self.gens_left = max(1, (14 if not g["gameOptions"]["expansions"].get("prelude") else 12) - g.get("generation", 1) + 1)
        else:
            self.gens_left = max(1.0, steps / rate)
        self.steps_left = steps
        self.phase = "engine" if self.gens_left > 3 else "cashout"
        self.colors = [p["color"] for p in view["players"]]
        self.my_color = self.me["color"]
        self.opps = [p for p in view["players"] if p["color"] != self.my_color]
        reds = (g.get("turmoil") or {}).get("ruling") == "Reds"
        self.tr_tax = 3 if reds else 0
        self.spaces = {s["id"]: s for s in g.get("spaces", [])}
        self._adj = None

    def money_weight(self):
        # what an unspent M€ is still worth: leftover cash scores 0 VP at game end
        if self.gens_left <= 1.2:
            return 0.15  # final generation: spend everything on VP
        if self.gens_left <= 2.5:
            return 0.6  # small reserve for a strong play next gen
        return 1.0

    def vp_value(self):  # MC per VP: worth more as the game ends (nothing left to invest in)
        return 8.0 - 3.0 * min(1.0, self.gens_left / 8)

    def tr_value(self):
        return self.vp_value() + max(0.0, self.gens_left - 0.5) - self.tr_tax

    end_bias = 0.0  # set by planners: + if we want the game to end, - if we are behind

    def global_value(self, param):
        left = {"temperature": self.temp_left, "oxygen": self.oxy_left, "oceans": self.ocean_left,
                "venus": self.venus_left}.get(param, 1)
        if left <= 0:
            return 0.0
        rush = 3.0 if getattr(self, "rush", False) else 0.0  # shorten the game vs stronger late engines
        return self.tr_value() + rush + (self.end_bias if self.gens_left <= 1.5 else 0.0)

    def adjacency(self):
        if self._adj is None:
            rows = {}
            for s in self.spaces.values():
                a9 = s.get("a9")
                if a9:
                    rows.setdefault(a9[0], []).append((int(a9[1:]), s["id"]))
            pos = {}
            for r, cells in rows.items():
                cells.sort()
                n = len(cells)
                for i, (_, sid) in enumerate(cells):
                    pos[sid] = (ord(r) - 65, (9 - n) / 2 + i)
            adj = {sid: [] for sid in pos}
            for a, (ra, xa) in pos.items():
                for b, (rb, xb) in pos.items():
                    if a != b and ((ra == rb and abs(xa - xb) == 1) or (abs(ra - rb) == 1 and abs(xa - xb) == 0.5)):
                        adj[a].append(b)
            self._adj = adj
        return self._adj


def behavior_value(b, st, know=1.0):
    """Value of a behavior dict (production/stock/global/tr/tiles/cards...)."""
    if not b:
        return 0.0
    v, G = 0.0, st.gens_left
    for k, n in (b.get("production") or {}).items():
        if isinstance(n, (int, float)):
            per = PROD_V.get(k, 1.0)
            if k == "heat" and st.temp_left == 0:
                per = 0.3
            if k == "plants" and st.oxy_left == 0:
                per = 1.2
            elif k == "plants" and st.phase == "engine":
                per = 2.6  # midgame plant production feeds cheap greeneries later
            v += n * per * max(0.0, G - 0.3)
    for k, n in (b.get("stock") or {}).items():
        if isinstance(n, (int, float)):
            v += n * STOCK_V.get(k, 1.0)
    for k, n in (b.get("global") or {}).items():
        if isinstance(n, (int, float)):
            v += n * st.global_value(k)
    if isinstance(b.get("tr"), (int, float)):
        v += b["tr"] * st.tr_value()
    if "ocean" in b:
        v += st.global_value("oceans") + 2
    if "greenery" in b:
        v += st.global_value("oxygen") + st.vp_value()
    if "city" in b:
        v += 1.5 * st.vp_value() + 2
    if "tile" in b:
        v += 3
    dc = b.get("drawCard")
    if isinstance(dc, (int, float)):
        v += 3.5 * dc
    elif isinstance(dc, dict):
        v += 3.5 * (dc.get("count", 1) if isinstance(dc.get("count", 1), (int, float)) else 1)
    if "colonies" in b or "colony" in b:
        v += 4 + (3.0 if st.phase == "engine" else 1.5) * G
    if "decreaseAnyProduction" in b or "removeAnyPlants" in b:
        v += 1.5 if st.np > 1 else 0
    ar = b.get("addResources") or b.get("addResourcesToAnyCard")
    if ar:
        v += 2
    if "titaniumValue" in b or "steelValue" in b:
        v += 1.5 * G
    if b.get("or"):
        opts = b["or"].get("behaviors") or []
        v += max([behavior_value(o, st, know) for o in opts] or [0])
    return v * know


def card_value(name, st, know=1.0, played=False):
    c, bd = all_cards().get(name, {}), behaviors().get(name, {})
    G, vpv = st.gens_left, st.vp_value()
    v = behavior_value(bd.get("behavior"), st, know)
    vp = bd.get("vp", c.get("victoryPoints"))
    if isinstance(vp, (int, float)):
        v += vp * vpv
    elif isinstance(vp, dict):
        if "resourcesHere" in vp:
            per = vp.get("per", 1) or 1
            v += vpv * min(G, 8) * (1.0 if c.get("hasAction") else 0.5) / per
        elif "tag" in vp:
            v += vpv * 2.5
        else:
            v += vpv * 1.5
    if c.get("hasAction"):
        av = behavior_value(bd.get("action"), st, know) if bd.get("action") else 3.0
        v += max(1.0, av) * max(0.0, G - 0.5) * 0.8
    if c.get("cardDiscount"):
        disc = c["cardDiscount"]
        amt = (disc[0] if isinstance(disc, list) else disc).get("amount", 1) if disc else 1
        v += amt * 1.3 * G
    tags = c.get("tags", [])
    v += 0.6 * len([t for t in tags if t not in ("event",)]) * min(1.0, G / 4)
    if "science" in tags:
        v += 0.8
    if c.get("type") == "active" and not c.get("hasAction") and not bd.get("behavior") and not vp:
        v += 2.0 * G  # ongoing effect we do not model precisely
    sm = bd.get("startingMegaCredits") or c.get("startingMegaCredits")
    if sm:
        v += sm
    return v


class Brain(RandomPolicy):
    """Level-graded policy. Same interface as RandomPolicy (used by moves.build)."""
    def __init__(self, level, briefing, rng=None):
        super().__init__(rng or random.Random())
        self.level, self.k, self.briefing = level, LEVELS[level], briefing
        self.st = None
        self.alt_first = level >= 3  # weak levels spend cash before steel/titanium (a classic beginner habit)
        self.mistakes = []
        self.forgot = set()  # human slip: blue actions/milestones it "forgets" this generation
        self.gen = None

    # --- plumbing ---
    def observe(self, view):
        self.st = State(view)
        if self.st.g.get("generation") != self.gen:
            self.gen = self.st.g.get("generation")
            self.forgot = set()
            for thing in ("action", "milestone", "award", "convert"):  # graded human slips
                if self.rng.random() < self.k["mistake"]:
                    self.forgot.add(thing)

        if self.k["plan"]:
            # (1) generations left from the observed pace of all required tracks
            hist = self.__dict__.setdefault("pace_hist", {})
            gnum = self.st.g.get("generation", 1)
            hist.setdefault(gnum, self.st.steps_left)
            gens = sorted(hist)
            if len(gens) >= 2 and gens[-1] > gens[0]:
                pace = (hist[gens[0]] - hist[gens[-1]]) / (gens[-1] - gens[0])
                prior = self.st.steps_left / max(1.0, self.st.gens_left)
                w = min(1.0, (gens[-1] - gens[0]) / 4)  # trust observation more as it accumulates
                pace = max(1.5, w * pace + (1 - w) * prior)
                pace *= 1.0 + 0.08 * max(0, gnum - 6)  # pace accelerates as engines mature
                self.st.gens_left = max(1.0, self.st.steps_left / pace)
                self.st.phase = "engine" if self.st.gens_left > 3 else "cashout"
            if self.level >= 4:
                try:
                    self.plan_lanes()
                except Exception:
                    self.lane = {}
            # (7) opponent model: rush tracks when ahead or when an opponent is a slow late engine
            def eng(p):
                return (p.get("megaCreditProduction") or p.get("megacreditProduction") or 0) + 2 * (p.get("steelProduction", 0) or 0) \
                    + 3 * (p.get("titaniumProduction", 0) or 0) + 2 * (p.get("plantProduction", 0) or 0) + 0.5 * len(p.get("tableau", []))
            me_p = next((p for p in self.st.view["players"] if p["color"] == self.st.my_color), self.st.me)
            opp_eng = max([eng(p) for p in self.st.opps] or [0])
            self.st.rush = self.level >= 4 and (opp_eng > eng(me_p) * 1.15)
            mine = self.st.me.get("victoryPointsBreakdown", {}).get("total", self.st.me.get("terraformRating", 0))
            def score(p):
                return p.get("victoryPointsBreakdown", {}).get("total") or p.get("terraformRating", 0)
            best_opp = max([score(p) for p in self.st.opps] or [0])
            self.st.end_bias = 4.0 if mine > best_opp + 3 else (-6.0 if mine < best_opp - 3 else 0.0)

    def slip(self):
        return self.rng.random() < self.k["mistake"]

    retry = 0  # bumped by the runner after server rejections, to diversify choices

    def pick(self, values):
        t = self.k["temp"] + 2.0 * self.retry
        m = max(values)
        w = [math.exp((v - m) / t) for v in values]
        r, acc = self.rng.random() * sum(w), 0.0
        for i, x in enumerate(w):
            acc += x
            if r <= acc:
                return i
        return len(values) - 1

    def cv(self, name):
        v = card_value(name, self.st, self.k["know"])
        if self.level >= 4 and getattr(self, "lane", None):
            v += self.lane_bonus(name)
        return v

    # --- milestone / award lanes (levels 4-6). All opponents count, including the other bot seat. ---
    TAGS = ("building", "space", "science", "power", "earth", "jovian", "venus", "plant", "microbe", "animal", "city", "moon", "mars", "wild")

    def _needs(self, desc):
        """Map a milestone/award description to (tags, features, threshold)."""
        d = desc.lower()
        tags = [t for t in self.TAGS if re.search(rf"\b{t}\b", d)]
        feats = [f for f in ("city", "greenery", "colon", "floater", "delegate", "steel", "heat", "20 m") if f in d]
        if "cities" in d and "city" not in feats:
            feats.append("city")  # "Colonies and Cities" (Constructor) counted colonies only
        m = re.search(r"(\d+)", d)
        return tags, feats, (int(m.group(1)) if m else None)

    def _my_count(self, p, tags, feats):
        n = sum((p.get("tags") or {}).get(t, 0) for t in tags)
        if "city" in feats and "city" not in tags:
            n += p.get("citiesCount", 0) or 0
        if "colon" in feats:
            n += p.get("coloniesCount", 0) or 0
        if "steel" in feats and "heat" in feats:
            n += (p.get("steelProduction", 0) or 0) + (p.get("heatProduction", 0) or 0)
        return n

    def plan_lanes(self):
        st, b = self.st, self.briefing
        lane = {}  # key (tag or feature) -> weight in VP-ish units
        players = st.view["players"]
        me = next((p for p in players if p["color"] == st.my_color), st.me)
        g = st.g
        claimed = sum(1 for m in g.get("milestones", []) if m.get("playerName") or m.get("color"))
        funded = sum(1 for a in g.get("awards", []) if a.get("playerName") or a.get("color"))
        self.urgent_ms = set()
        if claimed < 3:
            for m in g.get("milestones", []):
                if m.get("playerName") or m.get("color"):
                    continue
                tags, feats, thr = self._needs(b.milestone_rules.get(m["name"], "") if b else "")
                if not (tags or feats) or not thr:
                    continue
                mine = self._my_count(me, tags, feats)
                opp = max([self._my_count(p, tags, feats) for p in st.opps] or [0])
                if mine >= thr * 0.4 or (st.gens_left > 4 and mine >= thr * 0.25):
                    w = 3.0 + 4.0 * min(1.0, mine / thr)
                    if opp >= thr - 1:
                        w += 3.0  # race / block: an opponent is about to take the slot
                        self.urgent_ms.add(m["name"])
                    for k in tags + feats:
                        lane[k] = lane.get(k, 0) + w
        for a in g.get("awards", []):
            is_funded = bool(a.get("playerName") or a.get("color"))
            if not is_funded and funded >= 3:
                continue
            sc = {x["color"]: x["score"] for x in a.get("scores", [])}
            tags, feats, _ = self._needs(b.award_rules.get(a["name"], "") if b else "")
            if not sc:
                sc = {p["color"]: self._my_count(p, tags, feats) for p in players}
            mine = sc.get(st.my_color, 0)
            opp = max([v for c, v in sc.items() if c != st.my_color] or [0])
            gap = mine - opp
            if gap >= -2:  # we can win or contest it
                w = (2.5 if is_funded else 1.5) + (1.0 if -2 <= gap <= 1 else 0)
                for k in tags + feats:
                    lane[k] = lane.get(k, 0) + w
        self.lane = lane

    def lane_bonus(self, name):
        c, bd = all_cards().get(name, {}), behaviors().get(name, {})
        tags = c.get("tags", [])
        v = sum(self.lane.get(t, 0) for t in tags if t != "event") * 0.6
        beh = json.dumps(bd).lower()
        for f in ("city", "greenery", "colon", "floater", "delegate"):
            if f in self.lane and f in beh:
                v += self.lane[f] * 0.5
        if "20 m" in self.lane and (c.get("cost", 0) or 0) >= 20:
            v += self.lane["20 m"] * 0.5
        return min(v, 4.0 * self.st.vp_value())

    # --- OR choices ---
    def choose_or(self, node, ctx):
        vals = [self.option_value(o, ctx) for o in node["options"]]
        return self.pick(vals)

    def best_project(self, node, ctx):
        best = -99
        for c in node.get("cards", []):
            if c.get("isDisabled"):
                continue
            best = max(best, self.project_net(c, ctx))
        return best

    def project_net(self, c, ctx):
        name, cost = c["name"], c.get("calculatedCost", 0)
        if ":SP" in name or c.get("standardProjectCanPayWith") is not None:
            eff = next((e for k, e in SP_TABLE if k in name), None)
            v = behavior_value(eff, self.st) if eff else 1.0
        else:
            v = self.cv(name)
        me = self.st.me
        if cost > me.get("megacredits", 0) + me.get("heat", 0) * 0 + me.get("steel", 0) * 2 + me.get("titanium", 0) * 3:
            return -50
        return v - cost * self.st.money_weight()

    def option_value(self, o, ctx):
        t = text(o.get("title")).lower()
        typ = o["type"]
        st, vpv = self.st, self.st.vp_value()
        if t.strip() == "undo last action":
            return -1e9
        if t.startswith("pass for this generation"):
            # don't sit on a pile of cash: passing with lots of unspent MC is costly
            spare = self.st.me.get("megacredits", 0) - 15
            # mild nudge only: never strong enough to make junk actions (selling patents) beat passing
            if self.st.money_weight() < 1.0:
                return -1.0 if spare > 0 else 0.0  # late: only pass when nothing positive is affordable
            return -0.5 if spare > 0 and self.st.gens_left > 1 else 0.0
        if t.startswith("end turn"):
            return 0.2
        if typ == "projectCard":
            return self.best_project(o, ctx) - (1.0 if "standard project" in t else 0)
        if "milestone" in t:
            if "milestone" in self.forgot:
                return -5
            urgent = any(m in text(o) for m in getattr(self, "urgent_ms", ()))
            return 5 * vpv + 10 + (10 if urgent else 0)  # 5 VP for 8 M€ and it denies the slot: always top priority
        if "fund an award" in t:
            if "award" in self.forgot or self.level <= 2:
                return -3
            return self.award_value(o, ctx)
        if "convert 8 heat" in t or ("heat" in t and "temperature" in t and "convert" in t):
            return st.global_value("temperature") - (2 if "convert" in self.forgot else 0)
        if "plants into greenery" in t or ("convert" in t and "greenery" in t):
            return st.global_value("oxygen") + vpv + 1 - (3 if "convert" in self.forgot else 0)
        if "perform an action" in t:
            if "action" in self.forgot:
                return -2
            return self.best_action_value(o)
        if "sell patents" in t:
            bad = [c for c in o.get("cards", []) if self.cv(c["name"]) - c.get("calculatedCost", 99) < -6]
            # only worth it when short of cash and cards are dead
            if self.st.me.get("megacredits", 0) > 20:
                return -5.0
            return 0.5 * len(bad) - 0.5
        if "trade" in t:
            return 8.0 if st.phase == "engine" else 6.0
        if "delegate" in t:
            return 2.5 if "lobby" in t or "free" in t else -1
        if "ceo" in t or "opg" in t or "once per game" in t:
            try:
                return ceo_mod.opg_action_score(st)
            except Exception:
                return 10 if st.gens_left <= 2 else -1.5
        return self.generic_value(o, ctx)

    def award_value(self, o, ctx):
        best = -10
        cost = 8
        m = re.search(r"(\d+)", text(o.get("title")))
        if m:
            cost = int(m.group(1))
        for sub in o.get("options", []):
            name = text(sub.get("title"))
            aw = next((a for a in self.st.g.get("awards", []) if a.get("name") == name), None)
            if not aw:
                continue
            scores = sorted(aw.get("scores", []), key=lambda s: -s["score"])
            mine = next((s["score"] for s in scores if s["color"] == self.st.my_color), 0)
            top = scores[0]["score"] if scores else 0
            second = scores[1]["score"] if len(scores) > 1 else 0
            if mine >= top and mine >= second + 2:
                exp = 5 * (0.9 if self.st.gens_left < 2 else 0.6)
            elif mine >= top and mine > second:
                exp = 3.0
            elif mine >= top:
                exp = 1.5
            else:
                exp = 0  # funding an award an opponent leads hands them VP
            best = max(best, exp * self.st.vp_value() - cost * self.st.money_weight())
        return best

    def best_action_value(self, o):
        vals = []
        for c in o.get("cards", []):
            a = behaviors().get(c["name"], {}).get("action")
            vals.append(behavior_value(a, self.st) if a else 3.0)
        return max(vals or [2.0])

    def generic_value(self, o, ctx):
        """Score a nested option by its text: gains positive, losses/skips negative."""
        t = text(o.get("title")).lower()
        v = 0.0
        nums = [int(x) for x in re.findall(r"\d+", t)] or [1]
        n = nums[0]
        words = {"megacredit": 1, "m€": 1, "steel": 2, "titanium": 3, "plant": 1.6, "energy": 1, "heat": 0.8,
                 "card": 3.5, "microbe": 1.5, "animal": 3, "floater": 1.8, "science": 2, "tr": 6, "temperature": 6,
                 "oxygen": 6, "ocean": 7, "venus": 5}
        for w, val in words.items():
            if w in t:
                v = max(v, n * val)
        if "production" in t:
            v *= max(1.0, self.st.gens_left * 0.6)
        if any(w in t for w in ("lose", "remove", "decrease", "spend", "pay")):
            v = -v * 0.5 if not any(w in t for w in ("opponent", "any player")) else v * 0.3
        if t.startswith("don't") or t.startswith("do nothing") or "skip" in t:
            v = -0.5
        if o["type"] == "or":
            v = max([self.generic_value(x, ctx) for x in o["options"]] or [v])
        return v

    # --- card selections ---
    def choose_cards(self, node, ctx):
        cards = [c for c in node["cards"] if not c.get("isDisabled")]
        lo, hi = node.get("min", 0), min(node.get("max", 1), len(cards))
        lo = min(lo, hi)
        t = text(node.get("title")).lower()
        noise = lambda: self.rng.gauss(0, self.k["temp"] + 2.0 * self.retry)
        if "sell" in t:
            bad = [c["name"] for c in cards if self.cv(c["name"]) - c.get("calculatedCost", 0) < -6]
            return bad[:hi] if len(bad) >= lo else [c["name"] for c in cards[:lo]]
        if "buy" in t:
            budget = self.st.me.get("megacredits", 0) if "initial" not in t else 34
            budget = max(0, budget - self.retry * 6)
            if self.k["plan"]:  # keep money for next generation's plays
                budget = budget * (0.9 if self.st.phase == "engine" else 0.6) + self.st.me.get("megacreditProduction", 0)
            if self.k.get("full") and "initial" not in t:
                # horizon check: only buy what we can realistically afford to play before the game ends
                me = self.st.me
                income = me.get("megacreditProduction", 0) + me.get("terraformRating", 20)
                future = self.budget() + income * min(self.st.gens_left, 3)
                in_hand = sum(c.get("calculatedCost", 0) for c in self.st.view.get("cardsInHand", []))
                room = future - in_hand
                cards = [c for c in cards if (self.cv(c["name"]) - c.get("calculatedCost", 0)) > 0 or len(cards) <= lo]
                ranked0 = sorted(cards, key=lambda c: -(self.cv(c["name"]) - c.get("calculatedCost", 0)))
                out = []
                for c in ranked0:
                    if len(out) >= hi or len(out) * 3 + 3 > self.st.me.get("megacredits", 0):
                        break
                    cost = c.get("calculatedCost", 0)
                    if cost + 3 <= room:
                        out.append(c["name"]); room -= cost + 3
                while len(out) < lo:
                    out.append(next(c["name"] for c in node["cards"] if c["name"] not in out))
                return out
            ranked = sorted(cards, key=lambda c: -(self.cv(c["name"]) - c.get("calculatedCost", 0) + noise()))
            out, spent = [], 0
            for c in ranked:
                if len(out) >= hi:
                    break
                net = self.cv(c["name"]) - (all_cards().get(c["name"], {}).get("cost", 10)) - 3
                if self.slip():
                    net += 6  # buys too many flashy cards
                if net > -1 and spent + 3 <= budget:
                    out.append(c["name"])
                    spent += 3
            while len(out) < lo:
                out.append(next(c["name"] for c in ranked if c["name"] not in out))
            return out
        if any(w in t for w in ("discard", "lose", "remove")):
            ranked = sorted(cards, key=lambda c: self.cv(c["name"]) + noise())
            return [c["name"] for c in ranked[:max(lo, min(hi, 1) if lo else 0) or lo]]
        if "add" in t and "resource" in t or "microbe" in t or "animal" in t or "floater" in t:
            own = {c["name"] for c in self.st.me.get("tableau", [])}
            ranked = sorted(cards, key=lambda c: -((5 if c["name"] in own else 0) +
                                                   (3 if isinstance(behaviors().get(c["name"], {}).get("vp"), dict) else 0) + noise()))
            return [c["name"] for c in ranked[:max(lo, 1 if hi else 0)]]
        if "corporation" in t:
            st0 = self.st
            ranked = sorted(cards, key=lambda c: -(self.corp_value(c["name"]) + noise()))
            return [c["name"] for c in ranked[:max(lo, 1)]]
        if self.k.get("full") and ("keep" in t or "draft" in t) and lo == hi == 1 and self.st.np > 1:
            # draft: our value, plus a little denial value (what the card would be worth to an opponent)
            ranked = sorted(cards, key=lambda c: -(self.cv(c["name"]) - c.get("calculatedCost", 0) * 0.5
                                                   + 0.25 * max(0, self.cv(c["name"]) - c.get("calculatedCost", 0))))
            return [ranked[0]["name"]]
        if "select ceo" in t or (lo == hi == 1 and cards and all(c["name"] in getattr(ceo_mod, "CEO", {}) for c in cards)):
            ranked = sorted(cards, key=lambda c: -(ceo_mod.select_value(c["name"], self.st) + noise()))
            return [c["name"] for c in ranked[:max(lo, 1)]]
        # default: keep/pick best (drafts, preludes, "select a card")
        ranked = sorted(cards, key=lambda c: -(self.cv(c["name"]) - 0.3 * c.get("calculatedCost", 0) + noise()))
        n = lo if lo > 0 else (1 if hi > 0 and "action" not in t else lo)
        return [c["name"] for c in ranked[:n]]

    def corp_value(self, name):
        bd = behaviors().get(name, {})
        v = (bd.get("startingMegaCredits") or 0) + behavior_value(bd.get("behavior"), self.st)
        v += behavior_value(bd.get("firstAction"), self.st) if isinstance(bd.get("firstAction"), dict) else 0
        return v

    def choose_project(self, cards, ctx):
        vals = [self.project_net(c, ctx) for c in cards]
        if self.k.get("full") and len(cards) > 1:
            plan = self.knapsack(cards, vals)
            if plan:
                # play the most valuable card that belongs to the best affordable bundle this generation
                return cards[max(plan, key=lambda i: vals[i])]
        return cards[self.pick(vals)]

    def budget(self):
        me = self.st.me
        return me.get("megacredits", 0) + 2 * me.get("steel", 0) + 3 * me.get("titanium", 0)

    def knapsack(self, cards, vals):
        """0/1 knapsack over this generation's money: which plays maximize total net value."""
        B = int(self.budget())
        best = {0: (0.0, [])}
        for i, (c, v) in enumerate(zip(cards, vals)):
            if v <= 0:
                continue
            cost = int(c.get("calculatedCost", 0))
            for used, (tot, items) in list(best.items()):
                nu = used + cost
                if nu <= B and (nu not in best or best[nu][0] < tot + v):
                    best[nu] = (tot + v, items + [i])
        tot, items = max(best.values(), key=lambda x: x[0])
        return items

    # --- spaces, players, amounts ---
    def choose_space(self, node, ctx):
        t = text(node.get("title")).lower()
        adj = self.st.adjacency()
        sp = self.st.spaces
        me = self.st.my_color
        vals = []
        for sid in node["spaces"]:
            s = sp.get(sid, {})
            v = sum(BONUS_V.get(b, 0.5) for b in s.get("bonus", []))
            for n in adj.get(sid, []):
                ns = sp.get(n, {})
                tt, col = ns.get("tileType"), ns.get("color")
                if tt == 1:
                    v += 2  # ocean adjacency bonus
                if "city" in t:
                    if tt == 0:
                        v += 1.5
                    if tt is None and ns.get("spaceType") == "land":
                        v += 0.4  # room for future greeneries
                elif "greenery" in t or "forest" in t:
                    if tt == 2 and col == me:
                        v += 3
                    elif tt == 0 and col == me:
                        v += 0.5
                    elif tt == 2:
                        v -= 1  # gives an opponent's city a VP
                elif "ocean" in t:
                    if col and col != me:
                        v -= 0.3
            vals.append(v)
        return node["spaces"][self.pick(vals)]

    def choose(self, seq, ctx):
        seq = list(seq)
        if seq and isinstance(seq[0], str) and self.st and any(x in self.st.colors for x in seq):
            opps = sorted(self.st.opps, key=lambda p: -p.get("terraformRating", 0))
            harmful = True
            for p in opps:
                if p["color"] in seq:
                    return p["color"] if self.level >= 3 or not self.slip() else self.rng.choice(seq)
            return seq[0]
        return self.rng.choice(seq)

    def choose_amount(self, node, ctx):
        if node.get("maxByDefault", True) or self.level >= 3:
            return node["max"]
        return self.rng.randint(node["min"], node["max"])
