"""TMBot for Windows: double-click GUI around the tmbot engine (no AI, no paid services).
Never creates games, never undoes; each seat plays independently."""
import os, sys, json, time, threading, queue, re, ctypes

APPDIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~/.tmbot"), "TMBot")
os.makedirs(APPDIR, exist_ok=True)
os.environ.setdefault("TMBOT_HOME", APPDIR)  # must be set before importing tmbot.client (request trace path)
if getattr(sys, "frozen", False):
    sys.path.insert(0, getattr(sys, "_MEIPASS", os.path.dirname(sys.executable)))
else:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tmbot.client import parse_link  # noqa: E402
from tmbot.runner import Supervisor  # noqa: E402

PUBLIC = "https://terraforming-mars.herokuapp.com"
SEATS_FILE = os.path.join(APPDIR, "seats.json")
LOG_FILE = os.path.join(APPDIR, "tmbot.log")
NAMES = {1: "Beginner", 2: "Casual", 3: "Solid", 4: "Strong", 5: "Expert", 6: "Stomp"}
PENDING_REPLACE = 15   # in-seat watchdog: input pending >15s -> replace seat thread
HARD_RESTART = 30      # outer watchdog: still stuck / thread died >30s -> full restart


def normalize_link(text):
    t = text.strip()
    if not t:
        raise ValueError("empty link")
    if "://" not in t:
        if re.fullmatch(r"p[0-9a-zA-Z]+", t):
            t = f"{PUBLIC}/player?id={t}"
        else:
            raise ValueError(f"not a player link or id: {text}")
    parse_link(t)  # validates
    return t


# ---------- keep Windows awake ----------
ES_CONTINUOUS, ES_SYSTEM_REQUIRED, ES_AWAYMODE_REQUIRED = 0x80000000, 0x00000001, 0x00000040

def keep_awake(on):
    try:
        k = ctypes.windll.kernel32
    except AttributeError:
        return False  # not Windows
    flags = ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if on else 0)
    return bool(k.SetThreadExecutionState(flags))


class Seat:
    """One seat entry; owns at most one live SeatRunner at a time."""
    def __init__(self, link, level):
        self.link, self.level = link, level
        self.pid = parse_link(link)[1]
        self.runner, self.sup = None, None
        self.status, self.last_move = "stopped", ""
        self.want_running = False
        self.stuck_since = None
        self.dead_since = None


class Controller:
    """GUI-independent logic (tested headless)."""
    def __init__(self, log=print):
        self._log = log
        self.seats = []
        self.lock = threading.Lock()
        self.logf = open(LOG_FILE, "a", buffering=1, encoding="utf-8")
        self._mon = threading.Thread(target=self._monitor, daemon=True)
        self._mon_stop = False
        self._mon.start()

    def say(self, msg):
        line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
        try:
            self.logf.write(line + "\n")
        except Exception:
            pass
        m = re.search(r"\[seat (p\w+)\] move \d+ gen (\d+): (.*)", msg)
        if m:
            for s in self.seats:
                if s.pid.startswith(m.group(1)):
                    s.last_move = f"gen {m.group(2)}: {m.group(3)[:70]}"
        self._log(line)

    # persistence
    def save(self):
        with open(SEATS_FILE, "w") as f:
            json.dump([{"link": s.link, "level": s.level, "active": s.want_running} for s in self.seats], f, indent=1)

    def load(self):
        try:
            with open(SEATS_FILE) as f:
                return json.load(f)
        except Exception:
            return []

    def add(self, text, level=6):
        link = normalize_link(text)
        if any(s.link == link for s in self.seats):
            raise ValueError("seat already listed")
        s = Seat(link, int(level))
        self.seats.append(s); self.save()
        return s

    def remove(self, seat):
        self.stop(seat)
        if seat in self.seats:
            self.seats.remove(seat)
        self.save()

    def _spawn(self, seat):
        if seat.sup is None:
            seat.sup = Supervisor(say=self.say)  # one supervisor per seat: seats are fully independent
        seat.sup.stopping = False
        seat.runner = seat.sup.add_seat(seat.link, seat.level)
        seat.stuck_since = seat.dead_since = None

    def start(self, seat):
        with self.lock:
            if seat.runner and not seat.runner.done:
                return
            seat.want_running = True
            seat.status = "starting"
            self._spawn(seat)
            self.say(f"seat {seat.pid[:8]} started at level {seat.level} ({NAMES[seat.level]})")
        self.save(); self._awake()

    def stop(self, seat):
        with self.lock:
            seat.want_running = False
            if seat.runner:
                seat.runner.stop = True
            if seat.sup:
                seat.sup.stopping = True
            seat.status = "stopped"
        self.save(); self._awake()

    def stop_all(self):
        for s in list(self.seats):
            self.stop(s)

    def _awake(self):
        keep_awake(any(s.want_running for s in self.seats))

    def _monitor(self):
        while not self._mon_stop:
            now = time.time()
            for s in list(self.seats):
                r = s.runner
                if not s.want_running or r is None:
                    continue
                with self.lock:
                    if r.done:
                        if r.error is None and getattr(r, "final", None) is not None:
                            s.status = f"game over ({r.final} VP)"; s.want_running = False
                            self.save(); self._awake(); continue
                        if r.error is None and (r.stop or s.sup.stopping):
                            continue
                        s.dead_since = s.dead_since or now
                        s.status = "error, restarting"
                        if now - s.dead_since > 10:
                            self.say(f"WATCHDOG seat {s.pid[:8]} thread ended ({r.error}); restarting")
                            self._spawn(s)
                        continue
                    if r.pending_since:
                        s.status = "thinking"
                        age = now - r.pending_since
                        if age > PENDING_REPLACE and s.stuck_since is None:
                            self.say(f"WATCHDOG seat {s.pid[:8]} input pending {age:.0f}s; replacing seat thread")
                            r.stop = True; s.sup.stopping = False
                            s.runner = s.sup.add_seat(s.link, s.level)
                            s.stuck_since = now
                        elif s.stuck_since and now - s.stuck_since > HARD_RESTART - PENDING_REPLACE:
                            self.say(f"WATCHDOG seat {s.pid[:8]} still stuck after {HARD_RESTART}s; full restart")
                            r.stop = True; s.sup.stopping = True; s.sup = None
                            self._spawn(s)
                    else:
                        s.stuck_since = None
                        s.status = "waiting"
            # re-assert keep-awake periodically
            if int(now) % 60 < 1:
                self._awake()
            time.sleep(1.0)


