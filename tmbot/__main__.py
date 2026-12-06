"""tm-bot command line.

  python3 -m tmbot add LINK --level N     queue a seat (Eric's link) for the background service
  python3 -m tmbot serve                  run the service (resumes all active seats after a restart)
  python3 -m tmbot status                 list seats
  python3 -m tmbot remove LINK            stop playing a seat
  python3 -m tmbot play LINK... [--level N]   foreground play; asks the level if not given

Never creates games, never undoes, never touches anything except links given to it."""
import argparse, json, sys, time
from .client import parse_link
from . import service

NAMES = {1: "Beginner", 2: "Casual", 3: "Solid", 4: "Strong", 5: "Expert", 6: "This AI is going to stomp you"}


def ask_level(link):
    pid = parse_link(link)[1]
    while True:
        print(f"Difficulty for seat {pid[:8]}? " + ", ".join(f"{k}={v}" for k, v in NAMES.items()), flush=True)
        ans = sys.stdin.readline().strip()
        if ans.isdigit() and 1 <= int(ans) <= 6:
            return int(ans)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("link"); a.add_argument("--level", type=int, required=True)
    a.add_argument("--knobs", help="trial setting for this seat, e.g. gfl=1")
    sub.add_parser("serve"); sub.add_parser("status")
    r = sub.add_parser("remove"); r.add_argument("link")
    p = sub.add_parser("play"); p.add_argument("links", nargs="+"); p.add_argument("--level", type=int)
    x = ap.parse_args()
    if x.cmd == "add":
        service.add_seat(x.link, x.level, x.knobs); print(f"queued at level {x.level} ({NAMES[x.level]})")
    elif x.cmd == "serve":
        service.serve()
    elif x.cmd == "status":
        print(json.dumps(service._load(), indent=1))
    elif x.cmd == "remove":
        service.remove_seat(x.link); print("removed")
    elif x.cmd == "play":
        from .runner import Supervisor
        sup = Supervisor(say=lambda m: print(time.strftime("%H:%M:%S"), m, flush=True))
        for link in x.links:
            lv = x.level or ask_level(link)
            print(f"Seat {parse_link(link)[1][:8]} -> level {lv} ({NAMES[lv]})", flush=True)
            sup.add_seat(link, lv)
        sup.wait()


if __name__ == "__main__":
    main()
