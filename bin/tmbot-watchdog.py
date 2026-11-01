"""External watchdog: every 5s check ONE active seat (round-robin, ~0.2 req/s) via /api/player.
Restart the service if it is dead, or if any seat has had a real pending input for >30s.
Only one watchdog per TMBOT_HOME (flock on watchdog.lock when fcntl exists)."""
import json, os, subprocess, sys, time, urllib.request
try:
    import fcntl
except ImportError:  # Windows
    fcntl = None
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tmbot.client import parse_link
from tmbot.paths import HOME as _HOME_PATH, ensure_dirs
H = str(_HOME_PATH)
BIN = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(H, "tmbot.log")
ensure_dirs()

# Single-instance: second watchdog exits immediately when fcntl is available
_LOCK = open(os.path.join(H, "watchdog.lock"), "w")
if fcntl is not None:
    try:
        fcntl.flock(_LOCK, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit(0)
_LOCK.write(str(os.getpid()) + "\n"); _LOCK.flush()
with open(os.path.join(H, "watchdog.pid"), "w") as f:
    f.write(str(os.getpid()))


def say(m):
    with open(LOG, "a") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + "[watchdog] " + m + "\n")


def alive():
    try:
        os.kill(int(open(os.path.join(H, "tmbot.pid")).read()), 0); return True
    except Exception:
        return False


def _serve_pids():
    """PIDs of python -m tmbot serve belonging to this user (orphans included)."""
    try:
        out = subprocess.check_output(
            ["pgrep", "-u", str(os.getuid()), "-f", "python3 -m tmbot serve"], text=True)
        return [int(x) for x in out.split() if x.strip().isdigit()]
    except Exception:
        return []


def restart(why):
    say("RESTART service: " + why)
    pids = set(_serve_pids())
    try:
        pids.add(int(open(os.path.join(H, "tmbot.pid")).read()))
    except Exception:
        pass
    for pid in pids:
        try:
            os.kill(pid, 15)
        except Exception:
            pass
    time.sleep(3)
    for pid in list(pids):
        try:
            os.kill(pid, 9)
        except Exception:
            pass
    try:
        os.remove(os.path.join(H, "tmbot.pid"))
    except Exception:
        pass
    # wait briefly for serve.lock to clear (no-op wait on Windows without fcntl)
    for _ in range(20):
        try:
            lf = open(os.path.join(H, "serve.lock"), "w")
            if fcntl is not None:
                fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(lf, fcntl.LOCK_UN)
            lf.close()
            break
        except BlockingIOError:
            time.sleep(0.25)
    time.sleep(0.5)
    subprocess.run([os.path.join(BIN, "tmbot-start.sh")])

pending, i, hb = {}, 0, {}
last_restart = [0.0]
while True:
    try:
        seats = [s for s in json.load(open(os.path.join(H, "seats.json"))) if s.get("status") == "active"]
    except Exception:
        seats = []
    if seats and not alive():
        restart("service not running"); pending.clear()
    elif seats:
        s = seats[i % len(seats)]; i += 1
        base, pid = parse_link(s["link"])
        try:
            v = json.load(urllib.request.urlopen(f"{base}/api/player?id={pid}", timeout=20))
            wf = v.get("waitingFor")
            real = wf is not None and "change your selection" not in json.dumps(wf.get("title", ""))
            if not real and ((v.get("thisPlayer") or {}).get("timer") or {}).get("running") and v["game"].get("phase") != "end":
                real = True  # server's turn timer is running for this seat: treat as pending
            if time.time() - hb.get(pid, 0) > 60:
                hb[pid] = time.time()
                say(f"hb seat {pid[:8]} phase={v['game'].get('phase')} age={v['game'].get('gameAge')} wf={'yes' if wf else 'none'} timer_running={((v.get('thisPlayer') or {}).get('timer') or {}).get('running')}")
            key = (pid, v["game"].get("gameAge"))
            if real:
                first = pending.setdefault(key, time.time())
                if time.time() - first > 30 and time.time() - last_restart[0] > 180:
                    last_restart[0] = time.time()
                    restart(f"seat {pid[:8]} input pending {time.time() - first:.0f}s")
                    pending.clear()
            else:
                for k in [k for k in pending if k[0] == pid]:
                    pending.pop(k)
        except Exception as e:
            say(f"check failed: {e}")
    time.sleep(5)
