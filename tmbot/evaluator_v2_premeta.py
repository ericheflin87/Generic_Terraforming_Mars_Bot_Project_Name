"""v2 evaluator: situational, rollout-based valuation (no fixed phases, no hard thresholds).

Every decision reads the live table and asks one question: "how many VP does this add by the end
of the game, given how many generations are probably left?"  Values are still returned in
"M€-now" units (VP / value-of-a-M€-today) so the move builder and payment code are unchanged.

Core pieces
- Pace model: generations left from the global steps remaining and the *observed* rate at which the
  whole table is closing them (own history + heat/plant stockpiles that are about to convert),
  as a small distribution (G-1, G, G+1) instead of a single number.
- Rollout of a delta: production / stock / TR / cards / discounts / blue actions are played forward
  generation by generation; every M€ that arrives with k generations left converts to VP at
  vp_per_mc(k), which compounds when there is time to reinvest and collapses to the
  greenery-standard-project rate in the last generation. So engine-vs-VP emerges by itself.
- Opponent model: each player's VP growth rate (TR, production, tableau) tracked per generation;
  used to project award winners at game end, milestone races, and whether we gain by speeding up or
  slowing the end of the game (raising a global moves the end closer for everybody).
The old evaluator is kept untouched as evaluator_v1.py.
"""
import json, math, re
from .briefing import all_cards
from . import evaluator_v1 as v1
from .evaluator_v1 import behaviors, LEVELS, SP_TABLE, BONUS_V  # noqa: F401  (re-exported)
from .moves import text
from . import ceo as ceo_mod

GROWTH = float(__import__("os").environ.get("TMBOT_GROWTH", 0.05))  # engine return per generation of a reinvested M€ (tuned on local self-play)
import os as _os
ABL = set(_os.environ.get("TMBOT_ABL", "").split(","))  # tuning only: ablate parts back to v1
KB = float(_os.environ.get("TMBOT_KB", 2.0))   # end-timing bias strength
KP = float(_os.environ.get("TMBOT_KP", 1.3))   # production weight
KD = float(_os.environ.get("TMBOT_KD", 1.5))   # extra card-draw value
LATE_RATE = 2.0 / 23   # VP per M€ when nothing is left but greenery standard projects (1 VP + 1 TR)


def vp_per_mc(k):
    """Marginal VP of one M€ that can still be spent with k generations left (k may be fractional)."""
    if k <= 0:
        return 0.0
    k = min(k, 9.0)
    return LATE_RATE * (1 + GROWTH) ** max(0.0, k - 1) * min(1.0, k)


def _total(p):
    return (p.get("victoryPointsBreakdown") or {}).get("total") or p.get("terraformRating", 20)


def _mcprod(p):
    return p.get("megaCreditProduction") or p.get("megacreditProduction") or 0


def engine_income(p):
    """Rough M€-equivalent income per generation of a player (what their engine produces)."""
    return (_mcprod(p) + p.get("terraformRating", 20) + 1.8 * (p.get("steelProduction") or 0)
            + 2.6 * (p.get("titaniumProduction") or 0) + 1.6 * (p.get("plantProduction") or 0)
            + 0.8 * (p.get("energyProduction") or 0) + 0.5 * (p.get("heatProduction") or 0))


