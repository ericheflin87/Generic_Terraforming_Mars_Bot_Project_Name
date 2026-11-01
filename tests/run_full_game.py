"""End-to-end: create local games and let the bot play every seat to game end.
Usage: python3 tests/run_full_game.py <scenario[,scenario]> [level]   (LOCAL SERVER ONLY)"""
import sys, os, time, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.localgame import create
from tmbot.runner import Supervisor

SCENARIOS = {
    "base2": dict(n_players=2),
    "corp_prelude3": dict(n_players=3, expansions=("corpera", "prelude")),
    "venus_colonies_turmoil4": dict(n_players=4, expansions=("corpera", "prelude", "venus", "colonies", "turmoil", "promo")),
    "ares_moon2": dict(n_players=2, expansions=("corpera", "ares", "moon")),
    "pathfinders_ceo_uw3": dict(n_players=3, expansions=("corpera", "prelude", "pathfinders", "ceo", "underworld")),
    "everything6": dict(n_players=6, expansions=("corpera", "promo", "venus", "colonies", "prelude", "prelude2", "turmoil",
                                                 "community", "ares", "moon", "pathfinders", "ceo", "underworld"),
                        draftVariant=True, solarPhaseOption=True),
    "solo": dict(n_players=1, expansions=("corpera", "prelude")),
    "draft_wgt2": dict(n_players=2, expansions=("corpera",), draftVariant=True, initialDraft=True, solarPhaseOption=True),
}


def main(names, level=3, timeout=1800):
    sup = Supervisor(say=lambda m: print(time.strftime("%H:%M:%S"), m, flush=True))
    for i, n in enumerate(names):
        for j, link in enumerate(create(seed=100 + i, **SCENARIOS[n])):
            sup.add_seat(link, level, seed=i * 10 + j)
    ok = sup.wait(timeout)
    sup.stopping = True
    types = set().union(*[s.input_types for s in sup.seats])
    errs = [str(s.error)[:400] for s in sup.seats if s.error]
    res = dict(scenarios=names, finished=ok and not errs, errors=errs, input_types=sorted(types),
               moves=sum(s.moves for s in sup.seats))
    print(json.dumps(res), flush=True)
    return res


if __name__ == "__main__":
    lv = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    main(sys.argv[1].split(","), lv, int(os.environ.get("TM_TIMEOUT", 600)))
