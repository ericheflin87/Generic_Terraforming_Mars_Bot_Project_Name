"""Before/after benchmark on the LOCAL server, using Eric's real game settings.

Runs N games, each seat on a given engine, and reports the numbers the postmortems care about,
not just who won bot-vs-bot:
    final VP, M€ production at gen 5 / 10 / end, cards bought / played / sold,
    cards sold in gen 1, Power Plant SPs, milestones claimed.

Usage (local server must be running on 127.0.0.1:8765, see bin/tmsrc-start.ps1):
    python tests/bench.py 10 "6,6g,6g"        # new engine vs two copies of Grok's last engine
    python tests/bench.py 10 "6,6,6"          # self-play, new engine only
Tags: 6 = current engine, 6d = current engine with the old draft score, 6r = current engine without the Nov 6 fixes (game-length Moon catch-up, steel/Ti in buy prices), 6q = current engine without the Nov 3 fixes (6u / 6w / 6x / 6z: only the opening-buy / card-draw / delegate fix, or all three; all off by default), 6n = Nov 1-2 engine (evaluator_v2_nov1), 6g = frozen Grok engine
(evaluator_v2_grok), 6p = pre-meta, 6o = v1.
Bench archives go to %TEMP%/tmbot-bench (never into C:/tm-bot/archives).
"""
import collections, json, os, re, sys, tempfile, time

BENCH_DIR = os.environ.get("TMBOT_BENCH_DIR") or os.path.join(tempfile.gettempdir(), "tmbot-bench", time.strftime("%Y%m%d-%H%M%S"))
os.environ["TMBOT_ARCHIVES"] = os.path.join(BENCH_DIR, "archives")
os.environ["TMBOT_HOME"] = BENCH_DIR
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.localgame import create, eric_preset  # noqa: E402
from tmbot.runner import Supervisor  # noqa: E402

ENGINE = {"k": "pkg", "o": "v1", "p": "v2old", "g": "v2grok", "n": "v2nov1", "d": "v2olddraft", "q": "v2prenov3", "u": "v2buy", "w": "v2draw", "x": "v2del", "z": "v2nov3", "r": "v2prenov6"}


def render(m, colors):
    s = m.get("message", "")
    for i, x in enumerate(m.get("data") or []):
        v = x.get("value")
        if x.get("type") == 2:
            v = colors.get(v, v)
        if isinstance(v, list):
            v = ",".join(map(str, v))
        s = s.replace("${%d}" % i, str(v))
    return s


def game_metrics(gdir):
    """Per-player metrics from one archived game folder."""
    finals = [f for f in os.listdir(gdir) if f.startswith("final_")]
    if not finals:
        return {}
    fin = json.load(open(os.path.join(gdir, finals[0]), encoding="utf-8"))
    colors = {p["color"]: p["name"] for p in fin["players"]}
    out = {p["name"]: collections.Counter(vp=(p.get("victoryPointsBreakdown") or {}).get("total", 0),
                                          mc_prod_end=p.get("megacreditProduction") or p.get("megaCreditProduction") or 0)
           for p in fin["players"]}
    try:
        logs = json.load(open(os.path.join(gdir, "logs_by_gen.json"), encoding="utf-8"))
    except Exception:
        logs = {}
    for g, msgs in logs.items():
        for m in msgs:
            s = render(m, colors)
            for pat, key in ((r"(\w+) bought (\d+) card", "bought"), (r"(\w+) kept (\d+) project card", "bought"),
                             (r"(\w+) sold (\d+) patents", "sold")):
                mm = re.match(pat, s)
                if mm and mm[1] in out:
                    out[mm[1]][key] += int(mm[2])
                    if key == "sold" and int(g) == 1:
                        out[mm[1]]["sold_gen1"] += int(mm[2])
            mm = re.match(r"(\w+) played (.+)$", s)
            if mm and mm[1] in out:
                out[mm[1]]["played"] += 1
            mm = re.match(r"(\w+) used Power Plant", s)
            if mm and mm[1] in out:
                out[mm[1]]["power_plant_sp"] += 1
            mm = re.match(r"(\w+) claimed", s)
            if mm and mm[1] in out:
                out[mm[1]]["milestones"] += 1
    # M€ production by generation from the decision journal snapshots
    jp = os.path.join(gdir, "decision_journal.jsonl")
    if os.path.exists(jp):
        for line in open(jp, encoding="utf-8"):
            try:
                r = json.loads(line)
            except ValueError:
                continue  # two seats wrote to the journal at once; skip the torn line
            st, name, gen = r.get("state") or {}, r.get("seat"), r.get("generation")
            if name in out and gen in (5, 10) and st.get("mc_prod") is not None:
                out[name][f"mc_prod_g{gen}"] = st["mc_prod"]
    return out


# The local server (LOCAL_FS_DB) saves every move of every game: ~250 MB per bench game. On Nov 6
# 424 bench games filled C: (105 GB), which crashed the live bot service mid-game.
TMSRC_DB = os.environ.get("TMSRC_DB", "C:/tmsrc/db/files")
MIN_FREE_GB = 40


def _free_gb():
    import shutil
    return shutil.disk_usage(TMSRC_DB if os.path.isdir(TMSRC_DB) else ".").free / 2 ** 30


def _drop_history(game_ids):
    """Delete the server's per-move history of finished bench games (the final state is kept)."""
    hist = os.path.join(TMSRC_DB, "history")
    if not os.path.isdir(hist):
        return 0
    n = 0
    for f in os.listdir(hist):
        if f.split("-")[0] in game_ids:
            try:
                os.remove(os.path.join(hist, f))
                n += 1
            except OSError:
                pass
    return n


