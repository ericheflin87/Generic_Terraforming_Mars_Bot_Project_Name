"""Helpers to create games on the LOCAL test server only (never the public site)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tmbot.client import TMClient

LOCAL = os.environ.get("TM_LOCAL", "http://127.0.0.1:8765")
EXP = ['corpera', 'promo', 'venus', 'colonies', 'prelude', 'prelude2', 'turmoil', 'community', 'ares',
       'moon', 'pathfinders', 'ceo', 'starwars', 'underworld', 'deltaProject']
COLORS = ['red', 'green', 'yellow', 'blue', 'black', 'purple']


def config(n_players=2, expansions=(), board='tharsis', seed=1, **over):
    cfg = dict(players=[dict(name=f"Bot{i+1}", color=COLORS[i], beginner=False, handicap=0, first=(i == 0))
                        for i in range(n_players)],
               expansions={e: (e in expansions) for e in EXP}, boards=[board], seed=seed,
               randomFirstPlayer=False, clonedGamedId=None, undoOption=False, showTimers=False,
               fastModeOption=False, showOtherPlayersVP=False, aresExtremeVariant=False,
               politicalAgendasExtension='Standard', solarPhaseOption=False,
               removeNegativeGlobalEventsOption=False, modularMA=False, draftVariant=False,
               initialDraft=False, preludeDraftVariant=False, ceosDraftVariant=False,
               startingCorporations=2, shuffleMapOption=False, randomMA='No randomization',
               includeFanMA=False, soloTR=False, customCorporationsList=[], bannedCards=[],
               includedCards=[], customColoniesList=[], customPreludes=[],
               requiresMoonTrackCompletion=False, requiresVenusTrackCompletion=False,
               moonStandardProjectVariant=False, moonStandardProjectVariant1=False, altVenusBoard=False,
               twoCorpsVariant=False, customCeos=[], startingCeos=3, startingPreludes=4)
    cfg.update(over)
    cfg = {k: v for k, v in cfg.items() if v is not None}
    return cfg


ERIC_EXPANSIONS = ('corpera', 'promo', 'venus', 'colonies', 'prelude', 'prelude2', 'turmoil',
                   'community', 'moon', 'ceo')


def eric_preset(seed=1, n_players=3):
    """The settings Eric plays now (checked Nov 16 against his games since Nov 8, e.g. s6de8b1304e35):
    3p, draft with initial draft, Merger for everyone, Moon + Venus required, CEOs, Turmoil,
    Colonies, Amazonis Planitia, NO World Government Terraforming, 4 corporations, 6 preludes,
    6 CEOs, "Limited synergy" milestones and awards, and his custom colony / prelude / CEO lists
    (tests/eric_template.json). TM_PRESET=old gives the setup benches used before Nov 16
    (solar phase on, 6 corporations, 8 preludes, prelude draft, default lists)."""
    if os.environ.get("TM_PRESET") == "old":
        return dict(n_players=n_players, expansions=ERIC_EXPANSIONS, board='amazonis planitia', seed=seed,
                    draftVariant=True, preludeDraftVariant=True, twoCorpsVariant=True,
                    requiresMoonTrackCompletion=True, requiresVenusTrackCompletion=True,
                    solarPhaseOption=True, startingCorporations=6, startingPreludes=8, startingCeos=6)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "eric_template.json"), encoding="utf-8") as f:
        lists = json.load(f)
    return dict(n_players=n_players, expansions=ERIC_EXPANSIONS, board='amazonis planitia', seed=seed,
                draftVariant=True, initialDraft=True, preludeDraftVariant=False, twoCorpsVariant=True,
                requiresMoonTrackCompletion=True, requiresVenusTrackCompletion=True,
                solarPhaseOption=False, startingCorporations=4, startingPreludes=6, startingCeos=6,
                randomMA='Limited synergy', **lists)


def create(**kw):
    g = TMClient(LOCAL).create_game(config(**kw))
    return [f"{LOCAL}/player?id={p['id']}" for p in g["players"]]


if __name__ == "__main__":
    print(json.dumps(create(), indent=1))
