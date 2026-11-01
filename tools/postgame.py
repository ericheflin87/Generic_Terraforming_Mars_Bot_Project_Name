"""Post-game report from an archive folder: per-generation buys/plays/sells, standard projects,
milestone/award timing, each player's plays with tier scores, and end-of-game leftovers.
Used to write PLAYER_NOTES.md (Eric asks for notes on his and Katya's play after every game)
and to check the bots.

Usage: python tools/postgame.py archives/<game folder>
"""
import collections, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tmbot import tierlist as tier  # noqa: E402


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


def main(gdir):
    fin = json.load(open(sorted(glob.glob(os.path.join(gdir, "final_*.json")))[0], encoding="utf-8"))
    logs = json.load(open(os.path.join(gdir, "logs_by_gen.json"), encoding="utf-8"))
    cards = {c["name"]: c for c in json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "cards.json"), encoding="utf-8"))}
    col = {p["color"]: p["name"] for p in fin["players"]}
    names = [p["name"] for p in fin["players"]]
    g = fin["game"]
    print(f"# {os.path.basename(gdir)}: {len(names)} players, {g['generation']} generations")
    for p in fin["players"]:
        vb = p.get("victoryPointsBreakdown") or {}
        print(f"- {p['name']}: {vb.get('total')} VP, TR {p['terraformRating']}, M€-prod "
              f"{p.get('megacreditProduction', p.get('megaCreditProduction'))}, hand left {p.get('cardsInHandNbr')}, "
              f"VP from {{TR {vb.get('terraformRating')}, milestones {vb.get('milestones')}, awards {vb.get('awards')}, "
              f"greenery {vb.get('greenery')}, city {vb.get('city')}, moon {sum(vb.get(k) or 0 for k in ('moonHabitats', 'moonMines', 'moonRoads'))}, "
              f"cards {vb.get('victoryPoints')}}}")
    tab = collections.defaultdict(collections.Counter)
    plays = collections.defaultdict(lambda: collections.defaultdict(list))
    events = []
    for gen, msgs in logs.items():
        gen = int(gen)
        for m in msgs:
            s = render(m, col)
            for pat, key in ((r"(\w+) bought (\d+) card", "b"), (r"(\w+) kept (\d+) project", "b"), (r"(\w+) sold (\d+) patents", "s")):
                x = re.match(pat, s)
                if x:
                    tab[(gen, x[1])][key] += int(x[2])
            x = re.match(r"(\w+) played (.+?)( \[.*)?$", s)
            if x:
                tab[(gen, x[1])]["p"] += 1
                plays[x[1]][gen].append(x[2].strip())
            x = re.match(r"(\w+) used (.+?) standard project", s)
            if x and "Sell" not in x[2]:
                tab[(gen, x[1])]["SP " + x[2]] += 1
            x = re.match(r"(\w+) (claimed|funded) (.+)", s)
            if x:
                events.append((gen, x[1], x[2], x[3]))
    print("\n## Per generation (b=bought p=played s=sold)")
    print("gen " + "".join(f"{n:>26}" for n in names))
    for gen in range(1, g["generation"] + 1):
        row = ""
        for n in names:
            c = tab[(gen, n)]
            sp = ",".join(k[3:9] for k in c if k.startswith("SP "))
            row += f"{'b%d p%d s%d %s' % (c['b'], c['p'], c['s'], sp):>26}"
        print(f"{gen:3} {row}")
    print("\n## Milestones / awards")
    for e in events:
        print(f"- gen {e[0]}: {e[1]} {e[2]} {e[3]}")
    print("\n## Plays with tier scores (under 55 flagged)")
    for n in names:
        low = []
        for gen in sorted(plays[n]):
            for card in plays[n][gen]:
                sc = tier.score(card)
                if sc is not None and sc < 55 and (cards.get(card) or {}).get("type") not in ("corporation", "prelude", "ceo"):
                    low.append(f"g{gen} {card} [{sc}]")
        print(f"- {n}: {len(sum(plays[n].values(), []))} plays; low-tier: {', '.join(low) or 'none'}")


if __name__ == "__main__":
    main(sys.argv[1])
