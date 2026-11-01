"""Polite JSON client for the Terraforming Mars server API (same endpoints the web UI uses)."""
import json, threading, time, urllib.request, urllib.error
from urllib.parse import urlparse, parse_qs, urlencode

PUBLIC_HOST = "terraforming-mars.herokuapp.com"


class ApiError(Exception):
    def __init__(self, status, body):
        super().__init__(f"HTTP {status}: {body[:300]}")
        self.status, self.body = status, body


class Throttle:
    """Global token gate: at most one request per `min_interval` seconds per base URL."""
    def __init__(self, min_interval):
        self.min_interval, self.lock, self.last = min_interval, threading.Lock(), 0.0

    def wait(self):
        with self.lock:
            delay = self.last + self.min_interval - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            self.last = time.monotonic()


_throttles = {}
import os as _os
_TRACE = _os.path.join(_os.environ.get("TMBOT_HOME", _os.path.expanduser("~/.local/share/tmbot")), "requests.trace")


def _trace(pid, path, t0, txt):
    """One line per request: time, seat, endpoint, latency, and what the server said (wf/timer/age/result)."""
    try:
        info = ""
        if path == "api/player" and txt.startswith("{"):
            v = json.loads(txt)
            info = f"age={v['game'].get('gameAge')} phase={v['game'].get('phase')} wf={'yes' if v.get('waitingFor') else 'none'} timer={((v.get('thisPlayer') or {}).get('timer') or {}).get('running')}"
        elif path == "api/waitingfor":
            info = txt[:80]
        with open(_TRACE, "a") as f:
            f.write(f"{time.strftime('%H:%M:%S')} {str(pid)[:8]} {path} {time.time() - t0:.2f}s {info}\n")
    except Exception:
        pass


def parse_link(link):
    """'https://host/player?id=pXXX' -> (base_url, player_id)."""
    u = urlparse(link.strip())
    pid = parse_qs(u.query).get("id", [None])[0]
    if not pid or not pid.startswith("p"):
        raise ValueError(f"not a player link: {link}")
    return f"{u.scheme}://{u.netloc}", pid


class TMClient:
    def __init__(self, base_url, player_id=None, min_interval=None, timeout=30):
        self.base = base_url.rstrip("/")
        self.pid = player_id
        public = PUBLIC_HOST in self.base
        if min_interval is None:
            min_interval = 1.25 if public else 0.0  # be gentle with the donated Heroku dyno
        self.throttle = _throttles.setdefault(self.base, Throttle(min_interval))
        self.timeout = timeout
        self.public = public

    def _req(self, method, path, params=None, body=None):
        delay = 2.0
        for attempt in range(8):
            try:
                return self._req1(method, path, params, body)
            except ApiError as e:
                if e.status < 500 and e.status != 429 or attempt == 7:
                    raise
            except (OSError, ConnectionError, __import__("http.client").client.HTTPException):
                if attempt == 7:
                    raise
            time.sleep(delay); delay = min(delay * 1.7, 20)

    def _req1(self, method, path, params=None, body=None):
        self.throttle.wait()
        url = f"{self.base}/{path}" + (("?" + urlencode(params)) if params else "")
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "User-Agent": "tm-bot/0.1 (private family bot; polite polling)",
            "Content-Type": "application/json"})
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                txt = r.read().decode()
            _trace(self.pid, path, t0, txt)
        except urllib.error.HTTPError as e:
            raise ApiError(e.code, e.read().decode(errors="replace"))
        try:
            return json.loads(txt)
        except json.JSONDecodeError:
            return txt

    # --- seat endpoints ---
    def player(self):
        return self._req("GET", "api/player", {"id": self.pid})

    def waiting_for(self, game_age, undo_count):
        return self._req("GET", "api/waitingfor", {"id": self.pid, "gameAge": game_age, "undoCount": undo_count})

    def submit(self, response, run_id=None, request_id=None):
        body = dict(response)
        if run_id is not None:
            body["runId"] = run_id
        if request_id is not None:
            body["requestId"] = request_id
        return self._req("POST", "player/input", {"id": self.pid}, body)

    def logs(self, generation=None):
        p = {"id": self.pid}
        if generation is not None:
            p["generation"] = generation
        return self._req("GET", "api/game/logs", p)

    # --- local test server only ---
    def create_game(self, config):
        if self.public:
            raise RuntimeError("Refusing to create games on the public server.")
        return self._req("POST", "api/creategame", None, config)
