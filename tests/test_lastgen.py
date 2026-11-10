"""No delegates in the last generation (Eric, Nov 10).

No turmoil phase follows the last generation, so a delegate sent then can't make anyone chairman or
change the ruling party. Bots sent delegates in the final generation of 13 of Eric's last 17 games,
because the old rule only switched on once every track was maxed, partway through that generation."""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tmbot.briefing import all_cards
from tmbot import evaluator as ev
from tests.test_s147 import GAME, _p

OPTS = dict(GAME["gameOptions"], boardName="amazonis planitia")


def _turmoil(mine=None):
    """Unity dominant with 3 neutral delegates; `mine` = {party: our delegates}."""
    mine = mine or {}
    parties = []
    for name in ev.PARTIES:
        dels = [{"color": "neutral", "number": 3 if name == "Unity" else 1}]
        if mine.get(name):
            dels.append({"color": "yellow", "number": mine[name]})
        parties.append({"name": name, "partyLeader": "neutral", "delegates": dels})
    return {"chairman": "blue", "ruling": "Kelvinists", "dominant": "Unity", "parties": parties,
            "lobby": [], "reserve": []}


def _brain(glob, cash, mine=None, hand=()):
    """glob = (temperature, oxygen, oceans, venus, moon rates). Three players with `cash` M€ each."""
    t, o, oc, v, moon = glob
    g = dict(GAME, generation=13, temperature=t, oxygenLevel=o, oceans=oc, venusScaleLevel=v, gameOptions=OPTS,
             moon={"spaces": [], "miningRate": moon[0], "habitatRate": moon[1], "logisticRate": moon[2]},
             turmoil=_turmoil(mine))
    me = _p("yellow", "Host", megacredits=cash, megacreditProduction=30, terraformRating=40)
    view = {"game": g, "thisPlayer": me,
            "players": [me, _p("blue", "Eric", megacredits=cash), _p("red", "b2", megacredits=cash)],
            "cardsInHand": [{"name": n, "calculatedCost": all_cards()[n]["cost"]} for n in hand], "draftedCards": []}
    b = ev.Brain(6, {}, random.Random(1))
    b.knobs = {}
    b.observe(view)
    return b


# s2c191d8ea760, start of gen 15 (the last): Venus 26 of 33 and one Moon step left, 299 M€ on the table
LAST = ((14, 18, 11, 26, (8, 7, 8)), 100)
# same game, gen 13 (three left): Venus 16, Moon 8/5/3, 130 M€ on the table
EARLIER = ((14, 18, 11, 16, (8, 5, 3)), 43)


def test_table_cash_tells_the_last_generation():
    last = _brain(*LAST).st
    assert last.likely_last and not last.final_round
    assert ev.finish_cost_share(last) < ev.LAST_FRAC
    assert not _brain(*EARLIER).st.likely_last


def test_no_delegates_in_the_last_generation():
    early = _brain(*EARLIER)
    assert ev._delegate_action_value(early.st, True) > 0  # a free delegate is fine with time left
    last = _brain(*LAST)
    assert ev._delegate_action_value(last.st, True) < 0  # below passing (0)
    assert ev._delegate_action_value(last.st, False) <= -6


def test_delegate_still_sent_to_unlock_a_card():
    """Frontier Town needs Mars First ruling or 2 of our delegates there; we have 1."""
    b = _brain(*LAST, mine={"Mars First": 1}, hand=["Frontier Town"])
    assert ev._unlock_parties(b.st) == {"Mars First"}
    assert ev._delegate_action_value(b.st, True) > 0
    assert b.choose(list(ev.PARTIES), {}) == "Mars First"


def test_two_delegates_meet_a_party_requirement():
    assert ev._req_gap("Frontier Town", _brain(*LAST, mine={"Mars First": 1}).st) > 0
    assert ev._req_gap("Frontier Town", _brain(*LAST, mine={"Mars First": 2}).st) == 0


def test_knob_switches_it_off():
    b = _brain(*LAST)
    ev._install_knobs({"lastdel": 0})
    try:
        assert not ev.last_gen_for_delegates(b.st)
    finally:
        ev._install_knobs({})
    assert ev.last_gen_for_delegates(b.st)
