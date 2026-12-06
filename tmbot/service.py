"""Phase 4: background service with resume. The seat list lives in a JSON file; the server holds the
game state, so after any restart each runner simply re-reads its seat and continues.

Windows-safe: fcntl is optional (no-op lock when missing). Paths via pathlib / tmbot.paths.
"""
import json, os, time, threading
from pathlib import Path
from .client import parse_link
from .runner import Supervisor
from .paths import HOME, ensure_dirs

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None

SEATS = HOME / "seats.json"
LOG = HOME / "tmbot.log"
PID = HOME / "tmbot.pid"


def _load():
    if not SEATS.exists():
        return []
    with SEATS.open(encoding="utf-8") as f:
        return json.load(f)


def _save(seats):
    ensure_dirs()
    tmp = Path(str(SEATS) + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(seats, f, indent=1)
    os.replace(tmp, SEATS)


def _locked(fn):
    ensure_dirs()
    with (HOME / ".lock").open("w") as lk:
        if fcntl is not None:
            fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            return fn()
        finally:
            if fcntl is not None:
                fcntl.flock(lk, fcntl.LOCK_UN)


def add_seat(link, level, knobs=None):
    parse_link(link)  # validates it is a player link Eric gave us
    if level not in range(1, 7):
        raise ValueError("level must be 1-6 (ask Eric)")
    def f():
        seats = _load()
        for s in seats:
            if s["link"] == link:
                s.update(level=level, status="active")
                if knobs is not None:
                    s["knobs"] = knobs
                break
        else:
            seats.append(dict(link=link, level=level, status="active", added=time.strftime("%Y-%m-%d %H:%M")))
            if knobs:
                seats[-1]["knobs"] = knobs
        _save(seats)
    _locked(f)


def remove_seat(link):
    """Stop a seat. It stays in seats.json marked 'removed': the service only stops seats it can still
    see (deleting the entry left the bots playing a game Eric had abandoned, Nov 2)."""
    mark(link, "removed", "removed by user")


def mark(link, status, note=None):
    def f():
        seats = _load()
        for s in seats:
            if s["link"] == link:
                s["status"] = status
                if note:
                    s["note"] = note
        _save(seats)
    _locked(f)


_SERVE_LOCK = None  # kept open so the flock lives for the process lifetime


def serve(poll=2.0):
    """Run the background seat service. Only one instance may run per TMBOT_HOME when fcntl exists."""
    global _SERVE_LOCK
    ensure_dirs()
    lock_path = HOME / "serve.lock"
    _SERVE_LOCK = lock_path.open("w")
    if fcntl is not None:
        try:
            fcntl.flock(_SERVE_LOCK, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("tmbot serve already running (serve.lock held); exiting", flush=True)
            return
    else:
        # Windows: flock unavailable — warn once; user should keep a single serve window
        print("tmbot serve: fcntl unavailable (Windows); run only one serve window", flush=True)
    _SERVE_LOCK.write(str(os.getpid()) + "\n")
    _SERVE_LOCK.flush()
    with PID.open("w", encoding="utf-8") as f:
        f.write(str(os.getpid()))
    logf = LOG.open("a", buffering=1, encoding="utf-8")
    say = lambda m: logf.write(time.strftime("%Y-%m-%d %H:%M:%S ") + m + "\n")
    sup = Supervisor(say=say)
    running = {}
    say("service started; resuming active seats")
    while True:
        for s in _load():
            link = s["link"]
            r = running.get(link)
            if s["status"] == "active" and (r is None or (r.done and r.error is not None)):
                if r is not None:
                    say(f"restarting seat after error: {r.error}")
                    time.sleep(10)
                running[link] = sup.add_seat(link, s["level"], engine=("v2@" + s["knobs"]) if s.get("knobs") else None)
                say(f"seat {parse_link(link)[1][:8]} running at level {s['level']}")
            if r is not None and r.done and r.error is None and s["status"] == "active":
                mark(link, "finished", f"final VP {getattr(r, 'final', None)}")
            # self-monitor: an input pending >15s means the seat thread is stuck; replace it
            if s["status"] == "active" and r is not None and not r.done and r.pending_since \
                    and time.time() - r.pending_since > 15:
                say(f"WATCHDOG seat {parse_link(link)[1][:8]} input pending {time.time() - r.pending_since:.0f}s; replacing seat thread")
                r.stop = True
                running[link] = sup.add_seat(link, s["level"], engine=("v2@" + s["knobs"]) if s.get("knobs") else None)
            if s["status"] != "active" and r is not None and not r.done:
                r.stop = True
        listed = {s["link"] for s in _load()}
        for link, r in list(running.items()):
            if link not in listed and not r.done:
                r.stop = True  # deleted from seats.json by hand
        time.sleep(poll)
