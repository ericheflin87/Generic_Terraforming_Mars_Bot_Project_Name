"""Per-generation record of tfmbot's play in every archived game vs it."""
import json, glob, sys, collections, os
SP = "C:/tm-bot/archives/tfmbot"
DIRS = [f"C:/tm-bot/archives/{g}" for g in ("s148b16929276", "sc22fd3237330", "sd8dadd41b922", "sf6b48ccaf624")]
DIRS += sorted(glob.glob(SP + "/s*"))

def load(d):
    fin = json.load(open(d + "/final_Player.json", encoding="utf-8"))
    col = {p["color"]: p["name"] for p in fin["players"]}
    bot = next(c for c, n in col.items() if n == "tfmbot")
    logs = json.load(open(d + "/logs_by_gen.json", encoding="utf-8"))
    J = [json.loads(l) for l in open(d + "/decision_journal.jsonl", encoding="utf-8")]
    return fin, col, bot, logs, J

def val(m, i):
    x = (m.get("data") or [])
    return x[i]["value"] if i < len(x) else None

def game(d):
    fin, col, bot, logs, J = load(d)
    out = dict(id=os.path.basename(d), board=fin["game"]["gameOptions"]["boardName"], gens=fin["game"]["generation"], gen={})
    for g, ms in logs.items():
        r = collections.defaultdict(list)
        for m in ms:
            s = m.get("message", ""); d0 = val(m, 0)
            who = "bot" if d0 == bot else "us"
            if s == "${0} played ${1}": r[who + "_played"].append(val(m, 1))
            elif s == "${0} ${1} ${2} card(s)" and val(m, 1) == "bought": r[who + "_bought"].append(int(val(m, 2)))
            elif s == "${0} kept ${1} project cards": r[who + "_bought"].append(int(val(m, 1)))
            elif s == "${0} used ${1} standard project": r[who + "_sp"].append(val(m, 1))
            elif s == "${0} used ${1} standard action": r[who + "_conv"].append(val(m, 1))
            elif s == "${0} used ${1} action": r[who + "_act"].append(val(m, 1))
            elif s == "${0} ${1} ${2} at ${3}": r[who + "_tile"].append(str(val(m, 2)))
            elif s == "${0} claimed ${1} milestone": r[who + "_ms"].append(val(m, 1))
            elif s == "${0} funded ${1} award": r[who + "_aw"].append(val(m, 1))
            elif s == "${0} sold ${1} patents": r[who + "_sold"].append(int(val(m, 1)))
        out["gen"][int(g)] = dict(r)
    # start-of-generation table state from the first journal record of each generation
    seen = {}
    for rec in J:
        g = rec["generation"]
        if g in seen or not rec.get("table"): continue
        t = rec["table"]; seen[g] = dict(globals=t["globals"])
        for p in t["players"]:
            k = "bot" if p["name"] == "tfmbot" else "us"
            seen[g][k] = {x: p.get(x) for x in ("megacredits", "megacreditProduction", "steelProduction", "titaniumProduction", "plantProduction", "energyProduction", "heatProduction", "terraformRating", "cardsInHandNbr", "plants", "heat")}
    out["state"] = seen
    # draft: what we were offered and what we kept; a card we passed that tfmbot later played came through us
    passed = {}
    for rec in J:
        if "keep" in (rec.get("prompt") or "") and isinstance(rec.get("offered"), list):
            kept = set((rec["response"] or {}).get("cards") or [])
            for n in rec["offered"]:
                n = n if isinstance(n, str) else n.get("name")
                if n not in kept: passed.setdefault(n, rec["generation"])
    out["passed"] = passed
    out["final"] = {("bot" if p["name"] == "tfmbot" else "us"): dict(vp=p["victoryPointsBreakdown"], tableau=[c["name"] for c in p["tableau"]], mc=p["megacredits"]) for p in fin["players"]}
    return out

if __name__ == "__main__":
    G = [game(d) for d in DIRS]
    json.dump(G, open(SP + "/tfm_games.json", "w", encoding="utf-8"), indent=0)
    print(len(G), "games")
    j = json.loads(open(DIRS[0] + "/decision_journal.jsonl", encoding="utf-8").readlines()[30])
    print(j["prompt"][:120], "|", str(j.get("offered"))[:200])
    print({k: len(v) for k, v in G[0]["gen"][5].items()}, G[0]["state"].get(5, {}).get("bot"), len(G[0]["passed"]))