def run_gui():
    import tkinter as tk
    from tkinter import ttk, messagebox, scrolledtext
    q = queue.Queue()
    ctl = Controller(log=q.put)
    root = tk.Tk(); root.title("TMBot - Terraforming Mars seats"); root.geometry("980x620")
    top = ttk.Frame(root, padding=6); top.pack(fill="x")
    ttk.Label(top, text="Player link or id:").pack(side="left")
    ent = ttk.Entry(top, width=70); ent.pack(side="left", padx=4)
    lvl = ttk.Combobox(top, values=[str(i) for i in range(1, 7)], width=3, state="readonly"); lvl.set("6"); lvl.pack(side="left")
    rows = ttk.Frame(root, padding=6); rows.pack(fill="x")
    widgets = {}

    def add_row(seat):
        f = ttk.Frame(rows); f.pack(fill="x", pady=2)
        ttk.Label(f, text=seat.pid, width=16).pack(side="left")
        lv = ttk.Combobox(f, values=[str(i) for i in range(1, 7)], width=3, state="readonly"); lv.set(str(seat.level)); lv.pack(side="left")
        def setlv(_e=None):
            seat.level = int(lv.get()); ctl.save()
            if seat.runner and not seat.runner.done:
                ctl.say(f"seat {seat.pid[:8]} level -> {seat.level}; restarting seat"); ctl.stop(seat); ctl.start(seat)
        lv.bind("<<ComboboxSelected>>", setlv)
        st = ttk.Label(f, text="stopped", width=22); st.pack(side="left", padx=4)
        mv = ttk.Label(f, text="", width=60); mv.pack(side="left")
        ttk.Button(f, text="Start", command=lambda: ctl.start(seat)).pack(side="left")
        ttk.Button(f, text="Stop", command=lambda: ctl.stop(seat)).pack(side="left")
        def rm():
            ctl.remove(seat); f.destroy(); widgets.pop(id(seat), None)
        ttk.Button(f, text="Remove", command=rm).pack(side="left")
        widgets[id(seat)] = (seat, st, mv)

    def on_add():
        try:
            add_row(ctl.add(ent.get(), int(lvl.get()))); ent.delete(0, "end")
        except Exception as e:
            messagebox.showerror("TMBot", str(e))
    ttk.Button(top, text="Add seat", command=on_add).pack(side="left", padx=4)
    ttk.Button(top, text="Stop All", command=ctl.stop_all).pack(side="right")
    log = scrolledtext.ScrolledText(root, height=20, state="disabled", font=("Consolas", 9)); log.pack(fill="both", expand=True, padx=6, pady=6)
    ttk.Label(root, text=f"Data & logs: {APPDIR}   |   PC kept awake while any seat runs", padding=4).pack(fill="x")

    for d in ctl.load():
        try:
            s = ctl.add(d["link"], d.get("level", 6)); add_row(s)
            if d.get("active"):
                ctl.start(s)
        except Exception as e:
            q.put(f"skipped saved seat: {e}")

    def tick():
        n = 0
        while not q.empty() and n < 200:
            line = q.get(); n += 1
            log.configure(state="normal"); log.insert("end", line + "\n")
            if int(log.index("end-1c").split(".")[0]) > 3000:
                log.delete("1.0", "500.0")
            log.see("end"); log.configure(state="disabled")
        for seat, st, mv in widgets.values():
            st.configure(text=seat.status); mv.configure(text=seat.last_move)
        root.after(500, tick)
    tick()
    def on_close():
        # remember which seats were running so next launch resumes them
        ctl.save(); keep_awake(False); root.destroy(); os._exit(0)
    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()


def selftest(links):
    """Headless capability test (local test server only): TMBot.exe --selftest LINK..."""
    out = open(os.path.join(APPDIR, "selftest.txt"), "w", buffering=1)
    c = Controller(log=lambda l: out.write(l + "\n"))
    seats = [c.add(l, 6) for l in links]
    for s in seats: c.start(s)
    t0 = time.time()
    while time.time() - t0 < 600 and not all(s.status.startswith("game over") for s in seats):
        time.sleep(1)
    out.write("RESULT " + " | ".join(s.status for s in seats) + f" in {time.time()-t0:.0f}s\n")
    c.stop_all(); os._exit(0)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--selftest":
        selftest(sys.argv[2:])
    else:
        run_gui()
