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
from . import meta_priors as meta
from . import eric_style as eric
from . import actions as acts
from . import tierlist as tier
from . import colonies as col
from . import custom
from . import triggers as trg
from . import awards as awd
from . import countable as cnt

GROWTH = float(__import__("os").environ.get("TMBOT_GROWTH", 0.20))  # return per generation of a reinvested M€.
# 0.20 reproduces the community value table for 3p/WGT (1 M€-prod ~5-6 M€ in gen 1, 1 TR ~7.5 M€,
# Ti-prod ~12.5); see STRATEGY_RESEARCH.md. The old 0.05 valued production ~3x too high.
import os as _os
ABL = set(_os.environ.get("TMBOT_ABL", "").split(","))  # tuning only: ablate parts back to v1
KB = float(_os.environ.get("TMBOT_KB", 2.0))   # end-timing bias strength
KP = float(_os.environ.get("TMBOT_KP", 1.0))   # production weight (1.0 = calibrated rollout, no extra push)
# Dec 5: M€/steel/titanium production multiplier while 6+ gens remain. Bots' M€ production sat at
# 0-5 until gen 7-8 in four live games (Eric's ended at 100+) and at 4 by gen 5 in local self-play.
# Bench knob, off (1.0). Dec 5 bench, 24 paired 3p games, seeds 7600: kpm=1.5 raised M€ production
# (gen 5: 10.1 vs 6.0, gen 10: 25.1 vs 18.2, end 53.8 vs 47.6) but LOST -9.9 ± 5.4 VP, 3 wins of 24.
# More income alone doesn't convert to points; the extra went into production instead of VP.
KPM = 1.0
# Bench knob: last generation the kpm boost applies in (99 = no limit).
# Dec 5: kpm=1.2 with kpmg=4 (boost only in gens 1-4): seeds 7600 +9.7 +/- 7.6 VP, 12/24 wins;
# confirm on seeds 8600 +2.0 +/- 7.3, 8/24 (even). Not confirmed, stays off. Income rose both runs
# (end 57.5/55.8 vs 51.1/50.6) but the VP gain did not repeat.
KPMG = 99
# Bench knob: weigh greenery gifts to an opponent's city by opp_weight (see _gift_w). Off.
# Dec 5 bench, 24 paired 4p games, seeds 7600: -5.8 +/- 5.0 VP, 4/24 wins (even = 6); its seats
# were already behind at gen 5 (5.7 vs 8.1 M€ prod). Bots don't ring cities like Eric, so the bench
# can't show the gain from his games. Not proven, stays off.
GFL = 0
# Nov 16, knob kp=1.4: +3.9 +/- 4.9 (72 games, old bench setup) and +0.2 +/- 5.4 (72 games, Eric's
# template). On the template it raised M€ production (21 vs 16 at gen 10, 65 vs 55 at the end) and
# the score did not move: the bots do not turn extra late income into points. Fix that first.
KD = float(_os.environ.get("TMBOT_KD", 0.0))   # extra card-draw value (calibrated: a card ~3.5 M€ early, ~2 late)
ERIC_W = float(_os.environ.get("TMBOT_ERIC_W", 0.3))  # weight of the Eric-style frequency priors
LATE_RATE = 2.0 / 23   # VP per M€ when nothing is left but greenery standard projects (1 VP + 1 TR)

from .knobs import knob, install as _install_knobs  # per-seat bench knobs (live seats: defaults)


def vp_per_mc(k):
    """Marginal VP of one M€ that can still be spent with k generations left (k may be fractional)."""
    if k <= 0:
        return 0.0
    k = min(k, 9.0)
    return LATE_RATE * (1 + knob("growth", GROWTH)) ** max(0.0, k - 1) * min(1.0, k)


def _total(p):
    return (p.get("victoryPointsBreakdown") or {}).get("total") or p.get("terraformRating", 20)


def _mcprod(p):
    return p.get("megaCreditProduction") or p.get("megacreditProduction") or 0


def engine_income(p):
    """Rough M€-equivalent income per generation of a player (what their engine produces)."""
    return (_mcprod(p) + p.get("terraformRating", 20) + 1.8 * (p.get("steelProduction") or 0)
            + 2.6 * (p.get("titaniumProduction") or 0) + 1.6 * (p.get("plantProduction") or 0)
            + 0.8 * (p.get("energyProduction") or 0) + 0.5 * (p.get("heatProduction") or 0))


# Game-length tunables, fitted by replaying 5 of Eric's games (Nov 2: mean miss 0.89 gens, overestimates x1.5).
# rush (Nov 6): Moon/Venus catch-up speed once Mars is done, steps per player per generation, fitted on
# 10 archived games weighting underestimates double (late-game error 0.61 -> 0.52, underestimate 0.45 -> 0.15)
PACE = dict(grow=0.12, wdiv=6.0, floor=1.0, floor_gen=6, taper=0.0, share=1.0, rush=1.5, recent=0.5)
if "rush" in ABL:
    PACE["rush"] = 0.0  # bench switch: the old whole-table catch-up
TRADE_FIRST_MIN = 2.0  # net M€ a trade must clear to be taken before ordinary plays
# Nov 7: award projections fitted on the live archives + slot denial (aw2). Bench knob; live default.
AW2 = 0
CITYV = 0  # city priced by the greeneries we can put next to it (Nov 13); bench knob
DUO = 0  # 2p pace prior (Nov 13, tfmbot games); bench knob
FIN = 0  # exact scoring in the last generation (fin_* below); 4 benches on both sides of zero
GEV = 1  # delegates count the global event about to resolve (globalevents.py); +12 +/- 5 VP, 48 3p games
TRADEFLOOR = 1  # a trade that loses value never beats passing (Nov 13: Venus trade for 0 resources)
TGT = 1  # attacks: aim at the projected winner, price the damage that lands, stop skipping plant removal.
# Bench: 3p +4.4 +/- 11.7 and +12.7 +/- 7.9 (about +10 +/- 6.5 over 48 games), 1v1 +6.5 +/- 5.1.
# Control with a dummy knob on the same bench: +2.1 +/- 7.3.
# Nov 16 (bench knobs "hold", "latebuy"), from the buy log of 9 bench games (1,018 research phases):
# - gens 2-5: half a card per research phase was turned down for budget alone, at a median value of
#   +11 M€ over its price. Eric holds 7-9 cards by gen 3-5 to the bots' 4 and plays the money ones
#   first. hold buys a card worth hold_bar over the bar even when the next generations' money is
#   spoken for, as long as three generations of income could pay for it.
# - gens 11+: 67 M€ in hand, 3 cards, and one offered card per phase declined at -1..-5 M€ net, i.e.
#   worth its price but not the 3 M€ fee. The money then went to standard projects (more than half
#   of late spending). latebuy waives the fee test when cash is plentiful and the hand is thin.
# Bench on Eric's current template (Nov 16, 48 games each, error over deals): hold -10.2 +/- 8.0,
# latebuy -3.4 +/- 7.3. Both bought more (43.5 and 45 cards to 42) and ended with no more income
# or points. Off. The late shortage of cards is real; paying 3 M€ for marginal ones is not the cure.
HOLD = 0
HOLD_BAR = 6.0
LATEBUY = 0
MSP = 0  # weight on milestone planning (milestones.py): cards and tiles priced by the race they move us in; msp=1 benched -18.3 Nov 28
CITY2 = 0  # city/greenery placement priced in end-game VP; bench before turning on
CUST = 0  # custom.py: effects the exported card data doesn't carry (Nov 16); bench knob
BFIRST = 1  # build our colony on a tile before trading there in the same turn (Nov 29, pe8f711a6ae1); bench knob
SPICK = 0  # the pick inside the SP menu gets the same early adjustments as the menu (Nov 28, geff82f618b4e); bench knob
COLSP = 6  # extra M EUR for an early Build Colony SP (Nov 28, gee17645ef792); bench knob
ACTDN = 1  # actv's other half: weak actions priced below the flat 3 M EUR a use (Nov 27); bench knob
ACTV = 0.0  # price a card's action by what it does instead of a flat 3 M€ a use (Nov 16); bench knob
# Nov 16-17 benches on Eric's template (one changed bot vs two baseline bots, paired deals):
#   cust=1     -7.3 +/- 6.0 (48), +5.9 +/- 9.0 (24), -0.2 +/- 5.1 (48): flat. Income +10 M€ at the
#              end, card VP and TR down: the bots buy the newly priced engine cards and don't cash in.
#   actv=0.6   -4.2 +/- 5.6 (48)
#   etrade=3.5 +17.2 +/- 11.3 (24), -2.5 +/- 5.8 (48); estep=3 -8.7 +/- 6.4; colw=1.4 +0.4 +/- 7.6
#   city2+cityv -11.6 +/- 6.3; msp=1 -1.2 +/- 5.4; kp=0.75 -5.8 +/- 5.9; growth=0.12 +5.2 +/- 5.9
# Nov 8: value countables ("1 M€ production per Earth tag", "1 VP per Jovian tag") from the table
# instead of skipping them (production) or guessing flat (VP); see countable.py. Bench knob "cnt".
# Bench (36 paired games vs the old code): +11.7 +- 8.1 VP, M€ production at gen 10 19 vs 15.
CNT = 1
# Nov 8: money's shadow price (bench knob "lam"). When the hand holds more good plays than the next
# two generations of money can pay for, a M€ is worth what the best play it can't reach returns per
# M€ (value / cost), not 1. Costs and money income are both scaled by it, so income and high-return
# cards go first and low-return spending (standard projects, marginal cards) waits. Capped at LAM_MAX.
LAM = 1
LAM_MAX = 1.5
# Nov 8: a tag counts for more while a card in hand will count it when played (space tags before
# Satellites). Bench knob "hsyn". With LAM, on top of CNT: +8.0 +- 6.4 VP (36 games); all three
# against the old code on fresh deals: +18.0 +- 8.6 VP, 18 of 36 games won.
HSYN = 1
# Nov 8, game s147332b27dc (bench knob "poor"): with under 3 M€ production the buy step allowed one
# card a generation, cheap ones only, so Host sat at 1 M€ production for nine generations buying one
# card each time. Poor now means: buy up to three cards that pay back fast (M€/steel/titanium
# production) or can be played now, and keep away from cards whose requirements are far off.
POOR = 1  # bench, 72 games with dly: +9.2 +- 5.2 VP, 19/72 wins (26%); on from Nov 10 for live play
# Nov 8, same game (bench knob "kbuy"): the opening buy took the best card first and then whatever
# still fit, so Earth Elevator (43 M€) crowded out Tropical Resort (+3 M€ production for 13) and
# Darkside Mining Syndicate. kbuy picks the best set that fits the gen 1-2 budget, and counts the
# first production phase of an income card toward that budget.
KBUY = 0
# Nov 8, same game (bench knob "dly"): a card we can't play yet was valued as if played now, so at
# 1 M€ production Host scored Moon Tether (6 space tags needed, it had 2) at 103 and Stratospheric
# Birds (12% Venus) at 83, against 26 for Acquired Company. dly values a locked card at the
# generations left once we can play it: tag requirements wait on our own tag rate, the rest at
# about one step a generation.
DLY = 1  # see POOR
# Draft: requirement-gap units closed per generation, how much a wait costs, option smoothing,
# share of a held card's value credited to a tag it needs, and how much denial counts
DRAFT = dict(req_per_gen=1.5, wait_decay=0.6, wait_cost=1.0, soft=2.5, need_share=0.3, need_cap=12.0, deny=0.8)

# "Pay trade fee" choices: Pay 9 M€ / Pay 3 energy / Pay 1 floater (use Titan Floating Launch-pad action)...
_FEE_RE = re.compile(r"^pay (\d+) (m€|megacredits|energy|titanium|floaters?|data|supply chain)(?: resources)?( \(use .*\))?$")


def _track_total(g, mx):
    """Steps from a fresh board to the end on every required track."""
    opts = g.get("gameOptions") or {}
    n = (mx["temperature"] + 30 + 1) // 2 + mx["oxygen"] + mx["oceans"]
    if opts.get("requiresVenusTrackCompletion"):
        n += (mx["venus"] + 1) // 2
    if opts.get("requiresMoonTrackCompletion"):
        n += 24
    return n


def _track_finish(n, own, pace, steps, rush=0.0):
    """Generations to finish a track with n steps left: it moves at its own pace while the rest of the
    board still has steps, then speeds up to `rush` steps per generation (tables do push the Moon once
    Mars is done, but only 2-6 steps a generation: Moon and Venus steps cost a standard project or a
    card each). rush=0 keeps the old assumption, the whole table's pace, which had the bots at 1.9
    generations left in gen 11 of 14 in saaef7b876e15 (the last 3 Moon steps took two generations)."""
    own = max(own, 0.1)
    others = max(0.0, steps - n)
    tO = others / max(1.0, pace - own)
    if n <= own * tO:
        return n / own
    fast = max(own, min(pace, rush)) if rush > 0 else max(pace, own)
    return tO + (n - own * tO) / fast


def _track_pace(hist, prior):
    """Steps per generation on one track: prior blended with observed history {gen: steps_left}."""
    if hist and len(hist) >= 2:
        gens = sorted(hist)
        span = gens[-1] - gens[0]
        if span > 0:
            obs = (hist[gens[0]] - hist[gens[-1]]) / span
            w = min(0.75, span / 4.0)  # keep some prior: tracks move in bursts
            return max(0.4, w * obs + (1 - w) * prior)
    return max(0.4, prior)


# Standard-project price of one step on each track (Moon: average of the three Moon projects)
_STEP_COST = {"temp": 14, "oxy": 23, "ocean": 18, "venus": 15, "moon": 21}
# Finish cost / table cash at or below this means the game ends this generation. Eric's 17 games:
# 11 of 12 last generations were at 0.3 or less; no generation with 3+ left was under 0.33.
LAST_FRAC = 0.3


