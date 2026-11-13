import json, os, collections, re, sys
SP = "C:/tm-bot/archives/tfmbot"
G = json.load(open(SP + "/tfm_games.json", encoding="utf-8"))
sys.path.insert(0, "C:/tm-bot")
from tmbot.briefing import all_cards
C = all_cards()
avg = lambda xs: round(sum(xs) / len(xs), 1) if xs else None
def desc(n):
    d = ((C.get(n) or {}).get("metadata") or {}).get("description") or ""
    return d.get("text", "") if isinstance(d, dict) else d
def cats(n):
    c, d = C.get(n) or {}, desc(n).lower(); out = []
    if c.get("type") in ("corporation", "prelude"): return [c.get("type")]
    if re.search(r"increase your m.{1,4} production|m.{1,4} production \d", d): out.append("M€prod")
    if "plant production" in d and "decrease any plant" not in d: out.append("plantprod")
    if re.search(r"(heat|energy) production", d): out.append("heat/energy prod")
    if re.search(r"(steel|titanium) production", d): out.append("steel/ti prod")
    if re.search(r"raise (temperature|oxygen|venus)|place (an|\d|one) ocean|ocean tile|terraform rating|raise your tr", d): out.append("terraform")
    if "city" in d and "place" in d: out.append("city")
    if "greenery" in d: out.append("greenery")
    if re.search(r"draw|look at the top", d): out.append("draw")
    if re.search(r"remove|steal|decrease any", d): out.append("attack")
    if c.get("victoryPoints"): out.append("VP")
    if c.get("type") == "active": out.append("blue")
    return out or ["other"]
PH = lambda g: "1-4" if g <= 4 else "5-8" if g <= 8 else "9+"
for who in ("bot", "us"):
    tab = collections.defaultdict(collections.Counter); n = collections.Counter(); cost = collections.defaultdict(list)
    for g in G:
        for gn, r in g["gen"].items():
            for name in r.get(who + "_played", []):
                if (C.get(name) or {}).get("type") in ("corporation", "prelude"): continue
                ph = PH(int(gn)); n[ph] += 1; cost[ph].append(C.get(name, {}).get("cost", 0))
                for k in cats(name): tab[ph][k] += 1
    print(f"\n{who}: cards played per game by phase, and share by kind")
    for ph in ("1-4", "5-8", "9+"):
        print(f"  gens {ph}: {n[ph]/12:.1f} cards/game, avg cost {avg(cost[ph])} |", ", ".join(f"{k} {100*v//n[ph]}%" for k, v in tab[ph].most_common(11)))
# sourcing
src = collections.Counter(); lag = []; hold_by = collections.defaultdict(list)
for g in G:
    for gn, r in g["gen"].items():
        for name in r.get("bot_played", []):
            if (C.get(name) or {}).get("type") in ("corporation", "prelude"): continue
            if name in g["passed"]:
                src["passed by us"] += 1; lag.append(int(gn) - g["passed"][name])
                req = bool((C.get(name) or {}).get("requirements"))
                hold_by["req" if req else "noreq"].append(int(gn) - g["passed"][name])
            else: src["own pack/draw"] += 1
print("\nsource of tfmbot's played project cards:", dict(src))
print("gens held (pass->play): avg", avg(lag), "dist", sorted(collections.Counter(lag).items()))
print("  with requirement:", avg(hold_by["req"]), len(hold_by["req"]), "| without:", avg(hold_by["noreq"]), len(hold_by["noreq"]))
# passes it took
took = collections.Counter(); 
for g in G:
    bt = set(g["final"]["bot"]["tableau"])
    for n_, gp in g["passed"].items():
        took["passed total"] += 1; took["played by tfmbot"] += n_ in bt
print(took)
print("\ncorps:", collections.Counter(g["final"]["bot"]["tableau"][0] for g in G))
print("preludes:", collections.Counter(n for g in G for n in g["final"]["bot"]["tableau"][1:3]))
print("most played by tfmbot:", collections.Counter(n for g in G for n in g["final"]["bot"]["tableau"][3:]).most_common(40))
ph_cards = collections.defaultdict(collections.Counter)
for g in G:
    for gn, r in g["gen"].items():
        for name in r.get("bot_played", []): ph_cards[PH(int(gn))][name] += 1
for ph in ("1-4", "5-8", "9+"): print(ph, ph_cards[ph].most_common(22))
# SPs and conversions by generation-from-end
for who in ("bot", "us"):
    t = collections.defaultdict(collections.Counter)
    for g in G:
        for gn, r in g["gen"].items():
            k = g["gens"] - int(gn)
            for s in r.get(who + "_sp", []): t[min(k, 4)][s] += 1
            for s in r.get(who + "_conv", []): t[min(k, 4)][s] += 1
            for s in r.get(who + "_tile", []): t[min(k, 4)]["tile:" + s.replace(" tile", "")] += 1
    print(f"\n{who}: per game, by gens before the end (0 = last gen, 4 = 4 or more)")
    for k in sorted(t): print("  ", k, {a: round(b / 12, 1) for a, b in t[k].most_common(9)})
# steel/ti
for gen in (3, 6, 9):
    print("gen", gen, "steel/ti/energy/heat prod bot:", [avg([g["state"][str(gen)]["bot"][k] for g in G]) for k in ("steelProduction", "titaniumProduction", "energyProduction", "heatProduction")], "us:", [avg([g["state"][str(gen)]["us"][k] for g in G]) for k in ("steelProduction", "titaniumProduction", "energyProduction", "heatProduction")])
