"""Level-vs-level tournament on the LOCAL test server only.
Usage: python3 tests/tournament.py GAMES "LEVELS" [expansions]   e.g. 6 "1,2,3,4,5,6" corpera,prelude"""
import sys, os, json, time, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.localgame import create
from tmbot.runner import Supervisor


def main(n_games, levels, expansions):
    sup = Supervisor(say=lambda m: None)
    seats = []
    for gi in range(n_games):
        rot = levels[gi % len(levels):] + levels[:gi % len(levels)]  # rotate seat order / first player
        links = create(n_players=len(levels), expansions=expansions, seed=int(os.environ.get("TM_SEED_BASE", 1000)) + gi)
        for link, lv in zip(links, rot):
            eng = 'v1' if str(lv).endswith('o') else ('v2old' if str(lv).endswith('p') else 'v2')
            seats.append((gi, lv, sup.add_seat(link, int(str(lv).rstrip('obp')), seed=gi * 100 + len(seats), engine=eng)))
    sup.wait(int(os.environ.get("TM_TIMEOUT", 3000)))
    sup.stopping = True
    res = collections.defaultdict(lambda: dict(games=0, wins=0, vp=0, rank=0))
    per_game = collections.defaultdict(list)
    errors = [str(s.error)[:200] for _, _, s in seats if s.error]
    for gi, lv, s in seats:
        if getattr(s, "final", None) is not None:
            per_game[gi].append((s.final, lv))
    for gi, lst in per_game.items():
        if len(lst) != len(levels):
            continue
        lst.sort(reverse=True)
        for rank, (vp, lv) in enumerate(lst, 1):
            r = res[lv]; r["games"] += 1; r["vp"] += vp; r["rank"] += rank; r["wins"] += rank == 1
    table = {lv: dict(games=r["games"], wins=r["wins"], avg_vp=round(r["vp"] / max(1, r["games"]), 1),
                      avg_rank=round(r["rank"] / max(1, r["games"]), 2)) for lv, r in sorted(res.items())}
    print(json.dumps(dict(levels=levels, expansions=expansions, completed_games=len([1 for l in per_game.values() if len(l) == len(levels)]),
                          table=table, errors=errors, games=dict(per_game))), flush=True)


if __name__ == "__main__":
    n = int(sys.argv[1]); lv = [x.strip() for x in sys.argv[2].split(",")]  # '6'=new engine, '6o'=old v1, '6b'=second new copy
    ex = tuple(sys.argv[3].split(",")) if len(sys.argv) > 3 else ("corpera",)
    main(n, lv, ex)