def finish_cost_share(st):
    """M€ it takes to finish every required track by standard projects, after everyone's 8-heat and
    8-plant conversions, as a share of all the cash on the table."""
    try:
        ps = st.view.get("players") or []
        req_venus = bool((st.g.get("gameOptions") or {}).get("requiresVenusTrackCompletion"))
        temp = max(0, st.temp_left - sum((p.get("heat") or 0) // 8 for p in ps))
        oxy = max(0, st.oxy_left - sum((p.get("plants") or 0) // 8 for p in ps))
        cost = (temp * _STEP_COST["temp"] + oxy * _STEP_COST["oxy"] + st.ocean_left * _STEP_COST["ocean"]
                + (st.venus_left * _STEP_COST["venus"] if req_venus else 0)
                + (getattr(st, "moon_left", 0) or 0) * _STEP_COST["moon"])
        if cost <= 0:
            return 0.0
        cash = sum(p.get("megacredits") or 0 for p in ps)
        return cost / cash if cash > 0 else 99.0
    except Exception:
        return 99.0


class State(v1.State):
    """Live table read. Same fields as v1.State (so shared helpers still work) plus a pace model."""
    def __init__(self, view, pace_hist=None, track_hist=None, rush=None):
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
        # Whole-table steps per generation (Mars + Venus + Moon), fitted to Eric's games: 81 steps in
        # 13 gens (4p, twice) and 16 gens (3p), with solar phase. Flat for gens 1-3, then +8%/gen as
        # engines grow. (The old 2.2 + 1.6/player was ~50% fast; a slow Venus floor hid it.)
        wgt = 1 if g.get("gameOptions", {}).get("solarPhaseOption") else 0
        base = max(1.5, 1.2 * min(self.np, 5) - 1.1 + wgt)
        # Fitted on Amazonis games counted with standard maxima; scale to this board's track length
        base *= _track_total(g, self.max) / _track_total(g, v1.STANDARD_MAX)
        # Nov 13 (knob duo): 2p without the solar phase got the 1.5 floor, i.e. a ~28-gen Corporate
        # Era game. Four 1v1 games vs tfmbot ended in gens 10-13 (~4 steps/gen) while the bot still
        # thought 12-14 gens were left at gen 5, so it built engine and never greened.
        if self.np == 2 and knob("duo", DUO):
            base = max(base, float(knob("duo_base", 3.0)))
        grow = lambda gg: 1.0 + PACE["grow"] * max(0, gg - 3)
        prior = base * grow(gen)
        pace = prior
        if pace_hist and len(pace_hist) >= 2:
            gens = sorted(pace_hist)
            span = gens[-1] - gens[0]
            if span > 0:
                obs = (pace_hist[gens[0]] - pace_hist[gens[-1]]) / span
                # recent generations matter more when the table speeds up; one slow generation
                # doesn't mean it slowed down (sf9935008c881 gen 7: 1 step, and the estimate went
                # from 8 to 16 generations left)
                if len(gens) >= 3:
                    obs = max(obs, (1 - PACE["recent"]) * obs + PACE["recent"] * (pace_hist[gens[-2]] - pace_hist[gens[-1]]))
                obs *= 1.0 + 0.06 * max(0, gen - 6)
                w = min(1.0, span / PACE["wdiv"])
                pace = max(1.5, w * obs + (1 - w) * prior)
                # Tables open slowly (engines first, Reds, no heat yet) and then speed up a lot:
                # an early lull isn't the game's pace (Nov 1: 19 gens predicted at gen 5 of 12).
                # The floor fades out after floor_gen instead of switching off.
                fl = PACE["floor"] - PACE["taper"] * max(0, gen - PACE["floor_gen"])
                if fl > 0:
                    pace = max(pace, fl * prior)
        if "pace" in ABL:
            pace = prior
        self.pace = pace
        if self.np == 1:
            pass  # solo keeps the fixed-length game from v1
        else:
            # Walk forward: pace keeps growing, so steps/pace-now overstates the length
            left, n, gg = max(0.0, steps - imminent), 0.0, gen
            while left > 0 and n < 25:
                p = pace * grow(gg) / grow(gen)
                n += min(1.0, left / p)
                left -= p
                gg += 1
            self.gens_left = max(1.0, n + 0.5) if steps > 0 else 1.0
        # Moon / Venus completion (when required) each set a floor on the game's length. Pace =
        # player-count prior blended with what the table actually did. Eric's games: 24 Moon steps in
        # 16 gens (3p) and 13 gens (4p); Venus done by then too. The old fixed paces (1.1 Moon, 0.85
        # Venus steps/gen in 3p) had the bots believing 19+ gens were left at gen 7.
        # The floor uses catch-up speed, not the track's own mid-game pace: tables leave the Moon
        # alone mid-game and rush it once Mars is nearly done (Nov 1 4p game: Moon 0,0,1 steps in
        # gens 4-6, then 3,3,3,5 in gens 9-12). Extrapolating the lull had the bots at 20 gens left
        # in gen 6 of a 13-gen game, so they built colonies and never raised M€ production.
        th = track_hist or {}
        accel = 1.0 + 0.05 * max(0, gen - 4)
        npl = min(self.np, 5)
        def finish(n, own):
            alone = n / own
            r = PACE["rush"] if rush is None else rush
            return min(alone, _track_finish(n, own, pace, steps, r * npl)) if PACE["share"] else alone
        if getattr(self, "moon_left", 0) > 0:
            prior_m = (0.6 + 0.3 * npl) * accel
            mp = max(_track_pace(th.get("moon"), prior_m), 0.6 + 0.6 * npl)
            self.gens_left = max(self.gens_left, finish(self.moon_left, mp) + 0.5)
        if (self.g.get("gameOptions") or {}).get("requiresVenusTrackCompletion") and self.venus_left > 0:
            prior_v = (0.6 + 0.2 * npl) * accel
            vp_ = max(_track_pace(th.get("venus"), prior_v), 0.4 + 0.5 * npl)
            self.gens_left = max(self.gens_left, finish(self.venus_left, vp_) + 0.5)
        self.gens_left = min(self.gens_left, 20.0)
        # Final round: every required track is done, so this generation is the last one
        self.final_round = self.np > 1 and (bool(g.get("isTerraformed")) or steps <= 0)
        if self.final_round:
            self.gens_left = 1.0
        self.phase = "engine" if self.gens_left > 3 else "cashout"  # legacy field only (v1 helpers)
        self.u0 = vp_per_mc(self.gens_left)
        self.end_bias = 0.0
        self.rush = False
        self.players = players
        self.me_p = next((p for p in players if p["color"] == self.my_color), self.me)
        # The table can easily finish the remaining steps this generation, so it will be the last one
        self.likely_last = self.np > 1 and not self.final_round and finish_cost_share(self) <= LAST_FRAC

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
            return fin_rho(self) if _fin(self) else 0.05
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
        return self.mc(1.0) + self.mc(self.stream_vp(vp_per_mc)) - self.tr_tax + self.tr_race_value()

    def tr_race_value(self):
        """What one more TR adds toward TR-scored milestones and awards: Terraformer (35 TR, 26 with
        Turmoil; 5 VP for 8 M€) and Benefactor (highest TR; 5 VP / 2 VP). TR was priced as 1 VP plus
        income only, so cheap TR such as Bribed Committee (-2 VP, +2 TR) never looked better than fair."""
        cached = getattr(self, "_tr_race", None)
        if cached is not None:
            return cached
        v = 0.0
        g, me = self.g, self.me
        my_tr = me.get("terraformRating") or 20
        opp_tr = [o.get("terraformRating") or 20 for o in self.opps] or [my_tr]
        top_opp = max(opp_tr)
        if self.gens_left > 1.05:
            ms = g.get("milestones") or []
            claimed = sum(1 for m in ms if m.get("playerName") or m.get("color"))
            for m in ms:
                if m.get("name") != "Terraformer" or m.get("playerName") or m.get("color") or claimed >= 3:
                    continue
                thr = 26 if g.get("turmoil") else 35
                need = thr - my_tr
                if need > 0:
                    # each step is a share of the claim; worth less when an opponent is closer
                    race = 1.0 if my_tr >= top_opp else max(0.25, 1.0 - 0.25 * (top_opp - my_tr))
                    v += race * max(0.0, self.mc(5.0) - 8.0) / max(need, 1) * min(1.0, 4.0 / need)
        aw = g.get("awards") or []
        funded = sum(1 for a in aw if a.get("playerName") or a.get("color"))
        for a in aw:
            if a.get("name") != "Benefactor":
                continue
            is_funded = bool(a.get("playerName") or a.get("color"))
            if not is_funded and funded >= 3:
                continue
            gap = top_opp - my_tr  # >0: behind
            if gap >= 4 or gap <= -4:  # out of reach, or a lead that one step no longer changes
                continue
            p = 1.0 if is_funded else 0.4  # an open award may never be funded
            # a step closes the gap to first (5 VP) or widens our lead
            v += p * self.mc(5.0) * (0.35 if gap >= 0 else 0.2) / (1 + max(0, gap))
        self._tr_race = v
        return v

    def global_value(self, param):
        left = {"temperature": self.temp_left, "oxygen": self.oxy_left, "oceans": self.ocean_left,
                "venus": self.venus_left}.get(param, 1)
        if left <= 0:
            return 0.0
        # trx: bench knob that makes a seat push the global parameters harder (a faster table)
        v = self.tr_value() * knob("trx", 1.0) + self.end_bias
        if param == "venus":
            # the step reaching 8% draws a card, the one reaching 16% gives an extra TR
            nxt = int(self.g.get("venusScaleLevel") or 0) + 2
            if nxt == 8:
                v += card_draw_value(self)
            elif nxt == 16:
                v += self.tr_value()
        return v

    def heat_rate(self):
        """M€-production equivalent of one heat production."""
        if self.temp_left <= 0:
            return 0.15
        return (0.8 if self.temp_left >= 4 else 0.5) * float(knob("hrate", 1.0))

    def energy_demand(self):
        """Energy per generation we have real uses for: colony trades plus card actions that spend
        energy, plus cards in hand that need energy production to play."""
        me = self.me
        d = 0.0
        if (self.g.get("colonies") or []) and (self.g.get("gameOptions") or {}).get("expansions", {}).get("colonies", True):
            d += 3.0 * max(1, me.get("fleetSize") or 1)
        for c in me.get("tableau") or []:
            a = (acts.actions().get(c.get("name")) or {}).get("action") or {}
            sp = a.get("spend") or {}
            if isinstance(sp.get("energy"), (int, float)):
                d += sp["energy"]
        for c in self.view.get("cardsInHand") or []:
            prod = ((behaviors().get(c.get("name")) or {}).get("behavior") or {}).get("production") or {}
            e = prod.get("energy")
            if isinstance(e, (int, float)) and e < 0:
                d += 0.5 * -e
        return d

    def prod_value(self, kind, n):
        if n == 0:
            return 0.0
        if kind == "megacredits":
            vp = self.stream_vp(vp_per_mc)
        elif kind == "steel":
            vp = self.stream_vp(lambda k: 1.8 * vp_per_mc(k))
        elif kind == "titanium":
            vp = self.stream_vp(lambda k: float(knob("tiw", 2.6)) * vp_per_mc(k))
        elif kind == "plants":
            # 8 plants -> greenery: 1 VP + TR (if oxygen left) + city adjacency; or just M€-ish if late
            gvp = 1.0 + (1.0 if self.oxy_left > 0 else 0.0) + 0.3
            vp = self.stream_vp(lambda k: max(gvp / 8.0, 1.6 * vp_per_mc(k)) if k >= 0 else 0)
            vp *= 0.85  # last partial batch of plants is often wasted
            if self.np == 2:
                # Nov 13 (knob pmul): vs tfmbot the bots took 35 of ~165 plant-production offers and
                # played 11 such cards in 8 games to its 53; greeneries 0-6 vs 13-18 per game.
                vp *= float(knob("pmul", 1.0))
        elif kind == "heat":
            # Heat only matters while temperature can still rise (8 heat = 1 TR). It used to score
            # 2x a M€ production, which made heat/energy look like the best engine in the game.
            vp = self.stream_vp(lambda k: self.heat_rate() * vp_per_mc(k))
        elif kind == "energy":
            # Energy is worth a lot only up to what we can spend it on (trades, energy-eating
            # actions); the rest just turns into heat next generation. Schlit built 9 Power Plants.
            demand, have = self.energy_demand(), (self.me.get("energyProduction") or 0)
            if n > 0:
                useful = max(0, min(n, demand - have))
            else:
                useful = max(0, min(-n, demand - (have + n)))
            frac = useful / abs(n)
            # energy that completes a colony trade (3 energy ~ one 8-12 M€ trade) is worth ~2.5x
            # a M€-prod; energy beyond real demand just becomes heat
            per = frac * knob("etrade", 2.5) + (1 - frac) * self.heat_rate()
            step = float(knob("estep", 0.0))
            if step and demand >= 3:
                # A trade needs 3 energy at once: the unit that completes a set of 3 is what
                # switches a trade on. Template bench: bots at 0-2 energy traded 0.3-0.5 times
                # a generation, at 3+ 0.8-0.9, and a third were still under 3 in gens 4-6.
                fleets = max(1, int(self.me.get("fleetSize") or 1))
                sets = lambda e: min(fleets, max(0, e) // 3)
                per += step * abs(sets(have + n) - sets(have)) / abs(n)
            vp = self.stream_vp(lambda k: per * vp_per_mc(k))
        else:
            vp = self.stream_vp(vp_per_mc)
        # (an "early game" multiplier of up to +78% used to sit here; the calibrated GROWTH replaces it)
        if kind in ("megacredits", "steel", "titanium"):
            vp *= getattr(self, "lam", 1.0)  # money is scarce: income is worth its shadow price
        return self.mc(vp) * n


def _resolve(n, st, name):
    """A behavior amount: plain numbers as they are, countables counted from the table (knob cnt)."""
    if isinstance(n, (int, float)):
        return n
    if knob("cnt", CNT) and cnt.modelled(n):
        return cnt.count(n, st, name)
    return None


def behavior_value(b, st, know=1.0, name=None):
    """Rollout value (M€-now) of a behavior dict. `name`: the card being played (countables
    such as "per Earth tag" include its own tags)."""
    if not b:
        return 0.0
    if _fin(st):
        return fin_behavior_value(b, st, name) * know
    v = 0.0
    if isinstance(b.get("underworld"), dict):
        # corruption (-1 VP each at the end), excavations and identifications
        from . import underworld as uw
        v += uw.behavior_value(b["underworld"], st)
    tb = b.get("turmoil")
    if isinstance(tb, dict) and st.g.get("turmoil"):
        # "+1 influence" for the rest of the game, and delegates the card sends (High Circles)
        from . import globalevents
        if tb.get("influenceBonus"):
            v += float(tb["influenceBonus"]) * globalevents.permanent_influence_value(st)
        sd = tb.get("sendDelegates")
        if isinstance(sd, dict):
            # each delegate after the first lands where it matters less; capped like a lobby delegate
            d1 = min(10.0, max(0.0, _delegate_action_value(st, True)))
            c = sd.get("count") or 1
            if not isinstance(c, (int, float)):
                try:
                    c = _resolve(c, st, name) or 1  # countable count (e.g. per party leader)
                except Exception:
                    c = 1
            n_d = float(c) if isinstance(c, (int, float)) else 1.0
            v += d1 + 0.6 * d1 * max(0.0, n_d - 1)
    for k, n in (b.get("production") or {}).items():
        n = _resolve(n, st, name)
        if n:
            pv = st.prod_value(k, n) * knob("kp", KP)
            if k in ("megacredits", "steel", "titanium") and n > 0 and st.gens_left >= 6 \
                    and (st.g.get("generation", 1) or 1) <= float(knob("kpmg", KPMG)):
                pv *= float(knob("kpm", KPM))
            v += pv
    for k, n in (b.get("stock") or {}).items():
        n = _resolve(n, st, name)
        if n:
            if k == "plants":
                v += n * max(1.2, st.mc((2.0 if st.oxy_left else 1.0) / 8))
            elif k == "heat":
                v += n * (st.mc(1 / 8) if st.temp_left else 0.2)
            else:
                v += n * v1.STOCK_V.get(k, 1.0) * (getattr(st, "lam", 1.0) if k in ("megacredits", "steel", "titanium") else 1.0)
    for k, n in (b.get("global") or {}).items():
        if isinstance(n, (int, float)):
            v += n * st.global_value(k)
    if isinstance(b.get("tr"), (int, float)):
        v += b["tr"] * st.tr_value()
    if "ocean" in b:
        v += st.global_value("oceans") + 2
    if "greenery" in b:
        v += st.global_value("oxygen") + st.vp_value() + st.mc(0.3) + st.mc(greenery_city_vp(st))
    if "city" in b:
        # Cities score adjacent greenery. In 2–3p this is often the biggest endgame swing
        # (game 3: 0 cities vs 29 city VP). Value scales with player count and time left.
        base = 1.2 + min(3.0, 0.4 * st.gens_left)
        if st.np <= 2:
            base += 1.8  # must place cities in 2p
        elif st.np == 3:
            base += 0.8
        if knob("cityv", CITYV):
            base = city_vp(st)
        v += st.mc(base) + 2
    if "tile" in b:
        v += 3
    if isinstance(b.get("moon"), dict):
        v += moon_value(b["moon"], st)
    dc = b.get("drawCard")
    cnt = dc if isinstance(dc, (int, float)) else (dc.get("count", 1) if isinstance(dc, dict) and isinstance(dc.get("count", 1), (int, float)) else (1 if dc else 0))
    if cnt:
        v += cnt * card_draw_value(st)
    if "colonies" in b or "colony" in b:
        if col.active_models(st):
            if isinstance(b.get("colonies"), dict):
                v += col.colonies_behavior_value(b["colonies"], st)
            else:  # Build Colony standard project
                v += max(0.0, col.best_build(st)[0])
        else:
            v += 4 + st.mc(st.stream_vp(lambda k: 2.5 * vp_per_mc(k)))
    if "decreaseAnyProduction" in b or "removeAnyPlants" in b:
        if knob("tgt", TGT) and st.np > 1:
            v += attack_value(b, st)
        else:
            v += 1.5 if st.np > 1 else 0
    if b.get("addResources") or b.get("addResourcesToAnyCard"):
        v += 2
    if "titaniumValue" in b or "steelValue" in b:
        v += st.mc(st.stream_vp(lambda k: 1.2 * vp_per_mc(k)))
    if b.get("or"):
        opts = b["or"].get("behaviors") or []
        v += max([behavior_value(o, st, know, name) for o in opts] or [0])
    return v * know


CITY_TILES = (2, 3, 20, 37, 43)  # city, Capital, ocean city, Red City, New Holland (server TileType)


def city_vp(st):
    """VP one more city of ours is worth: the greeneries that will end up next to it (knob cityv).

    A city scores only through adjacent greeneries, and most of those are our own. The flat value
    (up to 6 VP in 2p) had the bots buy 32 City standard projects in 12 games vs tfmbot for 0.9 VP
    a city: they made 2.5 greeneries a game. tfmbot: 3.6 cities, 14.8 greeneries, 3.7 VP a city.
    Live 3-4p archives: bots 2.2 VP a city with 1.5 own greeneries per city.
    """
    try:
        me = st.me
        own_g = ((me.get("plants") or 0) + (me.get("plantProduction") or 0) * st.gens_left) / 8.0
        cities = sum(1 for s in st.spaces.values() if s.get("tileType") in CITY_TILES and s.get("color") == st.my_color)
        mine = min(3.0, own_g / (cities + 1))
    except Exception:
        mine = 1.0
    others = 0.4 if st.np <= 2 else 0.9  # greeneries opponents put next to it
    return others + 0.85 * mine


def _fin(st):
    """Last generation with knob fin: score everything by the points it still makes."""
    k = knob("fin", FIN)
    if not k or getattr(st, "np", 1) <= 1 or getattr(st, "gens_left", 9) > 1.05:
        return False
    # fin=2: only once the end is sure (tracks done) or the table can easily finish this generation.
    # gens_left reads 1.0 a generation early in 2-player games, and dropping production then costs.
    return k < 2 or bool(getattr(st, "final_round", False) or getattr(st, "likely_last", False))


def fin_city_vp(st):
    """VP of one more city placed now: the greeneries already next to its best legal space.

    Nov 13: the flat city value was 3.4 VP in a 2-player last generation (41 M EUR) against 1.3
    for a greenery, so the bots ended every game vs tfmbot on City standard projects worth 0.9 VP.
    """
    cached = getattr(st, "_fin_city", None)
    if cached is not None:
        return cached
    best = 0.0
    try:
        adj, sp = st.adjacency(), st.spaces
        for sid, s in sp.items():
            if s.get("tileType") is not None or s.get("spaceType") != "land":
                continue
            near = [sp.get(n) or {} for n in adj.get(sid, [])]
            if any(x.get("tileType") in CITY_TILES for x in near):
                continue
            best = max(best, float(sum(1 for x in near if x.get("tileType") == 0)))
    except Exception:
        best = 0.5
    st._fin_city = best
    return best


def fin_greenery_vp(st):
    return 1.0 + (1.0 if st.oxy_left else 0.0) + max(0.0, greenery_city_vp(st))


def fin_behavior_vp(b, st, name=None):
    """(VP, M EUR) a behavior still makes in the last generation. Production makes nothing."""
    if not b:
        return 0.0, 0.0
    vp = cash = 0.0
    me = st.me
    left = {"temperature": st.temp_left, "oxygen": st.oxy_left, "oceans": st.ocean_left,
            "venus": getattr(st, "venus_left", 0)}
    for k, n in (b.get("global") or {}).items():
        if isinstance(n, (int, float)):
            vp += max(0, min(n, left.get(k, 0) or 0))
    if isinstance(b.get("tr"), (int, float)):
        vp += b["tr"]
    if "ocean" in b and st.ocean_left:
        vp += 1.0
        cash += 2.0
    if "greenery" in b:
        vp += fin_greenery_vp(st)
    if "city" in b:
        vp += fin_city_vp(st)
    for k, n in (b.get("stock") or {}).items():
        n = _resolve(n, st, name)
        if not n:
            continue
        if k == "megacredits":
            cash += n
        elif k == "titanium":
            cash += 1.0 * n
        elif k == "steel":
            cash += 0.5 * n
        elif k == "plants" and n > 0:
            have = me.get("plants") or 0
            vp += ((have + n) // 8 - have // 8) * fin_greenery_vp(st)
        elif k == "heat" and n > 0 and st.temp_left:
            have = me.get("heat") or 0
            vp += min(st.temp_left, (have + n) // 8 - have // 8)
    if "removeAnyPlants" in b and st.np == 2:
        vp += 0.3
    if b.get("addResources") or b.get("addResourcesToAnyCard"):
        vp += 0.2
    if b.get("or"):
        opts = [fin_behavior_vp(o, st, name) for o in (b["or"].get("behaviors") or [])]
        if opts:
            bv, bc = max(opts, key=lambda x: x[0] * 11.5 + x[1])
            vp, cash = vp + bv, cash + bc
    return vp, cash


def fin_behavior_value(b, st, name=None):
    vp, cash = fin_behavior_vp(b, st, name)
    v = st.mc(vp) + cash * 0.5
    if b and isinstance(b.get("moon"), dict):
        v += moon_value(b["moon"], st)
    return v


def fin_card_value(name, st, know=1.0):
    """A project card played in the last generation: its points, and what its effect scores now."""
    c, bd = all_cards().get(name, {}), behaviors().get(name, {})
    vp = bd.get("vp", c.get("victoryPoints"))
    pts = 0.0
    if isinstance(vp, (int, float)):
        pts += vp
    elif isinstance(vp, dict):
        if cnt.modelled(vp):
            pts += cnt.count(vp, st, name, at_end=True)
        elif "resourcesHere" in vp and c.get("hasAction") and "each" not in vp:
            pts += 0.8 / (vp.get("per", 1) or 1)  # one use of its action this generation
    v = st.mc(pts) + fin_behavior_value(bd.get("behavior"), st, name)
    try:
        v += cnt.scaler_bonus(name, st)  # a Jovian tag next to "1 VP per Jovian tag"
    except Exception:
        pass
    return v * know


def fin_rho(st):
    """What a M EUR is worth in the last generation: the best standard project it could still go
    into (points per M EUR). Paying 23 M EUR for a 2 VP card is a loss when the same money buys a
    greenery worth 3."""
    cached = getattr(st, "_fin_rho", None)
    if cached is not None:
        return cached
    cash = st.me.get("megacredits", 0) or 0
    sinks = [(23, fin_greenery_vp(st)), (25, fin_city_vp(st))]
    if st.temp_left:
        sinks.append((14, 1.0))
    if st.ocean_left:
        sinks.append((18, 1.15))
    if (st.g.get("gameOptions") or {}).get("venusNextExtension") and getattr(st, "venus_left", 0):
        sinks.append((15, 1.0))
    best = max([vp / cost for cost, vp in sinks if cost <= cash] or [0.0])
    st._fin_rho = max(0.05, 0.9 * st.mc(best))
    return st._fin_rho


_REMOVE_RE = re.compile(r"^remove (\d+) plants? from (\w+)")
_STEAL_RE = re.compile(r"^steal (\d+) (\w+?)s? from (\w+)")


def projected_score(p, st):
    """Rough final score of a player: points now plus what their engine still adds.

    Opponents' VP are hidden at Eric's table (victoryPointsBreakdown.total is 0), where the old
    "leader" was simply the highest TR. The player who wins there is the one with the income and
    the cards on the table."""
    tab = len(p.get("tableau") or [])
    now = (p.get("victoryPointsBreakdown") or {}).get("total") or 0
    if not now:
        now = (p.get("terraformRating") or 20) + 0.45 * tab + 2.0 * (p.get("citiesCount") or 0)
    rate = 1.2 + engine_income(p) * 0.09 + 0.15 * tab
    return now + rate * max(0.0, st.gens_left - 1.0)


def opp_weight(st, color):
    """What 1 VP taken from this opponent is worth to us in VP (knob tgt).

    2 players: all of it. More players: most of it when it hits the player we have to beat, a
    small share otherwise, because the rest of the table gains as much as we do."""
    if color == st.my_color:
        return -1.0
    opps = [p for p in st.players if p.get("color") != st.my_color]
    if not opps:
        return 0.0
    if len(opps) == 1:
        return 1.0
    scores = {p["color"]: projected_score(p, st) for p in opps}
    lead = max(scores, key=scores.get)
    mine = projected_score(st.me_p, st)
    if color == lead:
        # no fight to pick when we are clearly in front of everyone
        return 0.75 if scores[lead] >= mine - 10 else 0.5
    return 0.75 / len(opps)


def _protected(p, key, kind):
    return str((p.get(key) or {}).get(kind) or "off").lower() == "on"


def plant_removal_value(st, color, n):
    """M EUR-now value of removing n plants from `color`: the greenery they come short of."""
    p = next((x for x in st.players if x.get("color") == color), None)
    if p is None:
        return 0.0
    if color == st.my_color:
        return -n * st.mc((2.0 if st.oxy_left else 1.0) / 8)
    if _protected(p, "protectedResources", "plants"):
        return 0.0
    have = p.get("plants") or 0
    n = min(n, have)
    per_green = 2.0 if st.oxy_left else 1.0
    if st.gens_left <= 1.05:
        lost = (have // 8 - (have - n) // 8) * per_green   # only whole greeneries count now
    else:
        lost = n * per_green / 8
    return st.mc(lost) * opp_weight(st, color)


def attack_value(b, st):
    """Value of the attack part of a behavior (knob tgt): the damage that lands on the best target.
    Was a flat 1.5 whoever it hit, even with nobody to hit."""
    v = 0.0
    opps = [p for p in st.players if p.get("color") != st.my_color]
    n = b.get("removeAnyPlants")
    if isinstance(n, (int, float)) and n > 0:
        v += max([plant_removal_value(st, p["color"], n) for p in opps] or [0.0])
    d = b.get("decreaseAnyProduction")
    if isinstance(d, dict) and isinstance(d.get("count"), (int, float)):
        kind, cnt_ = d.get("type"), d["count"]
        key = {"megacredits": "megacreditProduction", "plants": "plantProduction"}.get(kind, "%sProduction" % kind)
        floor = -5 if kind == "megacredits" else 0
        ok = [p for p in opps if (p.get(key) or 0) - cnt_ >= floor and not _protected(p, "protectedProduction", kind)]
        unit = st.prod_value(kind, cnt_) if st.gens_left > 1.05 else 0.0
        if ok:
            v += 0.7 * unit * max(opp_weight(st, p["color"]) for p in ok)
        elif (st.me.get(key) or 0) - cnt_ >= floor:
            v -= unit   # nobody else has it: the cut lands on us
    return v


def _gift_w(st, color, flat):
    """Share of a VP gifted to `color`'s city that counts against us. Knob gfl: at least what a
    point to that player is worth (opp_weight), so feeding the leader's city costs ~0.75, not 0.3.
    Dec 5, 5 archived 4p games: bot greeneries put 83 VP next to Eric's cities (6-43 a game)."""
    if knob("gfl", GFL):
        try:
            return max(flat, opp_weight(st, color))
        except Exception:
            return flat
    return flat


def greenery_city_vp(st):
    """VP a greenery adds through city adjacency at its best open spot: +1 per own city next to it,
    minus VP gifted to opponents' cities. Eric scores cities by ringing them with greeneries (37 city
    VP in sf9935008c881, 18 greenery standard projects in late games); the bots valued every greenery
    at 1 VP + oxygen and stopped buying them once oxygen was maxed."""
    cached = getattr(st, "_green_adj", None)
    if cached is not None:
        return cached
    gift = 1.0 if st.np <= 2 else (0.5 if st.np == 3 else 0.35)
    best = 0.0
    try:
        adj, sp = st.adjacency(), st.spaces
        for sid, s in sp.items():
            if s.get("tileType") is not None or s.get("spaceType") != "land":
                continue
            own = opp = 0
            for n in adj.get(sid, []):
                ns = sp.get(n) or {}
                if ns.get("tileType") in CITY_TILES:
                    if ns.get("color") == st.my_color:
                        own += 1
                    elif ns.get("color"):
                        opp += _gift_w(st, ns.get("color"), gift)
            best = max(best, own - opp)
    except Exception:
        best = 0.0
    st._green_adj = best
    return best


_MOON_TILE_RATE = {"habitatTile": "habitatRate", "mineTile": "miningRate", "roadTile": "logisticRate"}


def moon_rate_left(st, key):
    mo = st.g.get("moon") or {}
    alt = {"logisticRate": "logisticsRate"}.get(key, key)
    if not mo:
        return 0
    return max(0, 8 - int(mo.get(key) or mo.get(alt) or 0))


def moon_value(mo, st):
    """The Moon: each rate step is +1 TR (and moves the end when the Moon must be completed);
    roads score 1 VP, mines/habitats 1 VP per adjacent road. This used to be ignored entirely,
    so the bots placed zero Moon tiles in two straight games while Eric took ~13 TR from it."""
    v = 0.0
    step = st.tr_value() * knob("trx", 1.0) + st.end_bias
    for k, n in mo.items():
        if k in _MOON_TILE_RATE:
            if moon_rate_left(st, _MOON_TILE_RATE[k]) > 0:
                v += step
            from . import moon as moon_mod
            spot = moon_mod.best_spot(st, {"roadTile": "road", "mineTile": "mine", "habitatTile": "habitat"}[k])
            if spot is None:
                v += st.mc(1.0 if k == "roadTile" else 0.8) + 1.5  # tile VP + placement bonus (no board seen)
            else:
                v += (st.mc(1.0) if k == "roadTile" else 0.0) + max(0.0, spot)  # road VP + best open spot
        elif k in ("habitatRate", "miningRate", "logisticRate") and isinstance(n, (int, float)):
            v += min(n, moon_rate_left(st, k)) * step
        elif k == "tile":
            v += 2.0
    return v


# Moon standard projects (cost, alloy needed up front) -- missing from v1's SP_TABLE
MOON_SP = [
    ("Lunar Habitat", {"moon": {"habitatTile": {}}, "production": {"megacredits": 1}}, 22, "titanium"),
    ("Lunar Mine", {"moon": {"mineTile": {}}, "production": {"steel": 1}}, 20, "titanium"),
    ("Road Infrastructure", {"moon": {"roadTile": {}}}, 18, "steel"),
]
SP_ALL = list(SP_TABLE) + [(k, e) for k, e, _, _ in MOON_SP]


def sp_early_adjust(key, st):
    """Early long game: Build Colony / City are economy, TR standard projects can wait.
    Used for both the standard-projects menu and the pick inside it, so they agree."""
    gen = st.g.get("generation", 1)
    if gen > 5 or st.gens_left < 6:
        return 0.0
    v = 0.0
    if "Build Colony" in key or "City" in key:
        v += 3.0  # Power Plant's worth now comes from energy demand in prod_value
    if "Build Colony" in key and st.gens_left >= 8:
        # gee17645ef792: baiz.org's AI rated Build Colony its best gen-1 move; we built 1 colony to their 3-5
        v += float(knob("colsp", COLSP))
    elif "Asteroid" in key or "Aquifer" in key or "Air Scrapping" in key:
        v -= 1.5  # TR can wait while engine is thin
    return v


def hand_backlog(st):
    """Cards already coming to us (hand + ~1.5 draft buys a generation) over the cards the rest of
    our income can pay for (~16 M€ each, buy included). Above 1 the extra cards end up sold."""
    me = st.me
    hand = len((getattr(st, "view", None) or {}).get("cardsInHand") or []) or (me.get("cardsInHandNbr") or 0)
    G = max(0.5, st.gens_left)
    cash = me.get("megacredits") or 0
    capacity = (cash + engine_income(me) * G) / 16.0
    return (hand + 1.5 * G) / max(1.0, capacity)



ATTACK_BLOCKED = 3.0  # typical steal/remove an attack would have cost us (M EUR)
_PAY_RE = re.compile(r"^(?:pay|spend) (\d+) (m€|mc|megacredits?|corruption|steel|titanium|energy|plants?|heat) to (.+)$")
_UNIT_COST = {"steel": 2.0, "titanium": 3.0, "energy": 1.0, "plant": 1.6, "plants": 1.6, "heat": 0.8}


def response_value(t, st):
    """Yes/no prompts other players' moves put to us. The generic text scorer negated the whole
    option whenever it said "pay" or "spend", so 'Pay 2 M€ to draw a card' (-3.5) always lost to
    'Do not buy a card' (+3.5), and 'Block with corruption' tied 'Do not block' (Dec 9). Declining
    scores 0; saying yes scores what it gains minus what it costs."""
    t = t.strip().rstrip(".")
    if t.startswith("do not "):
        return 0.0  # scored +3.5 by the text scorer when it named a card ("do not buy a card")
    from . import underworld as uw
    if t == "block with corruption":
        return ATTACK_BLOCKED + uw.corruption_cost(st)  # stops the attack and drops 1 corruption (+1 VP)
    if t.startswith("block with"):
        return ATTACK_BLOCKED - 1.0  # a fighter on Private Military Contractor
    if t.startswith("spend") and "energy production and hydroelectric" in t:
        # Neptunian Power Consultants, on any ocean: 5 M€ (steel can pay) for +1 energy prod and 1 VP.
        # Declined 61 of 61 times before Dec 9.
        n = int((re.findall(r"\d+", t) or ["5"])[0])
        steel = min(st.me.get("steel") or 0, n // max(1, int(st.me.get("steelValue") or 2)))
        pay = n - steel * (st.me.get("steelValue") or 2)
        return st.mc(1.0) + st.prod_value("energy", 1) - pay * st.money_weight() - steel * 2.0
    if t.startswith("select player to remove up to") and "m€" in t:
        return 1.0  # Comet for Venus: free M€ taken from an opponent (declined 4 of 4 before Dec 9)
    m = _PAY_RE.match(t)
    if not m:
        return None
    n, unit, rest = int(m.group(1)), m.group(2), m.group(3)
    if unit == "corruption":
        cost = -n * uw.corruption_cost(st)  # spending corruption is a gain
    elif unit in ("m€", "mc") or unit.startswith("megacredit"):
        cost = n * st.money_weight()
    else:
        cost = n * _UNIT_COST.get(unit, 1.0)
    dm = re.match(r"draw (a|\d+) cards?", rest)
    if dm:
        k = 1 if dm.group(1) == "a" else int(dm.group(1))
        return k * card_draw_value(st) - cost
    gm = re.match(r"gain (\d+) (?:of the same )?standard resources?", rest)
    if gm:
        return int(gm.group(1)) * 2.0 - cost  # we pick the resource: about steel's worth each
    return None

def card_draw_value(st):
    """A drawn card is an option: worth more with time to play it (Eric's 'hold cards' style)."""
    # Meta: card draw is the #1 engine pillar; worth more in long/2p games.
    # Community value: a card ~3.5 M€ while there's time to play it, ~2 M€ in the last generation.
    p2 = 0.5 if st.np <= 2 else 0.0
    v = 2.0 + KD + 1.5 * min(1.0, max(0.0, (st.gens_left - 0.5) / 3)) + p2
    if getattr(st, "nov3_draw", False):
        # ...but only while we can afford to play it. Guy (s6e6f70dc063a, 3 M€ production) paid
        # 2 M€ a card on Restricted Area 13 times with 8-15 cards in hand, then sold 16 for 1 M€.
        f = min(1.0, max(0.0, (1.5 - hand_backlog(st)) / 0.5))
        v = 1.0 + f * (v - 1.0)
    return v


def cards_per_gen(st):
    me = st.me_p
    return 2.5 + min(4.0, engine_income(me) / 12.0)


def card_value(name, st, know=1.0, played=False):
    c, bd = all_cards().get(name, {}), behaviors().get(name, {})
    G = st.gens_left
    if _fin(st) and c.get("type") != "corporation":
        return fin_card_value(name, st, know)
    v = behavior_value(bd.get("behavior"), st, know, name)
    vp = bd.get("vp", c.get("victoryPoints"))
    use_cnt = knob("cnt", CNT)
    use_cust = knob("cust", CUST)
    if isinstance(vp, (int, float)):
        v += st.mc(vp)
    elif isinstance(vp, dict):
        if use_cnt and cnt.modelled(vp):
            # "1 VP per Jovian tag": the tags we have, this card's, and the ones still coming
            v += st.mc(cnt.count(vp, st, name, at_end=True))
        elif "resourcesHere" in vp:
            per = vp.get("per", 1) or 1
            gens_of_actions = max(0.0, G - 0.5)
            # Game 5: Katya's Pride of Earth / Luna Senate / Copernicus Tower — resource VP
            # compounds hard in long Moon games. Value the action loop more aggressively.
            rate = 1.35 if c.get("hasAction") else 0.65
            # Longer games (Moon/Venus floors) make these the main scoring path in 5p too
            long_mult = 1.0 + 0.08 * max(0.0, G - 4)
            v += st.mc(gens_of_actions * rate / per * long_mult)
        elif "tag" in vp:
            # Tag multipliers (Luna Senate, Off-World City Living): scale with expected tags
            v += st.mc(2.0 + 0.45 * G)
        else:
            v += st.mc(1.5)
    if c.get("hasAction"):
        # Resource-VP cards already count the add-resource action loop above; don't double-count
        # (regression: Penguins etc. scored ~300 M€ and broke sell-patents "dead card" detection).
        if isinstance(vp, dict) and "resourcesHere" in vp:
            av = behavior_value(bd.get("action"), st, know) if bd.get("action") else 0.0
            # only count non-resource side effects of the action (draw, production, etc.)
            if av > 3.5:
                v += (av - 3.0) * 0.5 * max(0.0, G - 0.5)
        else:
            av = behavior_value(bd.get("action"), st, know) if bd.get("action") else 3.0
            actv = float(knob("actv", ACTV))
            if actv:
                # bd never has an "action" (0 of 201 action cards): the actions live in
                # actions.json, so every action card was priced at the flat 3.0 - AI Central's
                # two cards a generation the same as Restricted Area's one for 2 M€.
                pv = acts.prospect_value(name, st)
                if pv is not None:
                    av = max(av, 3.0 + actv * (pv - 3.0))
            floor = 1.0
            if knob("actdn", ACTDN) and not bd.get("action"):
                # s2ade4eb8c2d5: from gen 7 Host bought Dirigibles, Vermin, Search For Life and
                # friends at the flat 3 M EUR a use (~22 M EUR at gen 9, more than Acquired Company)
                # while its income stalled at 18-24. Price weak actions by what they do, down too.
                pv = acts.prospect_value(name, st)
                if pv is not None and pv < av:
                    av, floor = max(0.0, pv), 0.0
            # used once per generation for the rest of the game
            per_use = max(floor, av) * 0.8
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
    is_corp = c.get("type") == "corporation"
    if not is_corp and trg.triggers(name) and not (isinstance(vp, dict) and "resourcesHere" in vp):
        # "When you play a space event, gain 3 M€ and 3 heat": priced from how often we play the tag
        v += trg.own_trigger_value(name, st)
    elif c.get("type") == "active" and not c.get("hasAction") and not bd.get("behavior") and not vp             and not (use_cust and name in custom.TABLE):
        v += 2.0 * max(0.0, G - 0.5)  # ongoing effect we do not model precisely
    if use_cust and not is_corp:
        v += custom.extra(name, st)
    if not is_corp and knob("msp", MSP):
        try:
            from . import milestones
            v += float(knob("msp", MSP)) * milestones.progress_value(st, name)
        except Exception:
            pass
    if not is_corp:
        # what this card's tags earn from triggers we already own (Saturn Systems + a Jovian tag)
        v += trg.tableau_bonus(name, st)
        if use_cnt:
            # ...and from "VP per tag" cards we own (a Jovian tag next to Io Mining Industries)
            v += cnt.scaler_bonus(name, st)
        if knob("hsyn", HSYN) and getattr(st, "view", None):
            # ...and from cards in hand that will count it when played (a space tag before Satellites)
            v += cnt.hand_synergy(name, st, st.prod_value)
        v += cnt.wild_flex(name, st)
    sm = bd.get("startingMegaCredits") or c.get("startingMegaCredits")
    if sm:
        v += sm
    # Soft meta priors: cornerstone engine/VP cards and income fixers
    ctype = c.get("type") or bd.get("type") or ""
    if ctype == "prelude" or c.get("cardType") == "prelude":
        v += meta.prelude_bias(name)
    hw = meta.hate_weight(name, st.np)
    if hw:
        # keep priority (half of hate weight) even when we own the plan
        v += 0.35 * hw
    # Negative MC production after gen 3: income cards jump the queue (game 2 lesson)
    gen = st.g.get("generation", 1)
    mcprod = st.me.get("megaCreditProduction") or st.me.get("megacreditProduction") or 0
    if gen >= 3 and mcprod < 0 and meta.is_income_fix(name):
        v += 8.0 + 2.0 * abs(min(0, mcprod))
    # Global discounts are engine holy trinity — boost beyond behavior stream
    if c.get("cardDiscount") and st.gens_left > 2.5:
        v += 2.0 + 0.8 * min(4.0, st.gens_left)
    # Moon cards when track completion is required (FAN_STRATEGY + game 5)
    # (A flat "Moon card bias" used to stand in here for the missing Moon model; see moon_value.)
    # Flat card VP that is already on the card (not resource-scaled) got underweighted vs TR in 5p
    if isinstance(vp, (int, float)) and vp >= 2 and G >= 4:
        v += st.mc(0.35 * min(4.0, G - 3))
    return v


PARTIES = ("Mars First", "Scientists", "Unity", "Greens", "Reds", "Kelvinists")

# Typical standard-project costs (server may discount; used when the menu option has no card list)
_SP_COSTS = {
    "Power Plant": 11, "Asteroid": 14, "Aquifer": 18, "Greenery": 23, "City": 25,
    "Air Scrapping": 15, "Build Colony": 17, "Buffer Gas": 16,
    "Lunar Habitat": 22, "Lunar Mine": 20, "Road Infrastructure": 18,
    "Excavate": 7,  # Underworld SP (steel can pay)
}


def _party_counts(party, color):
    """Return (our_delegates, leader_color, leader_count, total) for a turmoil party dict."""
    dels = party.get("delegates") or []
    counts = {}
    if isinstance(dels, dict):
        counts = {str(k).lower(): int(v or 0) for k, v in dels.items()}
    else:
        for d in dels:
            if isinstance(d, dict):
                counts[str(d.get("color", "")).lower()] = int(d.get("number") or d.get("count") or 1)
            elif isinstance(d, str):
                counts[d.lower()] = counts.get(d.lower(), 0) + 1
    ours = counts.get(str(color).lower(), 0)
    leader = party.get("partyLeader")
    if leader is not None and not isinstance(leader, str):
        leader = getattr(leader, "color", None) or str(leader)
    leader_s = str(leader).lower() if leader else None
    lead_n = counts.get(leader_s, 0) if leader_s else (max(counts.values()) if counts else 0)
    return ours, leader_s, lead_n, sum(counts.values())


_RESERVE = None


def reserve_units(name):
    """Resources a card makes you spend on top of its price, e.g. Ancient Shipyards {'titanium': 3}
    (data/reserve_units.json, exported from the server by tools/export_reserve_units.py)."""
    global _RESERVE
    if _RESERVE is None:
        try:
            path = _os.path.join(_os.path.dirname(__file__), "..", "data", "reserve_units.json")
            with open(path, encoding="utf-8") as fh:
                _RESERVE = json.load(fh)
        except (OSError, ValueError):
            _RESERVE = {}
    return _RESERVE.get(name) or {}


def _req_gap(name, st):
    """Rough 'how far' from meeting requirements (0 = met / none). Higher => hold or sell."""
    meta_c = all_cards().get(name) or {}
    reqs = meta_c.get("requirements") or []
    if not reqs:
        return 0.0
    g = st.g
    tags = (st.me_p.get("tags") if getattr(st, "me_p", None) else None) or (st.me.get("tags") or {})
    gap = 0.0
    for r in reqs:
        if not isinstance(r, dict):
            continue
        if "oceans" in r:
            need, have = int(r.get("count") or r["oceans"]), int(g.get("oceans") or 0)
            if r.get("max"):
                gap = max(gap, 0.0 if have <= need else 99)
            else:
                gap = max(gap, max(0, need - have) * 1.2)
        elif "oxygen" in r:
            need, have = int(r.get("count") or r["oxygen"]), int(g.get("oxygenLevel") or 0)
            if r.get("max"):
                gap = max(gap, 0.0 if have <= need else 99)
            else:
                gap = max(gap, max(0, need - have) * 1.0)
        elif "temperature" in r or "temp" in r:
            need = int(r.get("count") or r.get("temperature") or 0)
            have = int(g.get("temperature") or -30)
            if r.get("max"):
                gap = max(gap, 0.0 if have <= need else 99)
            else:
                gap = max(gap, max(0, (need - have) // 2))
        elif "venus" in r:
            need, have = int(r.get("count") or r["venus"]), int(g.get("venusScaleLevel") or 0)
            if r.get("max"):
                gap = max(gap, 0.0 if have <= need else 99)
            else:
                gap = max(gap, max(0, need - have) / 2.0)
        elif "tag" in r:
            tag = str(r["tag"]).lower()
            need = int(r.get("count") or 1)
            have = int(tags.get(tag) or 0)
            gap = max(gap, max(0, need - have) * 1.5)
        elif "party" in r:
            # "Requires that X is ruling or that you have 2 delegates there"
            if not _party_req_met(st, r.get("party")):
                gap = max(gap, 2.5)
        else:
            gap = max(gap, _other_req_gap(r, st))
    return gap


def _wait_gens(name, st):
    """Generations until we can play `name`: 0 = now, None = never (a max requirement passed)."""
    gap = _req_gap(name, st)
    if gap <= 0.05:
        return 0.0
    if gap >= 99:
        return None
    tags = (st.me_p.get("tags") if getattr(st, "me_p", None) else None) or (st.me.get("tags") or {})
    w, tag_units = 0.0, 0.0
    for r in (all_cards().get(name) or {}).get("requirements") or []:
        if not isinstance(r, dict) or "tag" not in r or r.get("max"):
            continue
        tag = str(r["tag"]).lower()
        missing = int(r.get("count") or 1) - int(tags.get(tag) or 0)
        if missing > 0:
            tag_units = max(tag_units, missing * 1.5)
            w = max(w, missing / max(0.3, trg.tag_rate(st, tag, st.me)))
    if gap > tag_units + 0.05:
        w = max(w, gap)  # tracks, tiles, parties: about one step a generation at a 3-4 player table
    return w


# Moon/Mars tile codes (common/TileType.ts): greenery 0, city 2, capital 3, moon mine/habitat/road 29/30/31
_REQ_TILES = {"greeneries": ((0,), False), "cities": ((2, 3), False), "miningTiles": ((29,), True),
              "habitatTiles": ((30,), True), "roadTiles": ((31,), True)}


def _other_req_gap(r, st):
    """Requirements beyond the Mars/Venus tracks and tags (Harvest's 3 greeneries, Lunar Trade
    Fleet's 2 titanium production, Moon rates/tiles, colonies, chairman...). They used to count as
    met, so the bot planned around cards it couldn't play."""
    g, me, color = st.g, st.me, st.my_color
    need = int(r.get("count") or 1)
    is_max = bool(r.get("max"))

    def ineq(have, per_step):
        if is_max:
            return 0.0 if have <= need else 99.0
        return max(0, need - have) * per_step

    try:
        for key, (codes, moon) in _REQ_TILES.items():
            if key in r:
                spaces = ((g.get("moon") or {}).get("spaces") if moon else g.get("spaces")) or []
                have = sum(1 for s in spaces if s.get("tileType") in codes
                           and (r.get("all") or s.get("color") == color))
                return ineq(have, 1.0)
        for key in ("habitatRate", "miningRate", "logisticRate"):
            if key in r:
                mo = g.get("moon") or {}
                have = int(mo.get(key) or mo.get("logisticsRate" if key == "logisticRate" else key) or 0)
                return ineq(have, 1.0)
        if "colonies" in r:
            have = sum(sum(1 for c in (col.get("colonies") or []) if r.get("all") or c == color)
                       for col in g.get("colonies") or [])
            return ineq(have, 1.5)
        if "production" in r:
            res = str(r["production"])
            have = int(me.get(res + "Production") or (me.get("megaCreditProduction") if res == "megacredits" else 0) or 0)
            return ineq(have, 1.5)
        if "tr" in r:
            return ineq(int(me.get("terraformRating") or 20), 0.5)
        if "chairman" in r:
            return 0.0 if (g.get("turmoil") or {}).get("chairman") == color else 2.5
        if "partyLeader" in r:
            have = sum(1 for p in (g.get("turmoil") or {}).get("parties") or [] if p.get("partyLeader") == color)
            return ineq(have, 2.5)
        if "floaters" in r:
            have = sum(int(c.get("resources") or 0) for c in me.get("tableau") or []
                       if str((all_cards().get(c.get("name")) or {}).get("resourceType") or "").lower() == "floater")
            return ineq(have, 1.5)
    except Exception:
        return 0.0
    return 0.0


def _near_term_play_budget(st, gens=3.0):
    """MC we can realistically spend on *playing* cards in the next few gens.
    Do not treat full TR×gens_left as a license to buy a warehouse of unaffordable cards
    (live bug: botGrok MCp=0 bought 3–4/gen then sat on 10 unplayable cards)."""
    me = st.me
    cash = me.get("megacredits", 0) or 0
    steel = (me.get("steel") or 0) * (me.get("steelValue") or 2)
    ti = (me.get("titanium") or 0) * (me.get("titaniumValue") or 3)
    # TR income is real but must also fund research (3 M€/card); count half of TR as play fuel
    per_gen = _mcprod(me) + 0.45 * (me.get("terraformRating") or 20)
    return cash + 0.5 * (steel + ti) + per_gen * min(float(gens), max(1.0, st.gens_left))


# Share of a card's price that steel/titanium on hand can cover and that we count as not costing
# money. Stockpiled steel buys nothing but building cards: Hoebag finished saaef7b876e15 with 33
# unspent steel (5 steel production, an empty hand) after passing on building cards priced in M€.
ALLOY_W = 0.7


def _alloy_cover(name, cost, stock):
    """M€ of `cost` that the steel/titanium in `stock` ({"steel": n, "titanium": n, "steelValue",
    "titaniumValue"}) can pay for this card. Uses up the stock it covers, so several cards bought
    together don't all count the same pile."""
    tags = (all_cards().get(name) or {}).get("tags") or []
    cover = 0.0
    for tag, res, val in (("building", "steel", "steelValue"), ("space", "titanium", "titaniumValue")):
        if tag not in tags or cost - cover <= 0:
            continue
        v = stock.get(val) or (2 if res == "steel" else 3)
        units = min(stock.get(res) or 0, int((cost - cover) // v))
        stock[res] = (stock.get(res) or 0) - units
        cover += units * v
    return cover * ALLOY_W


def _free_alloys(st):
    """Steel/titanium left over after the cards already in hand take their share."""
    me = st.me
    stock = {"steel": me.get("steel") or 0, "titanium": me.get("titanium") or 0,
             "steelValue": me.get("steelValue") or 2, "titaniumValue": me.get("titaniumValue") or 3}
    for c in st.view.get("cardsInHand") or []:
        _alloy_cover(c.get("name"), c.get("calculatedCost") or 0, stock)
    return stock


def _reqs_ok(name, st):
    """True when card requirements are met now (gap ~0)."""
    return _req_gap(name, st) <= 0.05


def _practical_hold_ev(name, cost, st):
    """Conservative keep-in-hand EV for sell decisions (avoids inflated action-loop cv).
    Unaffordable-soon cards score as dead even if their production *would* be great."""
    bd = behaviors().get(name, {})
    gap = _req_gap(name, st)
    if gap >= 99:
        return -8.0
    # Far requirements: speculation, not a plan — don't double-count production hold
    if gap >= 5.0:
        return -3.0 - 0.3 * gap
    near = _near_term_play_budget(st, 3.0)
    tags = (all_cards().get(name) or {}).get("tags") or []
    cash = st.me.get("megacredits", 0) or 0
    pay = cash
    if "building" in tags:
        pay += (st.me.get("steel") or 0) * (st.me.get("steelValue") or 2)
    if "space" in tags:
        pay += (st.me.get("titanium") or 0) * (st.me.get("titaniumValue") or 3)
    # Can't afford in ~3 gens even with income → dead weight (sell for cash to play cheaper engine)
    if cost > near + 2 and cost > pay:
        return -5.0 - 0.05 * (cost - near)
    # Hold value: modest behavior only (not full stream) — playing now is valued in project_net
    v = behavior_value(bd.get("behavior"), st) * 0.25
    vp = bd.get("vp", (all_cards().get(name) or {}).get("victoryPoints"))
    if isinstance(vp, (int, float)):
        v += st.mc(vp) * 0.35
    elif isinstance(vp, dict):
        v += st.mc(0.8)
    if gap >= 3.0 and st.g.get("generation", 1) <= 6:
        v -= 4.0 + gap
    else:
        v -= 1.5 * gap
    if gap >= 1.5 and cost > near * 0.65:
        return -4.0 - gap
    mw = st.money_weight()
    income = _mcprod(st.me) + 0.45 * (st.me.get("terraformRating") or 20)
    short = max(0.0, float(cost) - pay)
    gens_to_pay = short / max(4.0, income)
    if gens_to_pay > st.gens_left * 0.55 or gens_to_pay + gap * 0.5 > st.gens_left + 0.5:
        return -6.0
    gen = st.g.get("generation", 1)
    mcprod = _mcprod(st.me)
    # Broke engine: holding expensive non-income cards is anti-Eric (he plays what he buys)
    if mcprod < 3 and cost >= 12 and gen <= 8:
        prod = (bd.get("behavior") or {}).get("production") or {}
        mc_gain = prod.get("megacredits") or 0
        if not (isinstance(mc_gain, (int, float)) and mc_gain > 0):
            v -= 4.0
    v -= cost * mw * (0.25 + 0.2 * min(2.0, gens_to_pay))
    return v


def _party_place_value(st, party_name):
    """M€-now value of putting one of our delegates into party_name."""
    turmoil = st.g.get("turmoil") or {}
    if not turmoil:
        return 0.0
    me = st.my_color
    parties = {p.get("name"): p for p in (turmoil.get("parties") or []) if isinstance(p, dict)}
    party = parties.get(party_name)
    if not party:
        return 0.5
    ours, leader, lead_n, _tot = _party_counts(party, me)
    tags = st.me.get("tags") or {}
    mcprod = _mcprod(st.me)
    heat_p = st.me.get("heatProduction") or 0
    energy_p = st.me.get("energyProduction") or 0
    plantish = (st.me.get("plantProduction") or 0) + (tags.get("plant") or 0) + (tags.get("microbe") or 0) + (tags.get("animal") or 0)
    # Policy / bonus fit for our engine
    fit = {
        "Mars First": 1.0 + 0.4 * (tags.get("building") or 0),
        "Scientists": 1.2 + 0.5 * (tags.get("science") or 0) + (1.5 if st.gens_left >= 5 else 0),
        "Unity": 1.0 + 0.45 * ((tags.get("venus") or 0) + (tags.get("earth") or 0) + (tags.get("jovian") or 0))
                 + 0.8 * (st.me.get("titaniumProduction") or 0),
        "Greens": 1.0 + 0.35 * plantish,
        "Reds": 0.2,  # filled below
        "Kelvinists": 1.0 + 0.6 * heat_p + 0.4 * energy_p + (1.2 if heat_p + energy_p >= 2 else 0),
    }.get(party_name, 0.8)
    # Chairman / party-leader swing: becoming leader of dominant party → chair next turmoil (+1 TR)
    dominant = turmoil.get("dominant")
    ruling = turmoil.get("ruling")
    swing = 0.0
    becomes_leader = False
    if leader == str(me).lower():
        fit += 0.4  # reinforce incumbency
    elif ours + 1 > lead_n:
        becomes_leader = True
        swing += 2.5 + 0.15 * st.tr_value()  # party leader influence + possible chair path
        if party_name == dominant or (not dominant and _tot >= max(
            (_party_counts(p, me)[3] for p in parties.values()), default=0)):
            swing += 0.55 * st.tr_value()  # likely chairman next
    elif ours + 1 == lead_n and leader and leader != str(me).lower():
        swing += 1.2  # tie for lead (incumbent keeps; still pressure)
    # Reds: valuable mainly to tax TR-racing opponents when we are not the one rushing TR
    if party_name == "Reds":
        my_tr = st.me.get("terraformRating") or 20
        opp_tr = max((p.get("terraformRating") or 20) for p in st.opps) if st.opps else my_tr
        # Someone else is ahead on TR / terraforming pace → Reds slows them more than us
        if opp_tr > my_tr + 1 and st.gens_left <= 6:
            fit = 2.0 + 0.3 * (opp_tr - my_tr)
        elif st.gens_left >= 8 and mcprod < 5:
            fit = -1.0  # early engine game: Reds mostly hurts everyone; don't pile in
        else:
            fit = 0.4
    # Prefer non-ruling parties we can make dominant when their policy fits
    if party_name != ruling and becomes_leader and fit >= 2.0:
        swing += 1.5
    gen = st.g.get("generation", 1)
    # Early + weak economy: shrink pure politics value
    if gen <= 5 and mcprod < 4 and st.gens_left >= 8:
        fit *= 0.55
        swing *= 0.7
    ev_bonus = 0.0
    if knob("gev", GEV):
        try:
            from . import globalevents
            ev_bonus = globalevents.delegate_bonus(st, party_name)
        except Exception:
            ev_bonus = 0.0
    return max(-2.0, fit + swing) + ev_bonus + _party_power_extras(st, party_name, becomes_leader)


def _ruling_bonus(st, party_name, p=None):
    """One-time bonus everyone gets when party_name takes power (rules/turmoil.md), for player p."""
    p = p or st.me
    tags = p.get("tags") or {}
    if party_name == "Mars First":
        return float(tags.get("building") or 0)
    if party_name == "Scientists":
        return float(tags.get("science") or 0)
    if party_name == "Unity":
        return float((tags.get("venus") or 0) + (tags.get("earth") or 0) + (tags.get("jovian") or 0))
    if party_name == "Greens":
        return float((tags.get("plant") or 0) + (tags.get("microbe") or 0) + (tags.get("animal") or 0))
    if party_name == "Kelvinists":
        return float(p.get("heatProduction") or 0)
    if party_name == "Reds":
        my_tr = p.get("terraformRating") or 20
        low = min([(p.get("terraformRating") or 20) for p in st.players] or [my_tr])
        return st.tr_value() if my_tr <= low else 0.0
    return 0.0


def _party_power_extras(st, party_name, becomes_leader):
    """What the old placement value left out: the ruling bonus when our delegate makes this party
    dominant (it rules next generation; everyone gets the bonus, so only our edge counts), and the
    end-game VP for each party we lead (1 VP each, plus 1 for the chairman)."""
    turmoil = st.g.get("turmoil") or {}
    v = 0.0
    try:
        from . import globalevents
        parties = globalevents._parties(st)
        size = {n: sum(p["counts"].values()) for n, p in parties.items()}
        dom = turmoil.get("dominant")
        if party_name in size and party_name != dom and size[party_name] + 1 > size.get(dom, 0):
            mine = _ruling_bonus(st, party_name)
            if party_name != "Reds" and st.opps:
                # everyone gets it: only our edge over the average opponent counts
                mine -= sum(_ruling_bonus(st, party_name, o) for o in st.opps) / len(st.opps)
            v += 0.5 * mine
    except Exception:
        pass
    if becomes_leader and not getattr(st, "final_round", False):
        # 1 VP per party led at game end; leads made late are more likely to last
        keep = 0.7 if st.gens_left <= 2 else (0.45 if st.gens_left <= 4 else 0.25)
        v += keep * st.mc(1.0)
    return v


def _delegate_finishes_lobbyist(st):
    """True when Lobbyist is open and one more delegate gets us to all 7 in parties."""
    g = st.g
    ms = g.get("milestones") or []
    if sum(1 for m in ms if m.get("playerName") or m.get("color")) >= 3:
        return False
    if not any(m.get("name") == "Lobbyist" and not (m.get("playerName") or m.get("color")) for m in ms):
        return False
    turmoil = g.get("turmoil") or {}
    me = st.my_color
    n = 1 if turmoil.get("chairman") == me else 0
    for party in turmoil.get("parties") or []:
        if isinstance(party, dict):
            n += _party_counts(party, me)[0]
    return n == 6


def _party_delegates(st, party_name):
    for party in (st.g.get("turmoil") or {}).get("parties") or []:
        if isinstance(party, dict) and party.get("name") == party_name:
            return _party_counts(party, st.my_color)[0]
    return 0


def _party_req_met(st, party_name):
    return (st.g.get("turmoil") or {}).get("ruling") == party_name or _party_delegates(st, party_name) >= 2


def _unlock_parties(st):
    """Parties where one more delegate (our second) lets us play a card in hand this generation."""
    out = set()
    cash = st.me.get("megacredits", 0) or 0
    for c in st.view.get("cardsInHand") or []:
        reqs = (all_cards().get(c.get("name")) or {}).get("requirements") or []
        party = next((r.get("party") for r in reqs if isinstance(r, dict) and "party" in r), None)
        if not party or _party_req_met(st, party) or _party_delegates(st, party) != 1:
            continue
        if any(isinstance(r, dict) and "party" not in r for r in reqs) and _req_gap(c.get("name"), st) > 0.05:
            continue  # blocked by something else too
        if (c.get("calculatedCost") or 0) <= cash:
            out.add(party)
    return out


def last_gen_for_delegates(st):
    """No turmoil phase follows the last generation, so party leaders and the chairman give nothing.
    True when this is (all but surely) that generation: every track done, or the table can easily
    finish them (Eric: no delegates once it's clear Mars will be terraformed this generation)."""
    return bool(getattr(st, "final_round", False) or (knob("lastdel", 1) and getattr(st, "likely_last", False)))


def _delegate_action_value(st, free):
    """Value of the 'send a delegate' action (before choosing the party)."""
    turmoil = st.g.get("turmoil") or {}
    if not turmoil:
        return -2.0
    if last_gen_for_delegates(st):
        # Only a delegate that completes Lobbyist (all 7 in parties) or unlocks a card in hand
        # still does anything.
        if not _delegate_finishes_lobbyist(st) and not _unlock_parties(st):
            return -1.0 if free else -6.0
    best = max((_party_place_value(st, name) for name in PARTIES), default=0.0)
    gen = st.g.get("generation", 1)
    mcprod = _mcprod(st.me)
    cash = st.me.get("megacredits", 0) or 0
    if free:
        # Free lobby every gen is fine; still don't outrank a real engine play
        base = 1.6 + 0.35 * min(3.0, best)
        if gen <= 4 and mcprod < 3:
            base = min(base, 2.2)  # keep below healthy trades / production plays
        if knob("gev", GEV):
            try:
                from . import globalevents
                base += max(0.0, max(globalevents.delegate_bonus(st, name) for name in PARTIES))
            except Exception:
                pass
        return base
    # Paid 5 M€: only when the swing is real
    cost = 5.0 * st.money_weight()
    net = best - cost
    if gen <= 5 and (mcprod < 5 or cash < 12):
        # Early cash is for cards / colonies / power plants, not politics
        net -= 3.0
        if best < 4.0:
            return -2.5
    if best < 3.0:
        return min(-1.0, net)
    if getattr(st, "nov3_del", False) and net < 2.0:
        # 9 paid delegates in s6e6f70dc063a (45 M€) at net -0.2..+2.2 while holding unaffordable cards
        return min(-1.0, net)
    return net


class Brain(v1.Brain):
    """Same interface and level knobs as v1; valuation is the rollout model above."""
    # Nov 3 fixes, switchable for the bench: opening buy, card-draw backlog, paid-delegate margin.
    # Off: together they lost on the bench (30 games: 27% wins vs 37% for the old code, ~-8 VP).
    nov3_buy = nov3_draw = nov3_del = False
    # Nov 6 fixes (game saaef7b876e15): Moon/Venus catch-up speed in the game-length estimate, and
    # steel/titanium on hand counted against building/space card prices when drafting and buying.
    nov6 = True
    knobs = {}

    def _install_knobs(self):
        _install_knobs(self.knobs)

    def _rush(self):
        return None if self.nov6 else 0.0

    def _flag(self, st):
        st.nov3_draw, st.nov3_del = self.nov3_draw, self.nov3_del
        return st

    def observe(self, view):
        self._install_knobs()
        hist = self.__dict__.setdefault("pace_hist", {})
        g = view["game"]
        gnum = g.get("generation", 1)
        tmp = v1.State(view)
        hist.setdefault(gnum, tmp.steps_left)
        th = self.__dict__.setdefault("track_hist", {"moon": {}, "venus": {}})
        th["moon"].setdefault(gnum, getattr(tmp, "moon_left", 0))
        th["venus"].setdefault(gnum, getattr(tmp, "venus_left", 0))
        self.st = State(view, hist if self.k["plan"] else None, th if self.k["plan"] else None, self._rush())
        self._flag(self.st)
        st = self.st
        if knob("lam", LAM) and self.level >= 4:
            try:
                st.lam = self.money_shadow()
            except Exception:
                st.lam = 1.0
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

    def money_shadow(self):
        """What one more M€ is worth now, in M€ (>= 1). Ranks the hand's playable cards by value
        per M€ of real cost (alloys on hand count), spends this generation's money and next
        generation's income down that list, and returns the return of the first card the money
        doesn't reach. Cached while the hand, cash and generation are unchanged."""
        st = self.st
        me = st.me
        hand = st.view.get("cardsInHand") or []
        key = (st.g.get("generation"), tuple(sorted(c.get("name") or "" for c in hand)),
               me.get("megacredits"), me.get("steel"), me.get("titanium"))
        cache = self.__dict__.setdefault("_lam_cache", {})
        if key in cache:
            return cache[key]
        st.lam = 1.0
        stock = {"steel": me.get("steel") or 0, "titanium": me.get("titanium") or 0,
                 "steelValue": me.get("steelValue") or 2, "titaniumValue": me.get("titaniumValue") or 3}
        plays = []
        for c in hand:
            name, cost = c.get("name"), c.get("calculatedCost") or 0
            if not name or cost <= 0 or _req_gap(name, st) > 1.0:
                continue
            val = self.cv(name)
            if val <= cost:
                continue
            plays.append((val / cost, name, cost))
        plays.sort(reverse=True)
        income = (_mcprod(me) + (me.get("terraformRating") or 20)) * min(1.0, max(0.0, st.gens_left - 1))
        budget = (me.get("megacredits") or 0) + income
        lam = 1.0
        for ratio, name, cost in plays:
            need = cost - _alloy_cover(name, cost, stock) / ALLOY_W
            if need > budget:
                lam = min(knob("lam_max", LAM_MAX), ratio)
                break
            budget -= need
        cache.clear()
        cache[key] = lam
        return lam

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
        v = card_value(name, self.st, self.k["know"]) + tier.bonus(name, self.st)
        if self.level >= 4 and getattr(self, "lane", None):
            v += self.lane_bonus(name)
        return v

    def later_cv(self, name):
        """(value, wait): the card valued at the generations left once we can play it (knob dly),
        in today's M€. value None: it can't be played before the end."""
        st = self.st
        wait = _wait_gens(name, st)
        if wait is None:
            return None, 99.0
        if wait <= 0:
            return self.cv(name), 0.0
        G = st.gens_left
        if wait >= G - 0.3:
            return None, wait
        st.gens_left = max(1.0, G - wait)
        try:
            v = self.cv(name)
        finally:
            st.gens_left = G
        return v, wait

    # ---- projections used by award / milestone / pass decisions ----
    def _award_score_now(self, p, name):
        """Best-effort current standing for an award from live player/board state."""
        if knob("aw2", AW2):
            s = awd.score(self.st.g, p, name)
            if s is not None:
                return s
        n = (name or "").lower()
        tags = p.get("tags") or {}
        if n == "banker":
            return float(_mcprod(p))
        if n == "miner":
            return float((p.get("steel") or 0) + (p.get("titanium") or 0))
        if n == "thermalist":
            return float(p.get("heat") or 0)
        if n == "scientist":
            return float(tags.get("science") or 0)
        if n == "venuphile":
            return float(tags.get("venus") or 0)
        if n in ("contractor", "builder"):
            return float(tags.get("building") or 0)
        if n == "space baron":
            return float(tags.get("space") or 0)
        if n == "full moon":
            return float(tags.get("moon") or 0)
        if n == "landlord":
            # Mars + Moon tiles (game 5: Katya 13+8=21)
            col = p.get("color")
            n_tiles = 0
            for s in (self.st.g.get("spaces") or []):
                if s.get("color") == col and s.get("tileType") is not None:
                    n_tiles += 1
            mo = (self.st.g.get("moon") or {}).get("spaces") or []
            for s in mo:
                if s.get("color") == col and s.get("tileType") is not None:
                    n_tiles += 1
            return float(n_tiles)
        if n == "lunar magnate":
            col = p.get("color")
            mo = (self.st.g.get("moon") or {}).get("spaces") or []
            return float(sum(1 for s in mo if s.get("color") == col and s.get("tileType") is not None))
        if n == "cultivator":
            col = p.get("color")
            return float(sum(1 for s in (self.st.g.get("spaces") or [])
                             if s.get("color") == col and s.get("tileType") == 0))
        # Fallback: briefing tag/feature parse
        desc = ""
        if self.briefing:
            desc = self.briefing.award_rules.get(name, "") or ""
        tags_n, feats, _ = self._needs(desc)
        return float(self._my_count(p, tags_n, feats))

    def _award_growth(self, p, name):
        """Expected score gain per remaining generation for projection."""
        n = (name or "").lower()
        G = max(0.5, self.st.gens_left)
        inc = engine_income(p)
        if n == "banker":
            # MC prod grows with card engine; high-income players explode (Katya 9→63)
            return max(0.4, _mcprod(p) * 0.12 + inc / 35.0)
        if n == "miner":
            return max(0.3, (p.get("steelProduction") or 0) + (p.get("titaniumProduction") or 0)
                       + 0.15 * (p.get("steel") or 0) / G)
        if n == "thermalist":
            return max(0.2, float(p.get("heatProduction") or 0) * 0.85)
        if n == "landlord":
            # Tile pace ≈ greenery/city from plants + engine
            return 0.35 + (p.get("plantProduction") or 0) * 0.25 + inc / 80.0
        if n == "lunar magnate" or n == "full moon":
            moon_left = getattr(self.st, "moon_left", 0) or 0
            moon_tags = float((p.get("tags") or {}).get("moon") or 0)
            return (0.5 if moon_left else 0.05) + moon_tags * 0.05
        if n in ("scientist", "venuphile", "contractor", "space baron", "builder"):
            return 0.25 + inc / 50.0
        return 0.3 + inc / 55.0

    def project_award(self, aw, who=None):
        """P(1st), P(2nd), projected scores for player `who` (default: us). Computes scores
        ourselves if the API list is empty."""
        st = self.st
        who = who or st.my_color
        name = aw.get("name") or ""
        sc = {x["color"]: x["score"] for x in aw.get("scores", [])}
        if not sc:
            sc = {p["color"]: self._award_score_now(p, name) for p in st.players}
        # Merge: prefer higher of API score and our estimate (API can lag mid-turn)
        for p in st.players:
            est = self._award_score_now(p, name)
            sc[p["color"]] = max(sc.get(p["color"], 0), est)
        aw2 = knob("aw2", AW2)
        gen = (st.g.get("generation") or 1)
        G = max(0.0, st.gens_left - 0.5)  # the last generation is half over when the award scores
        proj, fitted = {}, False
        for p in st.players:
            cur = float(sc.get(p["color"], 0))
            # The fitted (income-based) projection is used even with aw2 off: the fallback
            # ignores engines, and the bots lost Innovator twice to GRITH's 100+ M€ engine
            # after funding it on a pace lead (s4fb064002620 gen 9, s601f515ff06a gen 11).
            fit = awd.growth(p, name, cur, gen)
            if fit is not None:
                # Engines accelerate, so income predicts the rest of the game better than pace so
                # far. The fit overrates bots and underrates humans (Eric grew ~30% faster than
                # it predicts), so lean against our own seat and toward everyone else's.
                fitted = True
                lean = 0.85 if p["color"] == st.my_color else 1.15
                proj[p["color"]] = cur + fit * lean * G
                continue
            grow = self._award_growth(p, name)
            # Production awards compound; stock awards less so
            compound = 1.0 + (0.06 if name.lower() == "banker" else 0.03) * st.gens_left
            proj[p["color"]] = cur * compound + grow * st.gens_left
        mine = proj.get(who, 0)
        sigma = 1.2 + 0.55 * st.gens_left
        if fitted:
            # logistic scale ~0.8 sd of the gap between two players' finals
            sigma = 1.0 + 0.8 * awd.rate_sd(name) * G
        others = sorted([v for c, v in proj.items() if c != who], reverse=True)
        def beat(x):
            return 1 / (1 + math.exp(-(mine - x) / max(0.8, sigma)))
        p_first = 1.0
        for x in others:
            p_first *= beat(x)
        p_second = 0.0
        if others:
            p_top2 = beat(others[1]) if len(others) > 1 else 1.0
            p_second = max(0.0, p_top2 - p_first) if st.np > 2 else 0.0
        return p_first, p_second, proj, sc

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
            if "award" in ABL:
                return super().award_value(o, ctx)
            best = max(best, self._one_award_value(aw, cost))
        return best

    def _one_award_value(self, aw, cost):
        """Net value of funding this one award at `cost` (-10 when we shouldn't fund it)."""
        name = aw.get("name") or ""
        p1, p2, proj, sc_now = self.project_award(aw)
        if knob("aw2", AW2) and self.level >= 4:
            return self._one_award_value2(aw, cost, p1, p2)
        mine_now = sc_now.get(self.st.my_color, 0)
        top_now = max(sc_now.values()) if sc_now else 0
        mine_proj = proj.get(self.st.my_color, 0)
        top_proj = max((v for c, v in proj.items() if c != self.st.my_color), default=0)
        # Games 2/3/5: never fund an award we are not projected to win.
        # Game 5: bots funded Banker/Landlord/Miner while trailing hard → gifted Katya 12 VP.
        need = 0.68 if self.st.np <= 2 else (0.62 if self.st.np <= 3 else 0.60)
        # Long games: production awards swing more — demand higher confidence
        if self.st.gens_left >= 5 and name.lower() in ("banker", "landlord", "miner", "thermalist"):
            need = max(need, 0.70)
        if self.level >= 4 and p1 < need:
            return -10
        if self.level >= 4 and mine_now + 0.01 < top_now:
            return -10  # currently trailing
        # Require a comfortable projected margin (not a coin-flip lead)
        # Was 2.0 (+1.5 long game, +1 at 4p): with p1 already gating on confidence, a 3-step margin
        # kept the bots off Lunar Magnate in two games running while they led it 12-9 and 10-8
        # with nobody else close (seb4d2a9bcac3, sdb433d281eca).
        margin_need = 1.0 + (1.0 if self.st.gens_left >= 5 else 0.0) + (0.5 if self.st.np >= 4 else 0.0)
        # Swingy awards need more room: s4fb064002620 gen 9, SLUTERODACTYL funded Innovator leading
        # 30-28-22 and GRITH (105 M€ production) played ~40 cards in 4 gens to win it 61-41.
        margin_need = max(margin_need, awd.rate_sd(name) * max(1.0, self.st.gens_left) ** 0.5)
        if self.level >= 4 and mine_proj < top_proj + margin_need:
            return -10
        exp = 5 * p1 + (2 * p2 if self.st.np > 2 else 0.0)
        opp_gain = (1 - p1) * 5 / max(1, self.st.np - 1)
        return self.st.mc(exp - 0.75 * opp_gain) - cost * self.st.money_weight()

    def _opp_weight(self, color):
        """How much a VP taken from this opponent is worth to us: full-ish for the player we have
        to beat (the VP leader), a share for the rest."""
        st = self.st
        opps = [p for p in st.players if p["color"] != st.my_color]
        if not opps:
            return 0.0
        lead = max(opps, key=_total)
        return 0.75 if color == lead["color"] else 0.75 / max(1, st.np - 1)

    def _slot_denial(self, aw):
        """VP we take from opponents by using up one of the three award slots. Eric funds the three
        awards he leads, usually in gens 9-11, and won all three in 12 of 13 games; a slot he can't
        have is his weakest of those three gone (sb2f46badfc1f: the bots filled all three slots and
        Eric scored 7 award VP instead of 15)."""
        st = self.st
        awards = st.g.get("awards") or []
        open_ = [a for a in awards if not (a.get("playerName") or a.get("color"))]
        slots = 3 - (len(awards) - len(open_))
        if slots <= 0:
            return 0.0
        v = 0.0
        for p in st.players:
            c = p["color"]
            if c == st.my_color:
                continue
            wins = sorted((self.project_award(b, c)[0] for b in open_ if b.get("name") != aw.get("name")),
                          reverse=True)
            # they fund at most `slots` awards; we take one, so they lose their slots-th best
            if len(wins) >= slots and wins[slots - 1] > 0.5:
                v += 5 * wins[slots - 1] * self._opp_weight(c)
        return v

    def _one_award_value2(self, aw, cost, p1, p2):
        """Expected VP for us, minus the expected VP we hand the winner, plus the slot we take
        away from the table, minus the fee. Gated on being the likely winner: funding an award
        someone else wins pays them 5 VP (Host funded Industrialist in sb2f46badfc1f gen 8 and lost
        it to Eric 10 to 11)."""
        st = self.st
        need = 0.62 if st.np <= 2 else 0.55
        if p1 < need:
            return -10
        exp = 5 * p1 + (2 * p2 if st.np > 2 else 0.0)
        gift = 0.0
        for p in st.players:
            if p["color"] != st.my_color:
                q = self.project_award(aw, p["color"])[0]
                gift += 5 * q * self._opp_weight(p["color"])
        deny = self._slot_denial(aw)
        return st.mc(exp - gift + deny) - cost * st.money_weight()

    def _award_choice_value(self, o):
        """Value of one award inside the 'Fund an award' menu, or None if `o` isn't one.
        The menu's value came from its best award, but the pick inside used the generic text score:
        sa8f9ea929164 gen 10, Guy paid 20 M€ to fund Physicist while trailing Eric 12 to 15."""
        if o.get("type") != "option" or "award" in ABL:
            return None
        name = text(o.get("title")).strip()
        awards = self.st.g.get("awards") or []
        aw = next((a for a in awards if a.get("name") == name), None)
        if not aw or aw.get("playerName") or aw.get("color"):
            return None
        funded = sum(1 for a in awards if a.get("playerName") or a.get("color"))
        return self._one_award_value(aw, (8, 14, 20)[min(funded, 2)])

    def milestone_value(self, o):
        st = self.st
        cost = 8
        m = re.search(r"(\d+)", text(o.get("title")))
        if m:
            cost = int(m.group(1))
        urgent = any(x in text(o) for x in getattr(self, "urgent_ms", ()))
        # P4: 5 VP for 8 M€ is excellent — claim when offered (Eric Lobbyist gen 1)
        cash = st.me.get("megacredits", 0) or 0
        bonus = 8.0 + (3.0 if urgent else 1.0) + (2.0 if cash >= cost + 4 else 0.0)
        return st.mc(5 + (2.0 if urgent else 0.5)) - cost * st.money_weight() + bonus

    def _with_eric(self, o, base, card_name=None):
        """Rollout score plus Eric's frequency prior as a tie-breaker. A style prior must never
        turn a losing move into a winning one (it used to add +4.5 to every card action,
        including Utopia Invest cutting M€ production)."""
        try:
            title = text(o.get("title"))
            if base < 0 and eric.option_kind(title) in ("card_action", "standard_project", "trade"):
                return base
            return base + ERIC_W * eric.prior_for_option(self.st, title, card_name)
        except Exception:
            return base

    def option_value(self, o, ctx):
        t = text(o.get("title")).lower()
        st = self.st
        if t.strip() == "undo last action":
            return -1e9
        aw_v = self._award_choice_value(o)
        if aw_v is not None:
            return aw_v
        # Eric-style soft prior (data); applied to menu kinds below via _with_eric
        if t.startswith("pass for this generation"):
            if getattr(st, "final_round", False):
                # Last generation: anything still worth points scores above 0 and gets taken first.
                # Passing beats the leftovers (a free delegate, an action that only adds production).
                return 0.0
            # holding money is fine when there's time to use it; in the last generation it's wasted.
            spare = max(0, st.me.get("megacredits", 0) - 8)
            lost = spare * (1 - st.money_weight()) * 0.15
            # P2: Eric almost never passes while he still has affordable playable cards
            playable_pen = 0.0
            hand = st.view.get("cardsInHand") or []
            cash = st.me.get("megacredits", 0) or 0
            steel_v = (st.me.get("steelValue") or 2)
            ti_v = (st.me.get("titaniumValue") or 3)
            budget = cash + (st.me.get("steel") or 0) * steel_v + (st.me.get("titanium") or 0) * ti_v
            for c in hand:
                if c.get("isDisabled"):
                    continue
                cost = c.get("calculatedCost", 0) or 0
                if cost <= 0:
                    continue
                try:
                    if _reqs_ok(c["name"], st) and cost <= budget + 2 and self.project_net(c, ctx) > -5:
                        playable_pen += 2.0  # play what you buy
                except Exception:
                    if cost <= cash:
                        playable_pen += 3.0
            if (st.me.get("availableBlueCardActionCount") or 0) > 0:
                # only a loss if one of those actions is actually worth taking
                live = [acts.action_value(c.get("name"), st) for c in (st.me.get("tableau") or [])
                        if acts.actions().get(c.get("name"))]
                if any(v is not None and v > 0.5 for v in live):
                    playable_pen += 4.0
            # Late cash-out: holding greenery/city SP money and passing is worse
            if st.gens_left <= 3 and cash >= 18:
                playable_pen += 3.0
            return self._with_eric(o, -lost - playable_pen)
        if "fund an award" in t and self.level >= 4 and "award" not in self.forgot:
            # An award we'd profitably fund can be gone next turn (last slot): rank it above the
            # trade-first boost (400+net). sdb433d281eca gen 13: CUm_mHORE scored Lunar Magnate at
            # +43, traded first, and GRITH took the last slot before its next action.
            v = self.award_value(o, ctx)
            return 500.0 + v if v > 0 else v
        if "milestone" in t:
            if "milestone" in self.forgot:
                return -5
            if self.level >= 4:
                # The server only offers a claim we can make. 5 VP for 8 M€, and the slot can be
                # gone next turn: take it before anything else. (Schlit sat on one for 2 gens
                # because card plays scored 95-347 against the milestone's 45.)
                return 1000.0
            return self._with_eric(o, self.milestone_value(o))
        if t.startswith("pay 10 m") and ("draw 3" in t or "energy and heat" in t):
            # Turmoil ruling-party actions, once per generation: Scientists (draw 3 cards) and
            # Kelvinists (+1 energy and +1 heat production). Taken 5 of 71 times when scored generically.
            cost = 10.0 * st.money_weight()
            if (st.me.get("megacredits") or 0) < 10:
                return -50.0
            if "draw 3" in t:
                gain = 3 * card_draw_value(st)
            else:
                gain = st.prod_value("energy", 1) + st.prod_value("heat", 1)
            return self._with_eric(o, gain - cost)
        m = _FEE_RE.match(t.strip())
        if m:
            # "Pay trade fee" sub-choice: the cheapest way to pay (a card's action used up costs a bit)
            return -col.fee_unit_cost(st, m.group(2).replace("m€", "megacredits"), int(m.group(1))) - (1.0 if m.group(3) else 0.0)
        if t.startswith("trade for free"):
            return -1.0
        if "trade" in t and "colony" in t:
            # What the best open tile gives us now (track position, our colony bonuses, gifts to
            # opponents' colonies) minus the cheapest fee. Was a flat ~14 with a random colony.
            models = None
            for sub in o.get("options") or []:
                if sub.get("type") == "colony" and sub.get("coloniesModel"):
                    models = sub["coloniesModel"]
            net, _name = col.best_trade(st, models)
            if net < 0 and knob("tradefloor", TRADEFLOOR):
                # Nov 13 live: Host paid 3 titanium to trade with Venus at a position that pays
                # nothing, because passing scored lower (-8) than the trade's own -8.6 did.
                return -50.0 + net
            v = self._with_eric(o, net)
            if knob("bfirst", BFIRST) and _name and self._build_first(st, _name):
                # geff/pe8f711a6ae1 gen 4: traded with Europa, then built on Europa the next action.
                # Built first, our own colony there pays us its bonus on this trade.
                return v
            if self.level >= 4 and net >= TRADE_FIRST_MIN:
                # A fleet trades once per generation, so a good trade should go before ordinary
                # plays. Scored one action at a time, a card play won every turn until the cash
                # was gone: Katya (Poseidon, se176fbeb9241) never traded in 11 gens with trades
                # worth +2..+13 M€. Ranks below a milestone claim (1000).
                return max(v, 400.0 + net)
            return v
        if "delegate" in t or "send a delegate" in t or "lobby" in t:
            free = ("lobby" in t or "free" in t or "available" in t)
            return self._with_eric(o, _delegate_action_value(st, free))
        if "sell patents" in t:
            if getattr(st, "final_round", False):
                return self._sell_patents_value(o)  # Eric dumps dead cards at the end; no style prior
            return self._with_eric(o, self._sell_patents_value(o))
        if "standard project" in t:
            return self._with_eric(o, self._standard_projects_menu_value(o, ctx))
        # World Government Terraforming / solar-phase parameter pick
        if any(p in t for p in ("increase temperature", "increase oxygen", "add an ocean", "raise the venus", "increase venus")) or (
            "world government" in t or (t.strip() in ("temperature", "oxygen", "ocean", "oceans", "venus"))
        ):
            return self._wgt_param_value(t)
        if "convert 8 heat" in t or ("heat" in t and "temperature" in t and "convert" in t):
            if st.temp_left <= 0:
                # The server still offers it at max temperature (with a warning) and it does
                # nothing. Scored 0, it beat passing, so bots burned heat 8 at a time and dragged
                # out the end of each generation (Katya's game sc7cb2a2fe17e, 11 times from gen 12).
                return -50.0
            return st.global_value("temperature") - (2 if "convert" in self.forgot else 0)
        if "plants into greenery" in t or ("convert" in t and "greenery" in t):
            return st.global_value("oxygen") + st.vp_value() + 1 - (3 if "convert" in self.forgot else 0)
        if "ceo" in t or "opg" in t or "once per game" in t:
            return self._with_eric(o, ceo_mod.opg_action_score(st))
        if knob("tgt", TGT):
            # "Remove 4 plants from red" was scored as our own loss (-3.2) and lost to "Skip
            # removing plants" (-0.5): 12 of 13 removals in the live archives were skipped.
            m = _REMOVE_RE.match(t.strip())
            if m:
                return plant_removal_value(st, m.group(2), int(m.group(1)))
            if t.startswith("skip removing plants") or t.strip() == "skip removal":
                return -0.05
        r = response_value(t, st)
        if r is not None:
            return r
        sub = ceo_mod.score_ceo_suboption(o, st)
        if sub is not None:
            return self._with_eric(o, sub)
        # Choices inside a card action (e.g. Utopia Invest: which production to cut for 4 resources)
        sub = acts.or_option_value(t, st)
        if sub is not None:
            return sub
        # Play project / blue actions / etc. from v1 — add Eric prior on top
        base = super().option_value(o, ctx)
        # If this is a projectCard option, bias by best card's Eric tag prior
        card = None
        if o.get("cards"):
            try:
                card = max(o["cards"], key=lambda c: self.project_net(c, ctx) if not c.get("isDisabled") else -999).get("name")
            except Exception:
                card = (o["cards"][0] or {}).get("name")
        return self._with_eric(o, base, card)

    def _sell_keep(self, c):
        """(dead, keep_value) for one hand card when deciding Sell Patents.
        Dead = can't be played before the game ends: a max requirement already passed, a
        requirement that can't arrive in time, or a cost we can't reach. A live card keeps at
        least what a fresh card is worth (community table: ~3.5 M€ early, ~2 late), or more
        when playing it later clearly pays. Live bug (Nov 1): the old hold score subtracted most
        of the cost, so every card not playable today scored below zero and both bots sold
        their whole hand at the end of gen 1, including a card bought minutes earlier."""
        st = self.st
        name = c["name"]
        cost = c.get("calculatedCost", 0) or 0
        gl = max(0.5, st.gens_left)
        gap = _req_gap(name, st)
        tags = (all_cards().get(name) or {}).get("tags") or []
        pay = st.me.get("megacredits", 0) or 0
        if "building" in tags:
            pay += (st.me.get("steel") or 0) * (st.me.get("steelValue") or 2)
        if "space" in tags:
            pay += (st.me.get("titanium") or 0) * (st.me.get("titaniumValue") or 3)
        income = max(4.0, _mcprod(st.me) + 0.45 * (st.me.get("terraformRating") or 20))
        gens_to_pay = max(0.0, cost - pay) / income
        if gap >= 99 or gap > 1.7 * gl or gens_to_pay > 0.6 * gl:  # tracks move ~1.6 steps/gen at most
            return True, 0.0
        if st.gens_left <= 1.2 and (gap > 0.05 or cost > pay):
            return True, 0.0  # final generation: anything not playable now scores nothing
        mw = st.money_weight()
        floor = 2.0 + 1.5 * min(1.0, st.gens_left / 8.0)
        try:
            later = 0.5 * max(0.0, self.cv(name) - cost * mw)
        except Exception:
            later = 0.0
        return False, max(floor, later)

    def _sell_plan(self, cards):
        """Which cards to sell now and what it's worth (Eric's rule, Nov 1):
        - a dead card (can't be played before the end) is held until the cash is needed,
          then sold first; in the final round the dead cards are dumped;
        - otherwise sell only to afford something right now (a card, milestone, award or
          standard project), and only as many cards as that takes; a live card goes only
          when what it buys is worth more than the card.
        Returns (cards to sell, value, scored)."""
        st = self.st
        me = st.me
        scored = [(self._sell_keep(c), c) for c in cards]
        # More hand than money: live cards that don't fit what we can spend before the end are dead
        budget = ((me.get("megacredits", 0) or 0) + (me.get("steel") or 0) * (me.get("steelValue") or 2)
                  + (me.get("titanium") or 0) * (me.get("titaniumValue") or 3))
        gl = max(0.5, st.gens_left)
        income = max(4.0, _mcprod(me) + 0.45 * (me.get("terraformRating") or 20))
        # Half of future income (growing ~1 M€/gen) is left for today's hand; the rest buys new cards
        budget += 0.5 * (income * gl + 0.5 * gl * gl)
        live = sorted([(k, c) for (d, k), c in scored if not d],
                      key=lambda x: (-x[0], x[1].get("calculatedCost", 0) or 0))
        spent, excess = 0.0, set()
        for k, c in live:
            cost = c.get("calculatedCost", 0) or 0
            if spent + cost <= budget:
                spent += cost
            else:
                excess.add(c["name"])
        scored = [((d or c["name"] in excess, 0.0 if c["name"] in excess else k), c) for (d, k), c in scored]
        # Dead first (most expensive first), then live cards by keep value
        cands = [c for (_dk, c) in sorted(scored, key=lambda x: (not x[0][0], x[0][1],
                                                                 -(x[1].get("calculatedCost", 0) or 0)))]
        keep = {c["name"]: k for (_d, k), c in scored}
        dead = {c["name"] for (d, _k), c in scored if d}
        cash0 = me.get("megacredits", 0) or 0
        spend = self._spend_options(cards)
        base = self._best_spend(spend, cash0, ())
        best_k, best_v = 0, 0.0
        for k in range(1, min(len(cands), 8) + 1):
            names = {c["name"] for c in cands[:k]}
            gain = self._best_spend(spend, cash0 + k, names) - base
            lost = sum(keep[n] for n in names)
            v = gain - lost - 0.3  # an action spent
            if st.final_round:
                v += 0.2 * sum(1 for n in names if n in dead)  # end dump: the M€ is the tiebreaker
            if v > best_v + 1e-6:
                best_k, best_v = k, v
        if st.final_round:
            # Dump every dead card at the end (Eric), plus whatever the best purchase needed
            sold = cands[:best_k] + [c for c in cands[best_k:] if c["name"] in dead]
            if sold and best_v <= 0:
                best_v = 0.2 * len(sold) - 0.1
            return sold, best_v, scored
        return cands[:best_k], best_v, scored

    def _spend_options(self, cards):
        """Things cash could buy right now: [(M€ needed after alloys, net value, card name or None)]."""
        st, me = self.st, self.st.me
        mw = st.money_weight()
        out = []
        for c in cards:
            name = c["name"]
            if _req_gap(name, st) > 0.05:
                continue
            cost = c.get("calculatedCost", 0) or 0
            tags = (all_cards().get(name) or {}).get("tags") or []
            # Units the card makes you spend on top of its price (Moon cards): must be held, and can't pay
            reserve = reserve_units(name)
            if any((me.get(res) or 0) < n for res, n in reserve.items()):
                continue
            alloy = 0
            if "building" in tags:
                alloy += ((me.get("steel") or 0) - reserve.get("steel", 0)) * (me.get("steelValue") or 2)
            if "space" in tags:
                alloy += ((me.get("titanium") or 0) - reserve.get("titanium", 0)) * (me.get("titaniumValue") or 3)
            try:
                net = self.cv(name) - cost * mw
            except Exception:
                continue
            out.append((max(0, cost - alloy), net, name))
        for key, eff in SP_ALL:
            if "Sell" in key or "Excavate" in key:
                continue
            cost = _SP_COSTS.get(key, 15)
            alloy = next((a for k, _, _, a in MOON_SP if k == key), None)
            if alloy and (not st.g.get("moon") or (me.get(alloy) or 0) < 1):
                continue
            if "Power Plant" in key and st.energy_demand() <= (me.get("energyProduction") or 0):
                continue
            if st.final_round and ("Power Plant" in key or "Build Colony" in key):
                continue
            out.append((cost, behavior_value(eff, st) - cost * mw, None))
        g = st.g
        ms = g.get("milestones") or []
        if sum(1 for m in ms if m.get("playerName") or m.get("color")) < 3 and getattr(self, "briefing", None):
            rules = getattr(self.briefing, "milestone_rules", {}) or {}
            for m in ms:
                if m.get("playerName") or m.get("color"):
                    continue
                try:
                    tags, feats, thr = self._needs(rules.get(m["name"], ""))
                    if (tags or feats) and thr and self._my_count(me, tags, feats) >= thr:
                        out.append((8, st.mc(5) - 8 * mw, None))
                except Exception:
                    pass
        aw = g.get("awards") or []
        funded = sum(1 for a in aw if a.get("playerName") or a.get("color"))
        if funded < 3 and aw:
            cost = (8, 14, 20)[funded]
            o = {"title": "Fund an award (%d M€)" % cost,
                 "options": [{"title": a["name"]} for a in aw if not (a.get("playerName") or a.get("color"))]}
            try:
                v = self.award_value(o, {})
                if v > 0:
                    out.append((cost, v, None))
            except Exception:
                pass
        return out

    @staticmethod
    def _best_spend(spend, cash, excluded):
        """Best single purchase cash can make now (0 = nothing worth buying)."""
        best = 0.0
        for cost, net, name in spend:
            if cost <= cash and (name is None or name not in excluded) and net > best:
                best = net
        return best

    def _sell_patents_value(self, o):
        """Sell to buy something now, or dump dead cards in the final round (see _sell_plan)."""
        st = self.st
        cards = [c for c in (o.get("cards") or st.view.get("cardsInHand") or []) if not c.get("isDisabled")]
        if not cards:
            return -4.0
        sold, v, _ = self._sell_plan(cards)
        if not sold:
            return -10.0
        return v

    def _build_first(self, st, tile):
        """True when we would rather build our colony on `tile` before trading there this turn:
        it's our best build, it's worth its 17 M EUR, and we can pay for it now."""
        if st.final_round or (st.me.get("megacredits") or 0) < _SP_COSTS.get("Build Colony", 17):
            return False
        v, best = col.best_build(st)
        if best != tile:
            return False
        mw = st.money_weight()
        return v + sp_early_adjust("Build Colony", st) > _SP_COSTS.get("Build Colony", 17) * mw

    def _standard_projects_menu_value(self, o, ctx):
        """Score opening Standard projects — live API often sends a bare option with no card list."""
        if o.get("cards"):
            return self.best_project(o, ctx) - 0.5
        st, me = self.st, self.st.me
        mw = st.money_weight()
        budget = (me.get("megacredits", 0) or 0) + (me.get("steel", 0) or 0) * (me.get("steelValue") or 2)             + (me.get("titanium", 0) or 0) * (me.get("titaniumValue") or 3)
        best = -1.0
        gen = st.g.get("generation", 1)
        cashout = st.gens_left <= 3.5 or (st.gens_left / max(1.0, gen + st.gens_left)) <= 0.28
        for key, eff in SP_ALL:
            cost = _SP_COSTS.get(key, 15)
            if cost > budget:
                continue
            alloy = next((a for k, _, _, a in MOON_SP if k == key), None)
            if alloy:
                if not st.g.get("moon") or (me.get(alloy) or 0) < 1:
                    continue  # Moon SPs need 1 steel/titanium up front (and the Moon in play)
            if "Power Plant" in key and st.energy_demand() <= (me.get("energyProduction") or 0):
                continue  # energy we can't use
            v = behavior_value(eff, st) - cost * mw
            if knob("msp", MSP):
                from . import milestones
                v += float(knob("msp", MSP)) * milestones.progress_value(st, None, eff)
            if _fin(st):
                if "Sell" not in key and cost <= (me.get("megacredits", 0) or 0):
                    best = max(best, v)
                continue
            v += sp_early_adjust(key, st)
            # P5: late cash-out — City / Greenery / Air Scrapping / Asteroid spike; Sell Patents dies
            if cashout:
                if any(x in key for x in ("Greenery", "City", "Air Scrapping", "Aquifer")):
                    v += 6.0 + 1.5 * max(0.0, 3.5 - st.gens_left)
                elif "Asteroid" in key:
                    v += 2.5
                elif "Sell Patents" in key or "Power Plant" in key:
                    v -= 4.0
            try:
                v += ERIC_W * eric.prior_for_standard_project(st, key)
            except Exception:
                pass
            best = max(best, v)
        return best

    def choose_colony(self, names, node, ctx):
        """Pick the colony by what the prompt is for (trade / build / track / remove), not at random."""
        if self.level <= 2 and self.rng.random() < 0.3:
            return self.rng.choice(names)
        return col.choose_colony(self.st, names, text(node.get("title")))

    def choose_player(self, node, ctx):
        """Which player an effect hits (knob tgt): the one where the damage is worth most to us.
        Was: the highest TR, always."""
        seq = list(node.get("players") or [])
        if not knob("tgt", TGT) or self.level < 3 or not seq:
            return self.choose(seq, ctx)
        st = self.st
        t = text(node.get("title")).lower()
        by = {p["color"]: p for p in st.players}
        m = re.search(r"(remove|steal) up to (\d+) ([a-z€]+)", t)
        res = None
        if m:
            res = {"m€": "megacredits", "megacredit": "megacredits"}.get(m.group(3), m.group(3))
        helpful = "add" in t or "give" in t or "gain" in t
        vals = []
        for c in seq:
            w = opp_weight(st, c)
            if helpful:
                w = 1.0 if c == st.my_color else -abs(w)
            amount = 1.0
            if m and res and c in by:
                amount = min(int(m.group(2)), by[c].get(res) or 0)
                if _protected(by[c], "protectedResources", res):
                    amount = 0.0
            # ties go to the stronger player
            vals.append(w * amount + 1e-4 * projected_score(by[c], st) if c in by else w * amount)
        return seq[max(range(len(seq)), key=lambda i: vals[i])]

    def choose(self, seq, ctx):
        seq = list(seq)
        if seq and all(isinstance(x, str) and x in PARTIES for x in seq):
            vals = [_party_place_value(self.st, name) for name in seq]
            if last_gen_for_delegates(self.st):
                unlock = _unlock_parties(self.st)
                vals = [v + (100.0 if name in unlock else 0.0) for v, name in zip(vals, seq)]
            return seq[self.pick(vals)]
        return super().choose(seq, ctx)

    def _corp_model(self, name):
        bd = behaviors().get(name, {})
        start = bd.get("startingMegaCredits") or all_cards().get(name, {}).get("startingMegaCredits") or 0
        v = start + behavior_value(bd.get("behavior"), self.st, name=name)
        v += behavior_value(bd.get("firstAction"), self.st) if isinstance(bd.get("firstAction"), dict) else 0
        moon_req = bool((self.st.g.get("gameOptions") or {}).get("requiresMoonTrackCompletion"))
        v += meta.corp_bias(name, self.st.np, moon_required=moon_req)
        return v

    def corp_value(self, name):
        """Corporations live or die on ongoing abilities and drawbacks the rollout can't see
        (Point Luna's draw, Polyphemos' 5-M€ cards): the tier list leads, the model refines.
        Smoke game: the bot picked Polyphemos [40] over Point Luna [90]."""
        v = self._tier_blend(name, self._corp_model(name), "corporation", self._corp_model)
        bd = behaviors().get(name, {})
        start = bd.get("startingMegaCredits") or all_cards().get(name, {}).get("startingMegaCredits") or 0
        # Merger pays 42 after picking: corps that leave you solvent after the fee are better
        if any((x.get("name") == "Merger") for x in (self.st.me.get("tableau") or [])):
            v += 0.25 * start
            if start < 42:
                v -= (42 - start) * 0.15
        return v

    TIER_LEAD = 0.65  # weight of the tier list for corp / prelude picks

    def _tier_blend(self, name, model, kind, model_fn):
        """Blend a model value with the tier score mapped onto the model's own M€ scale
        (same mean/spread over the whole pool of that card type)."""
        s = tier.score(name)
        if s is None:
            return model
        key = (kind, round(self.st.gens_left))
        cache = self.__dict__.setdefault("_tier_stats", {})
        if key not in cache:
            pool = [c["name"] for c in all_cards().values() if (c.get("type") or "").lower() == kind
                    and tier.score(c["name"]) is not None] if isinstance(all_cards(), dict) else []
            ms = [model_fn(n) for n in pool]
            ts = [float(tier.score(n)) for n in pool]
            if len(ms) >= 10:
                mm, tm = sum(ms) / len(ms), sum(ts) / len(ts)
                sm = (sum((x - mm) ** 2 for x in ms) / len(ms)) ** 0.5 or 1.0
                st_ = (sum((x - tm) ** 2 for x in ts) / len(ts)) ** 0.5 or 1.0
                cache[key] = (mm, sm, tm, st_)
            else:
                cache[key] = None
        stats = cache[key]
        if not stats:
            return model
        mm, sm, tm, st_ = stats
        tier_mc = mm + (float(s) - tm) / st_ * sm
        return (1 - self.TIER_LEAD) * model + self.TIER_LEAD * tier_mc

    def project_net(self, c, ctx):
        name, cost = c["name"], c.get("calculatedCost", 0)
        is_sp = (":SP" in name or c.get("standardProjectCanPayWith") is not None
                 or any(name == k for k, _, _, _ in MOON_SP))
        if not is_sp and not _reqs_ok(name, self.st):
            return -50  # unmet requirements — never treat as a playable engine card
        if is_sp:
            eff = next((e for k, e in SP_ALL if k in name), None)
            v = behavior_value(eff, self.st) if eff else 1.0
            if eff and knob("msp", MSP):
                from . import milestones
                v += float(knob("msp", MSP)) * milestones.progress_value(self.st, None, eff)
            if knob("spick", SPICK) and not _fin(self.st):
                v += sp_early_adjust(name, self.st)  # geff82f618b4e: the menu had it, this pick didn't
            low = name.lower()
            if "power plant" in low and self.st.energy_demand() <= (self.st.me.get("energyProduction") or 0):
                return -8.0  # 11 M€ for energy we can't use (game s8b15e9776bbb: 9 of these, 99 M€)
        else:
            v = self.cv(name)
        me = self.st.me
        steel_v = me.get("steelValue") or 2
        ti_v = me.get("titaniumValue") or 3
        tags = (all_cards().get(name) or {}).get("tags") or []
        pay = (me.get("megacredits", 0) or 0)
        # units the card makes you spend on top of its price must be held and can't pay for it
        ru = {} if is_sp else reserve_units(name)
        if any((me.get(res) or 0) < n for res, n in ru.items()):
            return -50
        spw = c.get("standardProjectCanPayWith")
        spw = spw if isinstance(spw, dict) else {}
        # the server says which alloys a standard project takes; Excavate takes steel (Nov 29)
        if "building" in tags or spw.get("steel") or (is_sp and any(
                x in name for x in ("Plant", "City", "Colony", "Excavate"))):
            pay += ((me.get("steel", 0) or 0) - ru.get("steel", 0)) * steel_v
        if "space" in tags or spw.get("titanium") or (is_sp and ("Asteroid" in name or "Air" in name)):
            pay += ((me.get("titanium", 0) or 0) - ru.get("titanium", 0)) * ti_v
        if cost > pay:
            return -50
        if _fin(self.st):
            # steel and titanium have no other use left: only the M EUR part costs anything
            alloy = pay - (me.get("megacredits", 0) or 0)
            return v - max(0, cost - alloy) * self.st.money_weight()
        net = v - cost * self.st.money_weight() * getattr(self.st, "lam", 1.0)
        # Thin M€ engine: a small push toward income cards. The rollout is calibrated now
        # (1 M€-prod ~5 M€ in gen 1), so this is a nudge, not the +15..+29 it used to be.
        mcprod = _mcprod(me)
        if not is_sp and self.st.gens_left >= 4 and mcprod < 6:
            prod = (behaviors().get(name, {}).get("behavior") or {}).get("production") or {}
            mc_gain = prod.get("megacredits") or 0
            if isinstance(mc_gain, (int, float)) and mc_gain > 0:
                net += (1.5 + 1.0 * mc_gain) * (1.5 if mcprod < 3 else 1.0)
        # Late standard-project cash-out
        if is_sp and self.st.gens_left <= 3.5:
            low = name.lower()
            if any(k in low for k in ("greenery", "city", "air scrap", "aquifer")):
                net += 2.0 + 1.0 * max(0.0, 3.5 - self.st.gens_left)
            if "sell patent" in low:
                net -= 12.0
        # Eric-style prior: once, at tie-breaker strength (was added three times, ~+43 M€ per card)
        if not is_sp:
            try:
                net += ERIC_W * (eric.prior_for_card(self.st, name) + eric.prior_for_kind(self.st, "play_card"))
            except Exception:
                pass
        return net

    def best_action_value(self, o):
        """Best net value among the offered card actions (spend and production cuts included)."""
        vals = []
        for c in o.get("cards", []):
            if c.get("isDisabled"):
                continue
            v = acts.action_value(c["name"], self.st)
            if v is not None:
                vals.append(v)
        return max(vals) if vals else -2.0

    def choose_cards(self, node, ctx):
        """Remember the opening corporation / prelude picks so the opening buy can budget for them."""
        t = text(node.get("title")).lower()
        if "initial" in t and "buy" in t and self.k.get("full") and "ibuy" not in ABL:
            return self._initial_buy(node, ctx)
        out = self._choose_cards_core(node, ctx)
        if isinstance(ctx, dict) and self.st.g.get("generation", 1) <= 1:
            if "corporation" in t:
                ctx["opening_corp"] = out[0] if out else None
            elif "prelude" in t:
                ctx.setdefault("opening_preludes", []).extend(out)
        return out

    # Preludes whose effect is custom code (no behavior the rollout can read): value them from the
    # community tier list's money scale (avg prelude ~24.5 M€ at score ~65, ~1 M€ per point).
    _TIER_VALUED = {"Merger", "Double Down", "Project Eden", "Executive Order", "By-Election",
                    "Co-leadership", "New Partner", "Valuable Gases", "Survey Mission"}

    def _prelude_model(self, name):
        base = self.cv(name) + meta.prelude_bias(name)
        s = tier.score(name)
        no_behavior = not (behaviors().get(name) or {}).get("behavior")
        if s is not None and (name in self._TIER_VALUED or no_behavior):
            tv = 24.5 + (float(s) - 65.0)
            if name == "Merger":
                # a second corporation pays off every generation: worth more in long games
                # (Eric's Moon+Venus games run ~16 gens; he opened Merger + Double Down)
                tv *= max(0.8, min(1.4, self.st.gens_left / 9.0))
            base = max(base, tv)
        return base

    def _prelude_value(self, name):
        return self._tier_blend(name, self._prelude_model(name), "prelude", self._prelude_model)

    def _prelude_pair(self, names):
        """Pick 2 preludes as a pair: Double Down copies the other prelude's effect."""
        vals = {n: self._prelude_value(n) for n in names}
        best, pair = None, names[:2]
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if "Double Down" in (a, b):
                    other = b if a == "Double Down" else a
                    v = 2 * vals[other] if other != "Double Down" else 0
                else:
                    v = vals[a] + vals[b]
                if best is None or v > best:
                    best, pair = v, [a, b]
        return pair

    def _initial_buy(self, node, ctx):
        """Opening hand: buy only what we can pay for AND play in the first ~2 generations.
        Game s8b15e9776bbb: Gary kept 8, Schlit 7, then sold 13 of them in generation 1
        (Ants, Venus Magnetizer, Giant Solar Shade... requirements far away)."""
        st = self.st
        cards = [c for c in node["cards"] if not c.get("isDisabled")]
        lo, hi = node.get("min", 0), min(node.get("max", 10), len(cards))
        ctx = ctx if isinstance(ctx, dict) else {}
        corp = ctx.get("opening_corp")
        bd = behaviors().get(corp or "", {})
        start = bd.get("startingMegaCredits") or all_cards().get(corp or "", {}).get("startingMegaCredits") or 42
        mcprod = ((bd.get("behavior") or {}).get("production") or {}).get("megacredits") or 0
        pre_mc = 0
        for p in ctx.get("opening_preludes") or []:
            pb = (behaviors().get(p) or {}).get("behavior") or {}
            s = (pb.get("stock") or {}).get("megacredits")
            pre_mc += s if isinstance(s, (int, float)) else 0
            pm = (pb.get("production") or {}).get("megacredits")
            mcprod += pm if isinstance(pm, (int, float)) else 0
        n_merge = (ctx.get("opening_preludes") or []).count("Merger")
        if "Merger" in (ctx.get("opening_preludes") or []) and "Double Down" in (ctx.get("opening_preludes") or []):
            n_merge += 1
        # Each Merger brings a corp's starting M€ (~45) and costs 42; keep cash to cover the gap
        pre_mc += n_merge * (45 - 42) - n_merge * 6
        tr = (st.me.get("terraformRating") or 20)
        # money for buying + playing across gen 1 and gen 2
        pool = start + pre_mc + (tr + mcprod) * 1.0
        mw = st.money_weight()
        scored = []
        ost = self._opening_state(ctx) if self.nov3_buy else None
        saved = self.st
        if ost is not None:
            self.st = ost
        try:
            for c in cards:
                cost = c.get("calculatedCost", all_cards().get(c["name"], {}).get("cost", 10)) or 0
                gap = _req_gap(c["name"], self.st)
                if gap >= 3:
                    continue  # can't play it for many generations: this is what got sold in gen 1
                net = self.cv(c["name"]) - cost * mw - 3 - (6 if gap >= 1.5 else 0)
                mcg = ((behaviors().get(c["name"]) or {}).get("behavior") or {}).get("production") or {}
                mcg = mcg.get("megacredits") if isinstance(mcg.get("megacredits"), (int, float)) else 0
                scored.append((net, cost, c["name"], mcg))
        finally:
            self.st = saved
        scored.sort(reverse=True)
        out = []
        kbuy = bool(knob("kbuy", KBUY)) and self.level >= 4
        if self.nov3_buy or kbuy:
            # Best set that fits, not best-first: Guy (s6e6f70dc063a) kept only Earth Elevator
            # (43 M€) because it scored highest and then nothing else fit the 50 M€ budget.
            # Every card costs 3 now; the best 4 must also be playable from the pool.
            pos = [x for x in scored if x[0] > 0][:12]
            best, best_v = [], 0.0
            for mask in range(1, 1 << len(pos)):
                chosen = [pos[i] for i in range(len(pos)) if mask >> i & 1]
                if len(chosen) > hi:
                    continue
                v = sum(x[0] for x in chosen)
                if v <= best_v:
                    continue
                need = sum(3 + (cost if i < 4 else cost * 0.4) for i, (_n, cost, _nm, _g) in enumerate(chosen))
                if kbuy:
                    need -= sum(max(0, g) for (_n, _c, _nm, g) in chosen[:4])  # paid back before gen 2
                if need <= pool:
                    best, best_v = chosen, v
            out = [x[2] for x in best]
        else:
            spent = 0.0
            for net, cost, name, _g in scored:
                if len(out) >= hi or net <= 0:
                    break
                # every card costs 3 now; the first few must also be playable from the pool
                need = 3 + (cost if len(out) < 4 else cost * 0.4)
                if spent + need > pool:
                    continue
                out.append(name)
                spent += need
        for net, cost, name, _g in scored:
            if len(out) >= lo:
                break
            if name not in out:
                out.append(name)
        return out

    _PROD_KEYS = {"megacredits": ("megaCreditProduction", "megacreditProduction"), "steel": ("steelProduction",),
                  "titanium": ("titaniumProduction",), "plants": ("plantProduction",),
                  "energy": ("energyProduction",), "heat": ("heatProduction",)}

    def _opening_state(self, ctx):
        """The board once the chosen corporations and preludes are in play: their production, stock,
        tags and tableau. The opening hand was scored on an empty board, so Domed Crater and Noctis
        City looked like they cut energy we didn't have (Guy had 4 from Nirgal + Power Generation)."""
        import copy
        names = [n for n in [ctx.get("opening_corp")] + list(ctx.get("opening_preludes") or []) if n]
        if not names:
            return None
        try:
            v = copy.deepcopy(self.st.view)
            me = v["thisPlayer"]
            tags = dict(me.get("tags") or {})
            tab = list(me.get("tableau") or [])
            for n in names:
                b = (behaviors().get(n) or {}).get("behavior") or {}
                for k, q in (b.get("production") or {}).items():
                    if isinstance(q, (int, float)) and k in self._PROD_KEYS:
                        for key in self._PROD_KEYS[k]:
                            me[key] = (me.get(key) or 0) + q
                for k, q in (b.get("stock") or {}).items():
                    if isinstance(q, (int, float)) and k in self._PROD_KEYS:
                        me[k] = (me.get(k) or 0) + q
                for t in (all_cards().get(n) or {}).get("tags") or []:
                    if t:
                        tags[t] = tags.get(t, 0) + 1
                tab.append({"name": n})
            me["tags"], me["tableau"] = tags, tab
            s = State(v, getattr(self, "pace_hist", None) if self.k["plan"] else None,
                      getattr(self, "track_hist", None) if self.k["plan"] else None, self._rush())
            return self._flag(s)
        except Exception:
            return None

    def _choose_cards_core(self, node, ctx):
        t = text(node.get("title")).lower()
        if "buy" in t and self.k.get("full") and "initial" not in t and "buy" not in ABL:
            return self._buy(node)
        cards = [c for c in node["cards"] if not c.get("isDisabled")]
        lo, hi = node.get("min", 0), min(node.get("max", 1), len(cards))
        lo = min(lo, hi)
        if "perform an action" in t and cards:
            # Pick the card whose action is worth most now (not the card's general value)
            def av(c):
                v = acts.action_value(c["name"], self.st)
                return -999.0 if v is None else v
            ranked = sorted(cards, key=lambda c: -av(c))
            return [c["name"] for c in ranked[:max(lo, 1)]]
        if "sell" in t and cards:
            # Sell exactly the cards the sell value counted: dead ones only (see _sell_keep)
            sold, _gain, scored = self._sell_plan(cards)
            out = [c["name"] for c in sold[:hi]]
            if len(out) < lo:
                for (_d, k), c in sorted(scored, key=lambda x: x[0][1]):
                    if c["name"] not in out:
                        out.append(c["name"])
                    if len(out) >= lo:
                        break
            return out
        # Setup / Co-leadership: pick the CEO that fits corp, preludes, and table
        if ("select ceo" in t or (lo == hi == 1 and cards and all(c["name"] in ceo_mod.CEO for c in cards))):
            ranked = sorted(cards, key=lambda c: -(ceo_mod.select_value(c["name"], self.st, ctx) + meta.ceo_select_bias(c["name"])
                                                   + tier.bonus(c["name"], self.st, weight=0.25)))
            return [c["name"] for c in ranked[:max(lo, 1)]]
        # Merger second corporation: same corp_value, but bias to high starting MC (pay 42)
        if "corporation" in t and any(
            (x.get("name") == "Merger") for x in (self.st.me.get("tableau") or [])
        ):
            ranked = sorted(cards, key=lambda c: -(self.corp_value(c["name"]) + 0.15 * (
                (behaviors().get(c["name"]) or {}).get("startingMegaCredits")
                or all_cards().get(c["name"], {}).get("startingMegaCredits") or 0)))
            return [c["name"] for c in ranked[:max(lo, 1)]]
        # Draft of project cards: what the card adds to this round's picks, plus what taking it
        # keeps from the next player (see _draft_pick)
        if (self.k.get("full") and ("keep" in t or "draft" in t) and lo == hi == 1 and self.st.np > 1
                and self.level >= 4 and "draft" not in ABL and not getattr(self, "old_draft", False) and cards
                and all((all_cards().get(c["name"]) or {}).get("type") in ("automated", "active", "event")
                        for c in cards)):
            return [self._draft_pick(cards, node)]
        # Draft / keep-one: own EV + hate-draft cornerstones (meta scales by player count)
        if self.k.get("full") and ("keep" in t or "draft" in t) and lo == hi == 1 and self.st.np > 1:
            def draft_score(c):
                cost = c.get("calculatedCost", 0) or 0
                own = self.cv(c["name"]) - cost * 0.45
                deny = meta.hate_weight(c["name"], self.st.np)
                # slight extra denial if opponent engines look strong
                return own + 0.55 * deny
            ranked = sorted(cards, key=lambda c: -draft_score(c))
            return [ranked[0]["name"]]
        # Preludes: behavior + meta prior
        if "prelude" in t and lo >= 1:
            n_pick = max(lo, min(hi, lo or 1))
            if n_pick == 2 and len(cards) >= 2:
                return self._prelude_pair([c["name"] for c in cards])
            ranked = sorted(cards, key=lambda c: -self._prelude_value(c["name"]))
            return [c["name"] for c in ranked[:n_pick]]
        return super().choose_cards(node, ctx)

    # ---- draft ----
    # Eric drafts toward a plan; the old score was "value if played now - 45% of cost + a fixed
    # deny list", which agreed with 2 of his 14 recorded picks (se176fbeb9241).
    def _draft_net(self, name, cost, st, value, wait=None):
        """What a card is worth if we buy it this round: its value once we can play it, minus the
        cost and the 3 M€ to buy it. None when it can never be played in time. With `wait` given,
        `value` is already the value at the time we can play it (knob dly)."""
        if wait is not None:
            if value is None:
                return None
            wcost = DRAFT["wait_cost"] * (4.0 if wait > 0 and knob("poor", POOR) and _mcprod(st.me) < 4 else 1.0)
            if self.nov6 and "alloy" not in ABL:
                cost -= _alloy_cover(name, cost, _free_alloys(st))
            return value - wcost * wait - cost * st.money_weight() - 3.0
        gap = _req_gap(name, st)
        if gap >= 99:
            return None  # a max requirement already passed
        G = st.gens_left
        wait = gap / DRAFT["req_per_gen"] if gap > 0 else 0.0
        if wait >= G - 0.3:
            return None
        wcost = DRAFT["wait_cost"]
        if wait > 0 and knob("poor", POOR) and _mcprod(st.me) < 4:
            wcost *= 4.0  # a broke engine needs cards it can play now (see POOR)
        v = value * max(0.0, 1.0 - DRAFT["wait_decay"] * wait / max(1.0, G)) - wcost * wait
        if self.nov6 and "alloy" not in ABL:
            cost -= _alloy_cover(name, cost, _free_alloys(st))
        return v - cost * st.money_weight() - 3.0

    @staticmethod
    def _soft(x):
        """Smooth max(0, x): a card we'd probably not buy keeps a little option value."""
        if x is None:
            return 0.0
        T = DRAFT["soft"]
        return T * math.log1p(math.exp(min(40.0, x / T)))

    def _tag_need_bonus(self, name, held, cv_of):
        """Tags that bring a card we hold closer to its tag requirement (a 5th science tag for Warp Drive)."""
        st = self.st
        tags = trg.card_tags(name)
        mine = st.me_p.get("tags") or st.me.get("tags") or {}
        bonus = 0.0
        for h, h_cost in held:
            for r in (all_cards().get(h) or {}).get("requirements") or []:
                if not isinstance(r, dict) or "tag" not in r or r.get("max"):
                    continue
                missing = int(r.get("count") or 1) - int(mine.get(r["tag"]) or 0)
                if missing > 0 and r["tag"] in tags:
                    bonus += DRAFT["need_share"] * max(0.0, cv_of(h) - h_cost * st.money_weight()) / missing
        return min(bonus, DRAFT["need_cap"])

    def _seat_state(self, color):
        """The table from another player's seat, public information only."""
        view = self.st.view
        p = next((p for p in view.get("players") or [] if p.get("color") == color), None)
        if p is None:
            return None
        v = dict(view)
        v["thisPlayer"], v["cardsInHand"], v["draftedCards"] = p, [], []
        try:
            s = State(v, getattr(self, "pace_hist", None) if self.k["plan"] else None,
                      getattr(self, "track_hist", None) if self.k["plan"] else None, self._rush())
            return self._flag(s)
        except Exception:
            return None

    @staticmethod
    def _pass_color(node):
        t = node.get("title")
        if isinstance(t, dict):
            for d in t.get("data") or []:
                if isinstance(d, dict) and d.get("type") == 2:
                    return d.get("value")
        return None

    def _draft_pick(self, cards, node):
        st = self.st
        cache = {}

        def cv_of(n):
            if n not in cache:
                cache[n] = self.cv(n)
            return cache[n]

        drafted = [(c["name"], c.get("calculatedCost", 0) or 0) for c in st.view.get("draftedCards") or []]
        hand = [(c["name"], c.get("calculatedCost", 0) or 0) for c in st.view.get("cardsInHand") or []]
        held = drafted + hand

        dly = bool(knob("dly", DLY)) and self.level >= 4

        def own(name, cost):
            fit = self._tag_need_bonus(name, held, cv_of)
            if dly:
                val, wait = self.later_cv(name)
                return self._soft(self._draft_net(name, cost, st, None if val is None else val + fit, wait))
            return self._soft(self._draft_net(name, cost, st, cv_of(name) + fit))

        # How many of this round's cards we'll buy: the rest only matter if they beat one of those
        try:
            k = max(1, int(round(eric.buy_count_target(st))))
        except Exception:
            k = 2
        cash = (st.me.get("megacredits") or 0) + _mcprod(st.me) + (st.me.get("terraformRating") or 20)
        k = max(1, min(k, int(cash // 8))) + int(knob("draft_k", 0))
        kept = sorted((own(n, c) for n, c in drafted), reverse=True)

        def top(vals):
            return sum(sorted(vals, reverse=True)[:k])

        base = top(kept)
        # What the next player would take from what we pass
        opp_st = self._seat_state(self._pass_color(node))
        opp = {}
        if opp_st is not None:
            for c in cards:
                n = c["name"]
                cost = (all_cards().get(n) or {}).get("cost", 0) or 0
                ov = card_value(n, opp_st, self.k["know"]) + tier.bonus(n, opp_st)
                opp[n] = self._soft(self._draft_net(n, cost, opp_st, ov))
        w_deny = DRAFT["deny"] / max(1, st.np - 1)

        def score(c):
            n = c["name"]
            mine = own(n, c.get("calculatedCost", 0) or 0)
            gain = top(kept + [mine]) - base
            deny = 0.0
            if opp:
                rest = [v for x, v in opp.items() if x != n]
                deny = max(0.0, max(opp.values()) - (max(rest) if rest else 0.0))
            return gain + w_deny * deny + 0.05 * mine

        return max(cards, key=score)["name"]

    def _buy(self, node):
        """Buy cards Eric-style: ~2–3/gen when we can *play* them soon; never warehouse unaffordables.
        Room is near-term play budget (few gens of MCp + partial TR), not full-game TR×gens."""
        st, me = self.st, self.st.me
        cards = [c for c in node["cards"] if not c.get("isDisabled")]
        lo, hi = node.get("min", 0), min(node.get("max", 1), len(cards))
        mw = st.money_weight()
        mcprod = _mcprod(me)
        near = _near_term_play_budget(st, 3.0)
        hand = st.view.get("cardsInHand", [])
        # Commit only for hand cards we can actually play soon (reqs met + cost in near budget)
        committed = 0.0
        for c in hand:
            cost = c.get("calculatedCost", 0) or 0
            if cost <= 0:
                continue
            if _reqs_ok(c["name"], st) and cost <= near and self.cv(c["name"]) > cost * mw * 0.35:
                committed += cost
        room = max(0.0, near - committed)
        if knob("buy_room", 0):
            room = near  # bench: don't hold back budget for cards already in hand
        # Also allow one stretch card up to ~1.5× near if income is healthy
        stretch = near * (1.5 if mcprod >= 6 else (1.15 if mcprod >= 3 else 1.0))
        if st.gens_left >= 6:
            thresh = -1.5
        elif st.gens_left >= 3.5:
            thresh = 0.0
        else:
            thresh = 2.0
        thresh += knob("buy_th", 0.0)
        hold = bool(knob("hold", HOLD)) and self.level >= 4
        cash0 = me.get("megacredits", 0) or 0
        rich = (bool(knob("latebuy", LATEBUY)) and self.level >= 4 and st.gens_left > 1.5
                and cash0 >= 40 and len(hand) <= 4)
        if rich:
            thresh = min(thresh, -3.0)
        scored = []
        free = _free_alloys(st) if self.nov6 and "alloy" not in ABL else {}
        poor = bool(knob("poor", POOR)) and self.level >= 4
        dly = bool(knob("dly", DLY)) and self.level >= 4
        for c in cards:
            cost = c.get("calculatedCost", all_cards().get(c["name"], {}).get("cost", 10)) or 0
            if dly:
                val, wait = self.later_cv(c["name"])
                if val is None:
                    continue  # can't be played before the end
                val -= DRAFT["wait_cost"] * wait
            else:
                val = self.cv(c["name"])
            net = val - (cost - _alloy_cover(c["name"], cost, dict(free))) * mw - 3
            # Income fixes when engine is thin (Eric builds MCp before warehousing VP)
            bd = behaviors().get(c["name"], {})
            prod = (bd.get("behavior") or {}).get("production") or {}
            mc_gain = prod.get("megacredits") or 0
            if mcprod < 4 and isinstance(mc_gain, (int, float)) and mc_gain > 0:
                net += 2.0 + 1.0 * mc_gain
            elif mcprod < 0 and meta.is_income_fix(c["name"]):
                net += 6
            # Don't buy cards whose requirements are far off
            gap = _req_gap(c["name"], st)
            if poor and mcprod < 4 and gap >= 1.5:
                # A thin engine can't wait: Host bought Floating Habs, Stratospheric Birds, Moon
                # Tether and Magnetic Shield at 1 M€ production and played them 5-8 gens later
                net -= 10 if gap >= 3 else 6
            elif dly:
                pass  # the wait is in the value already
            elif gap >= 4:
                net -= 8
            elif gap >= 2:
                net -= 3
            quick = isinstance(mc_gain, (int, float)) and mc_gain > 0
            if poor and not quick:
                quick = any(isinstance(prod.get(k), (int, float)) and prod.get(k) > 0 for k in ("steel", "titanium"))
            now = gap <= 0.05
            scored.append((net, cost, c["name"], mc_gain if isinstance(mc_gain, (int, float)) else 0, quick, now))
        scored.sort(reverse=True)
        out, cash = [], me.get("megacredits", 0) or 0
        # Eric target, but cap hard when broke / fat unaffordable hand
        try:
            target = int(round(eric.buy_count_target(st)))
        except Exception:
            target = 2
        unaffordable_hand = sum(1 for c in hand if (c.get("calculatedCost") or 0) > near)
        if poor and mcprod < 4:
            # Short of money: look harder for the cards that make it (Eric bought 2-4 a generation
            # at 2-4 M€ production in s147332b27dc; Host bought 1)
            good = sum(1 for s in scored if s[0] > thresh and (s[4] or s[5]))
            target = max(min(target, 3), min(3, good))
        elif mcprod < 3:
            target = min(target, 2 if any(s[3] > 0 for s in scored) else 1)
        if unaffordable_hand >= 5:
            target = min(target, 1)
        if cash < 6:
            target = min(target, 1)
        target += int(knob("buy_t", 0))
        if rich:
            target = max(target, hi)
        bar = thresh + float(knob("hold_bar", HOLD_BAR))
        pile = dict(free)
        # journal: why each offered card was or wasn't bought (runner writes it as "buy")
        dbg = self.last_buy = dict(target=target, thresh=round(thresh, 1), room=round(room, 1), cash=cash, cards=[])
        for net, cost, name, mcg, quick, now in scored:
            if len(out) >= hi or (len(out) + 1) * 3 > cash:
                dbg["cards"].append([name, round(net, 1), cost, "cash"])
                continue
            if len(out) >= target and not (hold and net > bar):
                dbg["cards"].append([name, round(net, 1), cost, "target"])
                continue
            trial = dict(pile)
            cost = cost - _alloy_cover(name, cost, trial) / ALLOY_W  # M€ still needed after steel/Ti
            # Thin engine (Eric builds income before warehouses): never buy above near-term
            # play budget except a modest income-fixer (Food Factory-class, not Io Mining).
            if poor and mcprod < 4:
                if quick:
                    # pays for itself, so stretch for it, but only as far as next generation's money:
                    # botGrok bought Io Mining Industries (39 M€) at 0 M€ production and sat on it
                    cap = _near_term_play_budget(st, 1.0) + 4
                elif now:
                    cap = room  # playable now: up to what we can spend soon
                else:
                    cap = min(room, max(8.0, near * 0.5))
            elif mcprod < 4:
                if mcg > 0 and cost <= min(near + 4, 16):
                    cap = cost  # allow this income fixer
                else:
                    cap = min(room, max(8.0, near * 0.5))
            else:
                cap = stretch if mcg > 0 else room
            if hold and net > bar:
                cap = max(cap, near)  # worth holding: any card three generations of money can pay for
            if net > thresh and cost <= max(cap, 0):
                out.append(name)
                room = max(0.0, room - cost)
                pile = trial
                dbg["cards"].append([name, round(net, 1), round(cost, 1), "BUY"])
            else:
                dbg["cards"].append([name, round(net, 1), round(cost, 1), "net" if net <= thresh else "cap %.0f" % cap])
        # Floor: long game with cash — one card if nothing else (avoid empty buys)
        moon_or_venus = bool((st.g.get("gameOptions") or {}).get("requiresMoonTrackCompletion")
                             or (st.g.get("gameOptions") or {}).get("requiresVenusTrackCompletion"))
        longish = st.gens_left >= 5 or (moon_or_venus and st.gens_left >= 3.5)
        if not out and longish and cash >= 6 and scored:
            for net, cost, name, mcg, _q, _n in scored:
                if net <= -4:
                    continue
                if mcprod < 4:
                    ok = (mcg > 0 and cost <= min(near + 4, 16)) or cost <= min(near * 0.55, 12)
                else:
                    ok = cost <= (stretch if mcg > 0 else near)
                if ok:
                    out.append(name); break
        if getattr(st, "moon_left", 0) > 0 and cash >= 9:
            for net, cost, name, mcg, _q, _n in scored:
                if name in out:
                    continue
                tags = (all_cards().get(name) or {}).get("tags") or []
                if "moon" in tags and net > thresh - 2 and len(out) < hi and (len(out) + 1) * 3 <= cash:
                    if cost <= stretch:
                        out.append(name); break
        for _, _, name, *_ in scored:
            if len(out) >= lo:
                break
            if name not in out:
                out.append(name)
        return out

    def _space_value2(self, sid, is_city):
        """City and greenery placement priced in end-game VP (knob city2).

        A city scores 1 VP per adjacent greenery, so an empty land space next to it is a future
        greenery, while an ocean (2 M€ once) or another city next to it is a slot lost for good.
        In s7abdf94583b2 the bots' cities scored 1.5-2.4 VP each against Eric's 3.2-3.6."""
        st = self.st
        adj, sp, me = st.adjacency(), st.spaces, st.my_color
        vp = max(3.5, st.vp_value())
        # chance an empty land space next to our city is a greenery by the end
        fill = max(0.2, min(0.8, 0.1 + 0.07 * st.gens_left))
        gift = 1.0 if st.np <= 2 else (0.6 if st.np == 3 else 0.3)
        s = sp.get(sid, {})
        v = sum(BONUS_V.get(b, 0.5) for b in s.get("bonus", []))
        for n in adj.get(sid, []):
            ns = sp.get(n, {})
            tt, col = ns.get("tileType"), ns.get("color")
            if tt == 1:
                v += 2.0  # placement bonus, paid once
            is_c = tt in CITY_TILES
            if is_city:
                if tt == 0:
                    v += vp
                elif tt is None and ns.get("spaceType") == "land":
                    shared = any((sp.get(m) or {}).get("tileType") in CITY_TILES
                                 and (sp.get(m) or {}).get("color") not in (None, me)
                                 for m in adj.get(n, []))
                    v += vp * fill * (0.6 if shared else 1.0)
                elif is_c and col == me:
                    v -= vp * fill  # takes a greenery slot from our own city
                elif is_c:
                    v -= 0.8
            else:
                if is_c and col == me:
                    v += vp
                elif is_c and col:
                    v -= vp * _gift_w(st, col, gift)
                elif tt == 0 and col == me:
                    v += 0.6
        return v

    def choose_space(self, node, ctx):
        """Placement with meta adjacency: own city↔greenery up, opp city greenery down hard."""
        t = text(node.get("title")).lower()
        adj = self.st.adjacency()
        sp = self.st.spaces
        me = self.st.my_color
        vals = []
        from . import moon as moon_mod
        if "excavat" in t or "identify" in t:
            from . import underworld as uw
            f = uw.space_value if "excavat" in t else uw.identify_space_value
            return node["spaces"][self.pick([f(self.st, sid) for sid in node["spaces"]])]
        msp = moon_mod.spaces(self.st)
        if msp and node.get("spaces") and all(sid in msp for sid in node["spaces"]):
            kind = moon_mod.kind_from_title(t)
            return node["spaces"][self.pick([moon_mod.space_value(self.st, sid, kind) for sid in node["spaces"]])]
        city2 = knob("city2", CITY2) and ("city" in t or "greenery" in t or "forest" in t)
        if city2:
            return node["spaces"][self.pick([self._space_value2(sid, "city" in t) for sid in node["spaces"]])]
        for sid in node["spaces"]:
            s = sp.get(sid, {})
            v = sum(BONUS_V.get(b, 0.5) for b in s.get("bonus", []))
            for n in adj.get(sid, []):
                ns = sp.get(n, {})
                tt, col = ns.get("tileType"), ns.get("color")
                if tt == 1:
                    v += 2.2  # ocean adjacency
                if "city" in t:
                    if tt == 0:  # greenery
                        v += 3.5 if col == me else 2.5  # any greenery scores for our city
                    if tt is None and ns.get("spaceType") == "land":
                        v += 0.5
                    if tt == 2 and col != me:
                        v -= 0.8  # crowding opponent cities is fine but no bonus
                elif "greenery" in t or "forest" in t:
                    if tt == 2 and col == me:
                        v += 4.0  # feed our city
                    elif tt == 0 and col == me:
                        v += 0.6
                    elif tt == 2 and col != me:
                        # Gift VP to opponent cities — severe in 2–3p (game 3 lesson)
                        v -= 4.0 if self.st.np <= 2 else (2.5 if self.st.np == 3 else 1.2)
                elif "ocean" in t:
                    if col and col != me:
                        v -= 0.4
            vals.append(v)
        return node["spaces"][self.pick(vals)]

    def _wgt_param_value(self, title_lower):
        """FAN_STRATEGY: WGT on lagging Mars track when rushing; avoid Venus unless required."""
        st = self.st
        opts = (st.g.get("gameOptions") or {})
        venus_req = bool(opts.get("requiresVenusTrackCompletion"))
        moon_req = bool(opts.get("requiresMoonTrackCompletion"))
        # Identify which parameter this option raises
        if "temp" in title_lower:
            param, left = "temperature", st.temp_left
        elif "oxygen" in title_lower or "o2" in title_lower:
            param, left = "oxygen", st.oxy_left
        elif "ocean" in title_lower:
            param, left = "oceans", st.ocean_left
        elif "venus" in title_lower:
            param, left = "venus", st.venus_left
        elif any(k in title_lower for k in ("moon", "habitat", "mining", "mine", "logistic", "road")):
            # WGT can raise a Moon rate (an unowned tile): no TR for anyone, it only moves the end
            # when the Moon must be completed. Was a flat half TR, so it outranked the Mars tracks.
            if getattr(st, "moon_left", 0) <= 0:
                return -5.0
            if not moon_req:
                return -3.0
            v = st.end_bias + 1.0
            if st.moon_left >= max(st.temp_left, st.oxy_left, st.ocean_left, 1):
                v += 3.0  # the Moon is what holds up the end
            return v
        else:
            return st.tr_value() * 0.5
        if left <= 0:
            return -5.0
        v = st.global_value(param)
        # Prefer the lagging Mars track (bottleneck for game end)
        mars_left = {"temperature": st.temp_left, "oxygen": st.oxy_left, "oceans": st.ocean_left}
        if param in mars_left:
            lag = max(mars_left.values()) if mars_left else 0
            if left >= lag:
                v += 3.0  # this is the bottleneck
            if st.end_bias > 0:
                v += 2.0  # we want the game shorter
            if st.end_bias < 0 and not moon_req:
                v -= 1.5  # stall: don't finish Mars for free
        if param == "venus":
            if not venus_req:
                v -= 4.0  # rushers should not WGT Venus
            else:
                v += 1.0 if left >= max(st.temp_left, st.oxy_left, st.ocean_left, 1) else 0
        return v
