"""TMBot cloud web UI: password-protected page to add/stop seats, see status and log tail.
Runs the tmbot service loop in-process. Stdlib only.
Env: TMBOT_PASSWORD (required), TMBOT_PORT (default 8080), TMBOT_HOME."""
import base64, hmac, html, json, os, sys, threading, time, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tmbot import service

PW = os.environ.get("TMBOT_PASSWORD") or sys.exit("set TMBOT_PASSWORD")
PORT = int(os.environ.get("TMBOT_PORT", "8080"))

def tail(path, n=60):
    try:
        with open(path, "rb") as f:
            f.seek(0, 2); f.seek(max(0, f.tell() - 20000))
            return b"\n".join(f.read().splitlines()[-n:]).decode("utf-8", "replace")
    except FileNotFoundError:
        return "(no log yet)"

PAGE = """<!doctype html><meta name=viewport content="width=device-width"><title>TMBot</title>
<meta http-equiv=refresh content=20><style>body{font-family:sans-serif;max-width:900px;margin:auto;padding:1em}
td,th{padding:4px 8px;border-bottom:1px solid #ccc}pre{background:#111;color:#0f0;padding:8px;overflow:auto;font-size:12px}</style>
<h2>TMBot seats</h2><form method=post action=/add><input name=link size=60 placeholder="https://terraforming-mars.herokuapp.com/player?id=p...">
level <select name=level>%s</select> <button>Add / start seat</button></form>%s
<table><tr><th>Player link</th><th>Level</th><th>Status</th><th></th></tr>%s</table>
<h3>Log (last 60 lines, refreshes every 20s)</h3><pre>%s</pre>"""

class H(BaseHTTPRequestHandler):
    def auth(self):
        a = self.headers.get("Authorization", "")
        try:
            ok = a.startswith("Basic ") and hmac.compare_digest(
                base64.b64decode(a[6:]).decode().split(":", 1)[1], PW)
        except Exception:
            ok = False
        if not ok:
            self.send_response(401); self.send_header("WWW-Authenticate", 'Basic realm="TMBot"'); self.end_headers()
        return ok
    def page(self, msg=""):
        rows = "".join(
            f"<tr><td>{html.escape(s['link'])}</td><td>{s['level']}</td><td>{html.escape(s['status'])} {html.escape(s.get('note',''))}</td>"
            f"<td><form method=post action=/{'stop' if s['status']=='active' else 'del'}><input type=hidden name=link value=\"{html.escape(s['link'])}\">"
            f"<button>{'Stop' if s['status']=='active' else 'Remove'}</button></form></td></tr>" for s in service._load())
        opts = "".join(f"<option{' selected' if i==6 else ''}>{i}</option>" for i in range(1, 7))
        body = (PAGE % (opts, f"<p><b>{html.escape(msg)}</b></p>" if msg else "", rows, html.escape(tail(service.LOG)))).encode()
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path == "/healthz":
            self.send_response(200); self.end_headers(); self.wfile.write(b"ok"); return
        if self.auth(): self.page()
    def do_POST(self):
        if not self.auth(): return
        n = int(self.headers.get("Content-Length", 0) or 0)
        f = {k: v[0] for k, v in urllib.parse.parse_qs(self.rfile.read(n).decode()).items()}
        link = f.get("link", "").strip()
        try:
            if self.path == "/add":
                service.add_seat(link, int(f.get("level", 6))); msg = "Seat added at level %s" % f.get("level", 6)
            elif self.path == "/stop":
                service.mark(link, "stopped"); msg = "Seat stopped"
            elif self.path == "/del":
                service.remove_seat(link); msg = "Seat removed"
            else: msg = "?"
        except Exception as e:
            msg = f"Error: {e}"
        self.page(msg)
    def log_message(self, *a): pass

if __name__ == "__main__":
    threading.Thread(target=service.serve, daemon=True).start()
    print(f"TMBot web UI on :{PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
