import json
"""Seat runners and the game supervisor. One thread per seat; seats/games are independent."""
import threading, time, traceback, random
from .client import TMClient, ApiError, parse_link
from .briefing import RulesBriefing
from .moves import build, Infeasible, text as move_text
from .evaluator import Brain
from .evaluator_v1 import Brain as BrainV1
from .evaluator_v2_premeta import Brain as BrainV2Old
from .evaluator_v2_grok import Brain as BrainV2Grok
from .evaluator_v2_nov1 import Brain as BrainV2Nov1


class BrainOldDraft(Brain):
    """Current engine with the pre-Nov-2 draft score (bench comparison only)."""
    old_draft = True


class BrainPreNov3(Brain):
    """Current engine without the Nov 3 fixes (bench comparison only)."""
    nov3_buy = nov3_draw = nov3_del = False


class BrainNov3BuyOnly(BrainPreNov3):
    nov3_buy = True


class BrainNov3DrawOnly(BrainPreNov3):
    nov3_draw = True


class BrainNov3DelOnly(BrainPreNov3):
    nov3_del = True


class BrainNov3All(Brain):
    nov3_buy = nov3_draw = nov3_del = True


class BrainPreNov6(Brain):
    """Current engine without the Nov 6 fixes (bench comparison only)."""
    nov6 = False
from . import archive as game_archive


def _pkg_brain():
    """Brain class from another copy of the bot, for benching one version against another:
    TMBOT_PKG=<folder>:<package>, e.g. a snapshot of C:/tm-bot-live/tmbot renamed tmbot_live."""
    import importlib, os, sys
    folder, _, name = os.environ["TMBOT_PKG"].rpartition(":")
    if folder not in sys.path:
        sys.path.insert(0, folder)
    return importlib.import_module(name + ".evaluator").Brain


def _journal_state(policy, view):
    """Snapshot logged with each decision so postmortems can check the bot's own estimates."""
    try:
        me = view.get("thisPlayer") or {}
        st = getattr(policy, "st", None)
        return {
            "gens_left": round(float(getattr(st, "gens_left", 0) or 0), 2),
            "mc": me.get("megaCredits", me.get("megacredits")),
            "mc_prod": me.get("megaCreditProduction", me.get("megacreditProduction")),
            "energy_prod": me.get("energyProduction"),
            "heat_prod": me.get("heatProduction"),
            "tr": me.get("terraformRating"),
            "hand": len(view.get("cardsInHand") or []),
            "tableau": len(me.get("tableau") or []),
        }
    except Exception:
        return {}


def _offered_cards(wf):
    """Card names offered in a card-selection prompt (draft, buy, initial cards), or None.
    initialCards nests one card prompt per part: {title: [names]}."""
    try:
        if wf.get("type") == "card":
            return [c.get("name") for c in wf.get("cards") or []]
        if wf.get("type") == "initialCards":
            return {str(move_text(o.get("title")))[:60]: [c.get("name") for c in o.get("cards") or []]
                    for o in wf.get("options") or [] if o.get("type") == "card"}
    except Exception:
        pass
    return None


_PUBLIC = ("color", "name", "megaCredits", "megacredits", "steel", "titanium", "plants", "energy", "heat",
           "megaCreditProduction", "megacreditProduction", "steelProduction", "titaniumProduction",
           "plantProduction", "energyProduction", "heatProduction", "terraformRating", "cardsInHandNbr",
           "tags", "coloniesCount", "fleetSize", "steelValue", "titaniumValue")


def _public_table(view):
    """Everyone's public state at this moment (what Eric could see too), plus the global tracks."""
    try:
        g = view.get("game") or {}
        mo = g.get("moon") or {}
        return {
            "globals": {"temperature": g.get("temperature"), "oxygen": g.get("oxygenLevel"),
                        "oceans": g.get("oceans"), "venus": g.get("venusScaleLevel"),
                        "moon": [mo.get("habitatRate"), mo.get("miningRate"), mo.get("logisticRate")]},
            "players": [dict({k: p.get(k) for k in _PUBLIC if k in p},
                             tableau=[(c.get("name"), c.get("resources") or 0) for c in p.get("tableau") or []])
                        for p in view.get("players") or []],
        }
    except Exception:
        return None