class State(v1.State):
    """Live table read. Same fields as v1.State (so shared helpers still work) plus a pace model."""
    def __init__(self, view, pace_hist=None):
        super().__init__(view)
        g, players = self.g, view["players"]
        gen = g.get("generation", 1)
        steps = self.steps_left
        # steps the table is about to take for free: heat and plant stockpiles convert next turn
        imminent = 0.0
        for p in players:
            if self.temp_left:
                imminent += min(self.temp_left, (p.get("heat", 0) or 0) // 8) * 0.7
            if self.oxy_left:
                imminent += min(self.oxy_left, (p.get("plants", 0) or 0) // 8) * 0.7
        prior = 2.2 + 1.6 * min(self.np, 5) + (1 if g.get("gameOptions", {}).get("solarPhaseOption") else 0)
        prior *= 1.0 + 0.06 * max(0, gen - 4)  # engines accelerate
        pace = prior
        if pace_hist and len(pace_hist) >= 2:
            gens = sorted(pace_hist)
            span = gens[-1] - gens[0]
            if span > 0:
                obs = (pace_hist[gens[0]] - pace_hist[gens[-1]]) / span
                # recent generations matter more: blend last-gen rate too
                if len(gens) >= 3:
                    obs = 0.5 * obs + 0.5 * (pace_hist[gens[-2]] - pace_hist[gens[-1]])
                obs *= 1.0 + 0.06 * max(0, gen - 6)
                w = min(1.0, span / 3)
                pace = max(1.5, w * obs + (1 - w) * prior)
        if "pace" in ABL:
            pace = prior
        self.pace = pace
        if self.np == 1:
            pass  # solo keeps the fixed-length game from v1
        else:
            self.gens_left = max(1.0, (steps - imminent) / pace + 0.5) if steps > 0 else 1.0
        # Moon rates advance far slower than Mars/Venus parameters. Counting moon_left at the
        # Mars pace collapses gens_left to ~3 while 20+ moon steps remain, which makes _buy
        # refuse every card (room = future - hand_cost goes negative). Floor by a slow moon pace.
        if getattr(self, "moon_left", 0) > 0:
            moon_pace = 0.5 + 0.2 * min(self.np, 5)  # ~1.5 rates/gen in 5p, ~0.9 in 2p
            self.gens_left = max(self.gens_left, self.moon_left / max(0.4, moon_pace) + 0.5)
        # Venus completion is also slow when still required and unfinished
        if (self.g.get("gameOptions") or {}).get("requiresVenusTrackCompletion") and self.venus_left > 0:
            venus_pace = 0.4 + 0.15 * min(self.np, 5)
            self.gens_left = max(self.gens_left, self.venus_left / max(0.3, venus_pace) + 0.5)
        self.phase = "engine" if self.gens_left > 3 else "cashout"  # legacy field only (v1 helpers)
        self.u0 = vp_per_mc(self.gens_left)
        self.end_bias = 0.0
        self.rush = False
        self.players = players
        self.me_p = next((p for p in players if p["color"] == self.my_color), self.me)

    # ---- pace distribution (rollout over uncertainty in game length) ----
    def g_samples(self):
        G = self.gens_left
        if self.np == 1 or G <= 1.05:
            return [(G, 1.0)]
        return [(max(1.0, G - 1), 0.25), (G, 0.5), (G + 1, 0.25)]

    # ---- unit conversions ----
    def mc(self, vp):
        """VP -> M€-now units."""
        return vp / max(self.u0, 1e-3)

    def vp_value(self):
        return self.mc(1.0)

    def money_weight(self):
        # a M€ kept is worth what it can buy next generation; in the last generation leftover cash is ~0
        if self.gens_left <= 1.05:
            return 0.05
        return min(1.0, vp_per_mc(self.gens_left - 1) / self.u0 + 0.05)

    # ---- rollout of a stream ----
    def stream_vp(self, per_gen_vp_fn):
        """Expected VP of something that pays every remaining production phase. per_gen_vp_fn(k)->VP
        for a payment arriving with k generations left to use it."""
        tot = 0.0
        for G, w in self.g_samples():
            k, s = G - 1, 0.0  # production phase at end of this gen: first payment has G-1 gens to spend
            while k > -0.5:
                s += per_gen_vp_fn(max(0.0, k))
                k -= 1
            tot += w * s
        return tot

    def tr_value(self):
        """TR: 1 VP + 1 M€ per remaining production phase, minus Reds tax."""
        return self.mc(1.0) + self.mc(self.stream_vp(vp_per_mc)) - self.tr_tax

    def global_value(self, param):
        left = {"temperature": self.temp_left, "oxygen": self.oxy_left, "oceans": self.ocean_left,
                "venus": self.venus_left}.get(param, 1)
        if left <= 0:
            return 0.0
        v = self.tr_value() + self.end_bias
        return v

    def prod_value(self, kind, n):
        if n == 0:
            return 0.0
        if kind == "megacredits":
            vp = self.stream_vp(vp_per_mc)
        elif kind == "steel":
            vp = self.stream_vp(lambda k: 1.8 * vp_per_mc(k))
        elif kind == "titanium":
            vp = self.stream_vp(lambda k: 2.6 * vp_per_mc(k))
        elif kind == "plants":
            # 8 plants -> greenery: 1 VP + TR (if oxygen left) + city adjacency; or just M€-ish if late
            gvp = 1.0 + (1.0 if self.oxy_left > 0 else 0.0) + 0.3
            vp = self.stream_vp(lambda k: max(gvp / 8.0, 1.6 * vp_per_mc(k)) if k >= 0 else 0)
            vp *= 0.85  # last partial batch of plants is often wasted
        elif kind == "heat":
            hv = 1.0 / 8.0 if self.temp_left > 0 else 0.0
            vp = self.stream_vp(lambda k: max(hv * (1.0 + (k > 0)), 0.3 * vp_per_mc(k)))
        elif kind == "energy":
            vp = self.stream_vp(lambda k: 1.3 * vp_per_mc(k) + (1 / 16.0 if self.temp_left else 0))
        else:
            vp = self.stream_vp(vp_per_mc)
        return self.mc(vp) * n if n > 0 else self.mc(vp) * n * 1.0


def behavior_value(b, st, know=1.0):
    """Rollout value (M€-now) of a behavior dict."""
    if not b:
        return 0.0
    v = 0.0
    for k, n in (b.get("production") or {}).items():
        if isinstance(n, (int, float)):
            v += st.prod_value(k, n) * KP
    for k, n in (b.get("stock") or {}).items():
        if isinstance(n, (int, float)):
            if k == "plants":
                v += n * max(1.2, st.mc((2.0 if st.oxy_left else 1.0) / 8))
            elif k == "heat":
                v += n * (st.mc(1 / 8) if st.temp_left else 0.2)
            else:
                v += n * v1.STOCK_V.get(k, 1.0)
    for k, n in (b.get("global") or {}).items():
        if isinstance(n, (int, float)):
            v += n * st.global_value(k)
    if isinstance(b.get("tr"), (int, float)):
        v += b["tr"] * st.tr_value()
    if "ocean" in b:
        v += st.global_value("oceans") + 2
    if "greenery" in b:
        v += st.global_value("oxygen") + st.vp_value() + st.mc(0.3)
    if "city" in b:
        # a city scores its adjacent greeneries (ours and others') plus board M€; better with time left
        v += st.mc(1.0 + min(2.5, 0.35 * st.gens_left)) + 2
    if "tile" in b:
        v += 3
    dc = b.get("drawCard")
    cnt = dc if isinstance(dc, (int, float)) else (dc.get("count", 1) if isinstance(dc, dict) and isinstance(dc.get("count", 1), (int, float)) else (1 if dc else 0))
    if cnt:
        v += cnt * card_draw_value(st)
    if "colonies" in b or "colony" in b:
        v += 4 + st.mc(st.stream_vp(lambda k: 2.5 * vp_per_mc(k)))
    if "decreaseAnyProduction" in b or "removeAnyPlants" in b:
        v += 1.5 if st.np > 1 else 0
    if b.get("addResources") or b.get("addResourcesToAnyCard"):
        v += 2
    if "titaniumValue" in b or "steelValue" in b:
        v += st.mc(st.stream_vp(lambda k: 1.2 * vp_per_mc(k)))
    if b.get("or"):
        opts = b["or"].get("behaviors") or []
        v += max([behavior_value(o, st, know) for o in opts] or [0])
    return v * know


def card_draw_value(st):
    """A drawn card is an option: worth more with time to play it (Eric's 'hold cards' style)."""
    return 1.5 + KD + 2.5 * min(1.0, (st.gens_left - 0.5) / 3)


def cards_per_gen(st):
    me = st.me_p
    return 2.5 + min(4.0, engine_income(me) / 12.0)


def card_value(name, st, know=1.0, played=False):
    c, bd = all_cards().get(name, {}), behaviors().get(name, {})
    G = st.gens_left
    v = behavior_value(bd.get("behavior"), st, know)
    vp = bd.get("vp", c.get("victoryPoints"))
    if isinstance(vp, (int, float)):
        v += st.mc(vp)
    elif isinstance(vp, dict):
        if "resourcesHere" in vp:
            per = vp.get("per", 1) or 1
            gens_of_actions = max(0.0, G - 0.5)
            v += st.mc(gens_of_actions * (1.0 if c.get("hasAction") else 0.5) / per)
        elif "tag" in vp:
            v += st.mc(1.5 + 0.25 * G)
        else:
            v += st.mc(1.5)
    if c.get("hasAction"):
        av = behavior_value(bd.get("action"), st, know) if bd.get("action") else 3.0
        # used once per generation for the rest of the game: value each use in its own generation
        per_use = max(1.0, av) * 0.8
        v += per_use * max(0.0, G - 0.5)
    if c.get("cardDiscount"):
        disc = c["cardDiscount"]
        amt = (disc[0] if isinstance(disc, list) else disc).get("amount", 1) if disc else 1
        share = 1.0 if not (isinstance(disc, dict) and disc.get("tag")) and not (isinstance(disc, list) and disc and disc[0].get("tag")) else 0.4
        v += st.mc(st.stream_vp(lambda k: amt * share * cards_per_gen(st) * vp_per_mc(k + 1)))
    tags = c.get("tags", [])
    v += 0.6 * len([t for t in tags if t != "event"]) * min(1.0, G / 4)
    if "science" in tags:
        v += 0.8 * min(1.0, G / 3)
    if c.get("type") == "active" and not c.get("hasAction") and not bd.get("behavior") and not vp:
        v += 2.0 * max(0.0, G - 0.5)  # ongoing effect we do not model precisely
    sm = bd.get("startingMegaCredits") or c.get("startingMegaCredits")
    if sm:
        v += sm
    return v


class Brain(v1.Brain):
    """Same interface and level knobs as v1; valuation is the rollout model above."""

    def observe(self, view):
        hist = self.__dict__.setdefault("pace_hist", {})
        g = view["game"]
        gnum = g.get("generation", 1)
        tmp = v1.State(view)
        hist.setdefault(gnum, tmp.steps_left)
        self.st = State(view, hist if self.k["plan"] else None)
        st = self.st
        if gnum != self.gen:
            self.gen = gnum
            self.forgot = set()
            for thing in ("action", "milestone", "award", "convert"):
                if self.rng.random() < self.k["mistake"]:
                    self.forgot.add(thing)
            # per-player score history -> growth rates (opponent model)
            sh = self.__dict__.setdefault("score_hist", {})
            for p in view["players"]:
                sh.setdefault(p["color"], {})[gnum] = _total(p)
        if not self.k["plan"]:
            return
        try:
            self.plan_lanes()
        except Exception:
            self.lane = {}
        # end-of-game timing: do we gain or lose by the game ending sooner?
        rates = {p["color"]: self.vp_rate(p) for p in view["players"]}
        mine = _total(st.me_p) + rates[st.my_color] * st.gens_left
        opp = [(_total(p) + rates[p["color"]] * st.gens_left, rates[p["color"]]) for p in st.opps]
        if opp:
            best_proj, best_rate = max(opp)
            # one step closes ~1/pace of a generation: worth (my rate - leader's rate) per generation
            delta = (rates[st.my_color] - best_rate) / max(st.pace, 1.0)
            lead = mine - best_proj
            bias = -st.mc(delta)  # ending sooner forfeits my faster growth
            if lead > 0 and delta < 0:
                bias = st.mc(-delta) * 1.3  # ahead and slower: rush
            st.end_bias = max(-8.0 * KB, min(8.0 * KB, bias * KB)) if self.level >= 4 and "bias" not in ABL else 0.0

    def vp_rate(self, p):
        """VP per generation a player is adding: observed history blended with an engine estimate."""
        est = 1.2 + engine_income(p) * 0.09 + 0.15 * len(p.get("tableau", []) or [])
        h = getattr(self, "score_hist", {}).get(p["color"], {})
        if len(h) >= 2:
            gs = sorted(h)
            obs = (h[gs[-1]] - h[gs[0]]) / max(1, gs[-1] - gs[0])
            return 0.5 * obs + 0.5 * est
        return est

    def cv(self, name):
        v = card_value(name, self.st, self.k["know"])
        if self.level >= 4 and getattr(self, "lane", None):
            v += self.lane_bonus(name)
        return v

    # ---- projections used by award / milestone / pass decisions ----
    def project_award(self, aw):
        """P(1st), P(2nd) for me at game end, from current scores and each player's trend."""
        st = self.st
        sc = {x["color"]: x["score"] for x in aw.get("scores", [])}
        if not sc:
            return 0.0, 0.0
        tags, feats, _ = self._needs(self.briefing.award_rules.get(aw["name"], "") if self.briefing else "")
        proj = {}
        for p in st.players:
            cur = sc.get(p["color"], 0)
            # growth: tag/feature awards grow with cards played; scale by engine
            grow = (0.35 + engine_income(p) / 60.0) * (1.0 if tags or feats else 0.6)
            proj[p["color"]] = cur * (1 + 0.04 * st.gens_left) + grow * st.gens_left
        mine = proj.get(st.my_color, 0)
        sigma = 1.0 + 0.6 * st.gens_left
        others = sorted([v for c, v in proj.items() if c != st.my_color], reverse=True)
        def beat(x):
            return 1 / (1 + math.exp(-(mine - x) / sigma))
        p_first = 1.0
        for x in others:
            p_first *= beat(x)
        p_second = 0.0
        if others:
            p_top2 = beat(others[1]) if len(others) > 1 else 1.0
            p_second = max(0.0, p_top2 - p_first) if st.np > 2 else 0.0
        return p_first, p_second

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
            p1, p2 = self.project_award(aw)
            if "award" in ABL:
                return super().award_value(o, ctx)
            if self.level >= 4 and p1 < 0.55:
                continue  # rule from game 2: only fund awards we project to win at game end
            exp = 5 * p1 + 2 * p2
            # funding also gives opponents a shot at the 2nd/1st prize: count it against us
            opp_gain = (1 - p1) * 5 / max(1, self.st.np - 1)
            best = max(best, self.st.mc(exp - 0.5 * opp_gain) - cost * self.st.money_weight())
        return best

    def milestone_value(self, o):
        st = self.st
        cost = 8
        m = re.search(r"(\d+)", text(o.get("title")))
        if m:
            cost = int(m.group(1))
        urgent = any(x in text(o) for x in getattr(self, "urgent_ms", ()))
        # 5 VP now, plus denial: any opponent (bot seats included) could take the slot
        return st.mc(5 + (2.0 if urgent else 0.5)) - cost * st.money_weight() + 6

    def option_value(self, o, ctx):
        t = text(o.get("title")).lower()
        st = self.st
        if t.strip() == "undo last action":
            return -1e9
        if t.startswith("pass for this generation"):
            # holding money is fine when there's time to use it; in the last generation it's wasted.
            spare = max(0, st.me.get("megacredits", 0) - 8)
            lost = spare * (1 - st.money_weight()) * 0.15
            return -lost
        if "milestone" in t:
            if "milestone" in self.forgot:
                return -5
            return self.milestone_value(o)
        if "trade" in t:
            # a trade is a few resources now: worth more with time left to use them
            return 4.0 + 1.5 * min(3.0, st.gens_left)
        if "convert 8 heat" in t or ("heat" in t and "temperature" in t and "convert" in t):
            return st.global_value("temperature") - (2 if "convert" in self.forgot else 0)
        if "plants into greenery" in t or ("convert" in t and "greenery" in t):
            return st.global_value("oxygen") + st.vp_value() + 1 - (3 if "convert" in self.forgot else 0)
        if "ceo" in t or "opg" in t or "once per game" in t:
            return ceo_mod.opg_action_score(st)
        sub = ceo_mod.score_ceo_suboption(o, st)
        if sub is not None:
            return sub
        return super().option_value(o, ctx)

    def corp_value(self, name):
        bd = behaviors().get(name, {})
        start = bd.get("startingMegaCredits") or all_cards().get(name, {}).get("startingMegaCredits") or 0
        v = start + behavior_value(bd.get("behavior"), self.st)
        v += behavior_value(bd.get("firstAction"), self.st) if isinstance(bd.get("firstAction"), dict) else 0
        # Merger pays 42 after picking: corps that leave you solvent after the fee are better
        if any((x.get("name") == "Merger") for x in (self.st.me.get("tableau") or [])):
            v += 0.25 * start
            if start < 42:
                v -= (42 - start) * 0.15
        return v

    def project_net(self, c, ctx):
        name, cost = c["name"], c.get("calculatedCost", 0)
        if ":SP" in name or c.get("standardProjectCanPayWith") is not None:
            eff = next((e for k, e in SP_TABLE if k in name), None)
            v = behavior_value(eff, self.st) if eff else 1.0
        else:
            v = self.cv(name)
        me = self.st.me
        if cost > me.get("megacredits", 0) + me.get("steel", 0) * 2 + me.get("titanium", 0) * 3:
            return -50
        return v - cost * self.st.money_weight()

    def best_action_value(self, o):
        vals = []
        for c in o.get("cards", []):
            a = behaviors().get(c["name"], {}).get("action")
            vals.append(behavior_value(a, self.st) if a else 3.0)
        return max(vals or [2.0])

    def choose_cards(self, node, ctx):
        t = text(node.get("title")).lower()
        if "buy" in t and self.k.get("full") and "initial" not in t and "buy" not in ABL:
            return self._buy(node)
        cards = [c for c in node["cards"] if not c.get("isDisabled")]
        lo, hi = node.get("min", 0), min(node.get("max", 1), len(cards))
        lo = min(lo, hi)
        # Setup / Co-leadership: pick the CEO that fits corp, preludes, and table
        if ("select ceo" in t or (lo == hi == 1 and cards and all(c["name"] in ceo_mod.CEO for c in cards))):
            ranked = sorted(cards, key=lambda c: -ceo_mod.select_value(c["name"], self.st, ctx))
            return [c["name"] for c in ranked[:max(lo, 1)]]
        # Merger second corporation: same corp_value, but bias to high starting MC (pay 42)
        if "corporation" in t and any(
            (x.get("name") == "Merger") for x in (self.st.me.get("tableau") or [])
        ):
            ranked = sorted(cards, key=lambda c: -(self.corp_value(c["name"]) + 0.15 * (
                (behaviors().get(c["name"]) or {}).get("startingMegaCredits")
                or all_cards().get(c["name"], {}).get("startingMegaCredits") or 0)))
            return [c["name"] for c in ranked[:max(lo, 1)]]
        return super().choose_cards(node, ctx)

    def _buy(self, node):
        """Buy cards whose rollout value beats price + the 3 M€ to keep them, given money we can raise
        before the game ends. Early on this keeps a fat hand like Eric; late it buys almost nothing."""
        st, me = self.st, self.st.me
        cards = [c for c in node["cards"] if not c.get("isDisabled")]
        lo, hi = node.get("min", 0), min(node.get("max", 1), len(cards))
        income = _mcprod(me) + me.get("terraformRating", 20)
        # Include this generation's spendable cash plus income over remaining gens
        future = self.budget() + income * max(0.0, st.gens_left - 0.5)
        hand = st.view.get("cardsInHand", [])
        mw = st.money_weight()
        # Only reserve budget for hand cards that still look worth playing; a fat hand of
        # dead expensive cards must not zero out research buys (regression: gen 8 empty buys).
        committed = 0.0
        for c in hand:
            cost = c.get("calculatedCost", 0) or 0
            if cost > 0 and self.cv(c["name"]) > cost * mw * 0.4:
                committed += cost
        room = future - min(committed, future * 0.65)
        scored = []
        for c in cards:
            cost = c.get("calculatedCost", all_cards().get(c["name"], {}).get("cost", 10))
            net = self.cv(c["name"]) - cost * mw - 3
            scored.append((net, cost, c["name"]))
        scored.sort(reverse=True)
        out, cash = [], me.get("megacredits", 0)
        for net, cost, name in scored:
            if len(out) >= hi or (len(out) + 1) * 3 > cash:
                break
            if net > 0 and cost <= room:
                out.append(name); room -= cost
        for _, _, name in scored:
            if len(out) >= lo:
                break
            if name not in out:
                out.append(name)
        return out
