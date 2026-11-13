import json, os, collections, statistics as st
SP = "C:/tm-bot/archives/tfmbot"
G = json.load(open(SP + "/tfm_games.json", encoding="utf-8"))
import sys; sys.path.insert(0, "C:/tm-bot")
from tmbot.briefing import all_cards
C = all_cards()
avg = lambda xs: round(sum(xs) / len(xs), 1) if xs else None
print("tiles seen:", collections.Counter(t for g in G for r in g["gen"].values() for t in r.get("bot_tile", [])))
print("SPs:", collections.Counter(t for g in G for r in g["gen"].values() for t in r.get("bot_sp", [])), "| us:", collections.Counter(t for g in G for r in g["gen"].values() for t in r.get("us_sp", [])))
print("conv:", collections.Counter(t for g in G for r in g["gen"].values() for t in r.get("bot_conv", [])), "| us:", collections.Counter(t for g in G for r in g["gen"].values() for t in r.get("us_conv", [])))
print("\ngen | n | TR b/u | M€prod b/u | plantP b/u | cash b/u | hand b/u | bought b/u | played b/u | avg cost b/u | SP b/u | conv b/u | temp oxy oc")
for gen in range(1, 15):
    rows = [g for g in G if str(gen) in g["state"] and str(gen) in g["gen"]]
    if not rows: continue
    S = lambda who, k: avg([g["state"][str(gen)][who][k] for g in rows])
    R = lambda key, f=len: avg([f(g["gen"][str(gen)].get(key, [])) for g in rows])
    cost = lambda who: avg([C.get(n, {}).get("cost", 0) for g in rows for n in g["gen"][str(gen)].get(who + "_played", []) if C.get(n, {}).get("type") not in ("corporation", "prelude")])
    gl = lambda k: avg([g["state"][str(gen)]["globals"][k] for g in rows])
    print(f"{gen:>2} | {len(rows):>2} | {S('bot','terraformRating')}/{S('us','terraformRating')} | {S('bot','megacreditProduction')}/{S('us','megacreditProduction')} | {S('bot','plantProduction')}/{S('us','plantProduction')} | {S('bot','megacredits')}/{S('us','megacredits')} | {S('bot','cardsInHandNbr')}/{S('us','cardsInHandNbr')} | {R('bot_bought',sum)}/{R('us_bought',sum)} | {R('bot_played')}/{R('us_played')} | {cost('bot')}/{cost('us')} | {R('bot_sp')}/{R('us_sp')} | {R('bot_conv')}/{R('us_conv')} | {gl('temperature')} {gl('oxygen')} {gl('oceans')}")
print("\nmilestones bot:", sorted((int(gn), m) for g in G for gn, r in g["gen"].items() for m in r.get("bot_ms", [])))
print("milestones us:", sorted((int(gn), m) for g in G for gn, r in g["gen"].items() for m in r.get("us_ms", [])))
print("awards bot:", sorted((int(gn), m) for g in G for gn, r in g["gen"].items() for m in r.get("bot_aw", [])))
print("awards us:", sorted((int(gn), m) for g in G for gn, r in g["gen"].items() for m in r.get("us_aw", [])))
print("sold bot:", sorted((int(gn), sum(r.get('bot_sold', []))) for g in G for gn, r in g["gen"].items() if r.get("bot_sold")))
for who in ("bot", "us"):
    vp = collections.Counter()
    for g in G:
        for k, v in g["final"][who]["vp"].items():
            if isinstance(v, (int, float)): vp[k] += v
    print(who, {k: round(v / len(G), 1) for k, v in vp.items()}, "cash left", avg([g["final"][who]["mc"] for g in G]), "cards", avg([len(g["final"][who]["tableau"]) for g in G]))
print("game lengths", [g["gens"] for g in G])