def main(n_games, tags):
    if _free_gb() < MIN_FREE_GB:
        sys.exit(f"only {_free_gb():.0f} GB free on the local server's disk (need {MIN_FREE_GB}); not starting")
    os.makedirs(BENCH_DIR, exist_ok=True)

    def say(m):  # keep only what points at a bug: moves the server refused, and stuck seats
        if "rejected (try" in m or "WATCHDOG" in m or "error" in m.lower():
            with open(os.path.join(BENCH_DIR, "rejects.log"), "a", encoding="utf-8") as f:
                f.write(m[:700] + "\n")
    sup = Supervisor(say=say)
    seats, games, game_list = [], [], []  # games[gi] = {player id: engine tag}
    for gi in range(n_games):
        rot = tags[gi % len(tags):] + tags[:gi % len(tags)]  # rotate seats / first player
        # TM_PAIRED=1: each deal is played once per seat rotation, so the luck of the deal cancels out
        si = gi // len(tags) if os.environ.get("TM_PAIRED") else gi
        seed = int(os.environ.get("TM_SEED_BASE", 2000)) + si
        if os.environ.get("TM_PRESET") == "classic":  # tfmbot's setup: Corporate Era + Prelude, draft
            links = create(n_players=len(tags), expansions=("corpera", "prelude"), seed=seed, draftVariant=True,
                           board=("tharsis", "hellas", "elysium")[si % 3])
        else:
            links = create(**eric_preset(seed=seed, n_players=len(tags)))
        games.append({link.split("id=")[-1]: tag for link, tag in zip(links, rot)})
        game_list.append(dict(seed_index=si, seats={link.split("id=")[-1]: tag for link, tag in zip(links, rot)}))
        for link, tag in zip(links, rot):
            base, _, kn = tag.partition("@")  # "6@growth=0.3;kp=1.2": current engine with knobs
            eng = ENGINE.get(base[-1], "v2") + ("@" + kn if kn else "")
            seats.append(sup.add_seat(link, int(base.rstrip("opgbndquwxzrk")), seed=gi * 100 + len(seats), engine=eng))
    sup.wait(int(os.environ.get("TM_TIMEOUT", 7200)))
    sup.stopping = True
    by_tag, wins = collections.defaultdict(list), collections.Counter()
    seen = set()
    arch = os.environ["TMBOT_ARCHIVES"]
    for d in (os.listdir(arch) if os.path.isdir(arch) else []):
        gdir = os.path.join(arch, d)
        finals = [f for f in os.listdir(gdir) if f.startswith("final_")] if os.path.isdir(gdir) else []
        if not finals:
            continue
        fin = json.load(open(os.path.join(gdir, finals[0]), encoding="utf-8"))
        ids = {p.get("id"): p["name"] for p in fin["players"]}
        owner = next((g for g in games if set(g) & set(ids)), None)
        if owner is None:
            continue
        gkey = frozenset(ids)
        if gkey in seen:
            continue  # each bot seat archives the same game under its own folder
        seen.add(gkey)
        name_tag = {ids[pid]: tag for pid, tag in owner.items() if pid in ids}
        met = game_metrics(gdir)
        gl = next(x for x in game_list if set(x["seats"]) & set(ids))
        gl["vp"] = {owner[pid]: [] for pid in owner}
        for pid, pname in ids.items():
            if pid in owner and pname in met:
                gl["vp"][owner[pid]].append(met[pname]["vp"])
        for pname, c in met.items():
            by_tag[name_tag.get(pname, "?")].append(c)
        if met:
            wins[name_tag.get(max(met.items(), key=lambda kv: kv[1]["vp"])[0], "?")] += 1
    keys = ["vp", "mc_prod_g5", "mc_prod_g10", "mc_prod_end", "bought", "played", "sold", "sold_gen1",
            "power_plant_sp", "milestones"]
    report = {}
    for tag, rows in sorted(by_tag.items()):
        n = len(rows)
        report[tag] = dict(seats=n, wins=wins[tag], **{k: round(sum(r[k] for r in rows) / max(1, n), 1) for k in keys})
    # Paired margin: per game, a tag's mean VP minus the other seats' mean VP (mean +- standard error)
    for tag in report:
        m = []
        for gl in game_list:
            mine = [v for t, vs in (gl.get("vp") or {}).items() if t == tag for v in vs]
            other = [v for t, vs in (gl.get("vp") or {}).items() if t != tag for v in vs]
            if mine and other:
                m.append(sum(mine) / len(mine) - sum(other) / len(other))
        if len(m) > 1:
            mu = sum(m) / len(m)
            sd = (sum((x - mu) ** 2 for x in m) / (len(m) - 1)) ** 0.5
            report[tag]["margin"] = round(mu, 1)
            report[tag]["margin_se"] = round(sd / len(m) ** 0.5, 1)
    json.dump(game_list, open(os.path.join(BENCH_DIR, "games.json"), "w", encoding="utf-8"), indent=1)
    _drop_history(set(os.listdir(arch)) if os.path.isdir(arch) else set())
    errors = [str(x.error)[:200] for x in seats if x.error]
    print(json.dumps(dict(tags=tags, games=n_games, bench_dir=BENCH_DIR, report=report, errors=errors), indent=1))


if __name__ == "__main__":
    main(int(sys.argv[1]), [x.strip() for x in sys.argv[2].split(",")])