class GameSession:
    """Shared per game: the rules briefing (done once, before any seat moves)."""
    def __init__(self, game_id, say):
        self.game_id, self.say = game_id, say
        self.lock = threading.Lock()
        self.briefing = None

    def ensure_briefing(self, view):
        with self.lock:
            if self.briefing is None:
                b = RulesBriefing(view)
                self.briefing = b
                self.say(f"[game {self.game_id}] Rules briefing done: {b.summary()}")
            return self.briefing


class SeatRunner(threading.Thread):
    def __init__(self, link, level, supervisor, seed=None, max_retries=40, engine=None):
        super().__init__(daemon=True)
        self.engine = engine or "v2"  # v2 = situational rollout evaluator, v1 = old backup
        self.base, self.pid = parse_link(link)
        self.client = TMClient(self.base, self.pid)
        self.level, self.sup = level, supervisor
        self.rng = random.Random(seed)
        self.max_retries = max_retries
        self.moves = 0
        self.done = False
        self.error = None
        self.input_types = set()
        self.pending_since = None  # when the current unanswered input was first seen (self-monitor)
        self.stop = False

    def run(self):
        try:
            while True:
                try:
                    self._loop(); break
                except Exception as e:
                    if self.sup.stopping or getattr(self, 'stop', False): raise
                    import traceback as _tb
                    where = " | ".join(f"{f.name}:{f.lineno}" for f in _tb.extract_tb(e.__traceback__)[-4:])
                    self.sup.say(f"[seat {self.pid[:6]}] recovered from error, resuming in 5s: {e} at {where}")
                    time.sleep(5)
        except Exception as e:  # report, never crash the supervisor
            self.error = e
            self.sup.say(f"[seat {self.pid[:6]}] stopped on error: {e}\n{traceback.format_exc()}")
        finally:
            self.done = True

    def _loop(self):
        view = self.client.player()
        session = self.sup.session_for(view["game"].get("spectatorId") or self.base + "|" + view["game"].get("name", ""))
        briefing = session.ensure_briefing(view)  # BLOCKING: no move before the briefing is READY
        assert briefing.status == "READY"
        policy = {"v1": BrainV1, "v2old": BrainV2Old, "v2grok": BrainV2Grok, "v2nov1": BrainV2Nov1, "v2olddraft": BrainOldDraft, "v2prenov3": BrainPreNov3,
              "v2buy": BrainNov3BuyOnly, "v2draw": BrainNov3DrawOnly, "v2del": BrainNov3DelOnly, "v2nov3": BrainNov3All, "v2prenov6": BrainPreNov6}.get(self.engine.split("@")[0])
        if policy is None and self.engine.split("@")[0] == "pkg":
            policy = _pkg_brain()  # bench only: another checkout's engine (TMBOT_PKG)
        policy = (policy or Brain)(self.level, briefing, self.rng)
        if "@" in self.engine:  # bench knobs: "v2@growth=0.3;kp=1.2"
            policy.knobs = {k: float(x) for k, x in (kv.split("=") for kv in self.engine.split("@", 1)[1].split(";") if kv)}
        name = view.get("thisPlayer", {}).get("name", "?")
        idle = 0.2 if not self.client.public else 2.0
        while not self.sup.stopping and not self.stop:
            g = view["game"]
            if g.get("phase") == "end":
                self.final = view["thisPlayer"].get("victoryPointsBreakdown", {}).get("total")
                self.sup.say(f"[{name}] (level {self.level}) game over after {self.moves} moves, {self.final} VP.")
                try:
                    game_archive.archive_game_end(self.client, view, say=self.sup.say)
                except Exception as e:
                    self.sup.say(f"[{name}] archive failed: {e}\n{traceback.format_exc()}")
                return
            wf = view.get("waitingFor")
            if wf is not None and "change your selection" in str(wf.get("title", "")):
                # already picked this draft round; don't resubmit. /api/waitingfor may not
                # flag the next pick, so re-read the player view directly every ~2s.
                tm = (view.get("thisPlayer") or {}).get("timer") or {}
                if tm.get("running"):
                    self._draft_since = getattr(self, "_draft_since", None) or time.time()
                    if time.time() - self._draft_since > 10:
                        # server says we're the one being waited on: answer this prompt anyway (re-pick is legal)
                        self.sup.say(f"[seat {self.pid[:8]}] WATCHDOG: timer running with 'change selection' prompt; answering it")
                        self._draft_since = None
                        view = self._answer(view, wf, policy)
                        continue
                else:
                    self._draft_since = None
                time.sleep(2.0)
                view = self.client.player()
                continue
            if wf is None:
                r = self.client.waiting_for(g.get("gameAge", 0), g.get("undoCount", 0))
                if time.time() - getattr(self, "_last_full", 0) >= 5.0:
                    r = {"result": "REFRESH"}  # never trust waitingfor alone: full view every 5s
                if r.get("result") in ("GO", "REFRESH"):
                    self._last_full = time.time()
                    view = self.client.player()
                    # cross-check: the server's own turn timer says it's our turn but no input shown
                    tm = (view.get("thisPlayer") or {}).get("timer") or {}
                    if tm.get("running") and view.get("waitingFor") is None:
                        self._timer_since = getattr(self, "_timer_since", None) or time.time()
                        if time.time() - self._timer_since > 8:
                            self.sup.say(f"[seat {self.pid[:8]}] ANOMALY: our timer running {time.time() - self._timer_since:.0f}s with no waitingFor; re-reading")
                            time.sleep(1.0)
                            view = self.client.player()
                    else:
                        self._timer_since = None
                    if time.time() - getattr(self, "_last_hb", 0) > 60:
                        self._last_hb = time.time()
                        self.sup.say(f"[seat {self.pid[:8]}] idle hb: phase={view['game'].get('phase')} age={view['game'].get('gameAge')} wf={'yes' if view.get('waitingFor') else 'none'} timer_running={tm.get('running')}")
                    idle = 0.2 if not self.client.public else 2.0
                else:
                    time.sleep(idle)
                    idle = min(idle * 1.3, 2.5 if self.client.public else 0.5)
                continue
            t0 = time.time()
            self.pending_since = self.pending_since or t0
            try:
                self.sup.say(f"[seat {self.pid[:8]}] options: " + " | ".join(f"{i}:{str(o.get('title'))[:40]}" for i, o in enumerate(wf.get('options', []) or [])))
            except Exception:
                pass
            view = self._answer(view, wf, policy)
            self.pending_since = None
            dt = time.time() - t0
            self.sup.say(f"[seat {self.pid[:8]}] answered in {dt:.1f}s (since detected)" + (" WATCHDOG: >30s" if dt > 30 else ""))

    def _collect_types(self, node):
        self.input_types.add(node["type"])
        for o in node.get("options", []) or []:
            self._collect_types(o)

    def _answer(self, view, wf, policy):
        self._collect_types(wf)
        policy.observe(view)
        ctx = {"me": view["thisPlayer"], "view": view, "root": wf, "ban_top": set()}
        fails = {}
        last = None
        from .moves import RandomPolicy
        _t_start = time.time()
        for attempt in range(self.max_retries):
            policy.retry = attempt
            # Last resort: any legal-looking answer. Was also "after 4 s", but every submit waits ~5 s
            # to be polite, so one rejected move made the next try random: Host's whole gen 7 in
            # s7abdf94583b2 (passed with 21 M€ and 14 cards). The bot retries with the rejected choice
            # banned; random only after many failures or a minute of trying.
            if attempt >= self.max_retries // 2 or time.time() - _t_start > 60.0:
                policy_used = RandomPolicy(self.rng)
            else:
                policy_used = policy
            ctx.pop("last_card", None)
            try:
                resp = build(wf, policy_used, ctx)
            except Infeasible as e:
                last = e
                continue
            try:
                newview = self.client.submit(resp, view.get("runId"), view.get("requestId"))
                self.moves += 1
                self.sup.say(f"[seat {self.pid[:8]}] move {self.moves} gen {view['game'].get('generation')}: {str(wf.get('title'))[:80]} -> {json.dumps(resp)[:200]}")
                try:
                    g = view.get("game") or {}
                    gid = g.get("id") or g.get("spectatorId") or self.pid
                    seat_name = (view.get("thisPlayer") or {}).get("name") or self.pid[:8]
                    top_vals = []
                    try:
                        if hasattr(policy_used, "option_value") and (wf.get("options") or wf.get("type") == "or"):
                            opts = wf.get("options") or []
                            for i, o in enumerate(opts[:12]):
                                top_vals.append({"i": i, "title": str(move_text(o.get("title")))[:80],
                                                 "v": round(float(policy_used.option_value(o, ctx)), 3)})
                    except Exception:
                        top_vals = []
                    rec = {
                        "move": self.moves,
                        "generation": g.get("generation"),
                        "phase": g.get("phase"),
                        "prompt": str(wf.get("title"))[:120],
                        "response": resp,
                        "top_options": top_vals,
                        "level": self.level,
                        "state": _journal_state(policy_used, view),
                    }
                    # Card choices: what was offered, and everyone's public state. With both other
                    # seats being bots, the packs before and after Eric's pick show exactly what he
                    # drafted from what (tmbot/eric_replay.py learns from it).
                    offered = _offered_cards(wf)
                    if offered:
                        rec["offered"] = offered
                        rec["table"] = _public_table(view)
                    if getattr(policy_used, "last_buy", None):
                        rec["buy"] = policy_used.last_buy  # per-card net value and why it wasn't bought
                        policy_used.last_buy = None
                    game_archive.append_decision(gid, seat_name, rec)
                except Exception:
                    pass
                policy.retry = 0
                return newview
            except ApiError as e:
                last = e
                self.sup.say(f"[seat {self.pid[:8]}] rejected (try {attempt + 1}, "
                             f"{type(policy_used).__name__}): {json.dumps(resp)[:160]} -> {str(e)[:200]}")
                # server rejected this card/project for this input: never offer it again this turn
                if resp.get("type") == "or":
                    fails[resp["index"]] = fails.get(resp["index"], 0) + 1
                    if fails[resp["index"]] >= 2 or e.status not in (500, 502, 503, 429):
                        ctx["ban_top"].add(resp["index"])  # a plain rejection won't pass on a retry
                if ctx.get("last_card"):
                    ctx["banned"].add(ctx.pop("last_card"))
                if e.status in (500, 502, 503, 429):
                    time.sleep(3)
                if "out of date" in e.body or "restarted" in e.body:
                    return self.client.player()
        raise RuntimeError(f"no accepted response after {self.max_retries} tries: {last}")


class Supervisor:
    def __init__(self, say=print):
        self.say = say
        self.sessions, self.seats = {}, []
        self.lock = threading.Lock()
        self.stopping = False

    def session_for(self, game_id):
        with self.lock:
            return self.sessions.setdefault(game_id, GameSession(game_id, self.say))

    def add_seat(self, link, level, seed=None, engine=None):
        s = SeatRunner(link, level, self, seed, engine=engine)
        self.seats.append(s)
        s.start()
        return s

    def wait(self, timeout=None):
        t0 = time.time()
        while any(not s.done for s in self.seats):
            if any(s.error for s in self.seats):
                self.stopping = True
                return False
            if timeout and time.time() - t0 > timeout:
                return False
            time.sleep(0.5)
        return True
