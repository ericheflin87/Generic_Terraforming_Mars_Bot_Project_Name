"""Buying while poor, locked cards and the opening buy, from game s147332b27dc (knobs poor, dly, kbuy).

Host sat at 1 M€ production from gen 2 to gen 10. It bought one card a generation, and the cards
it bought (Floating Habs, Stratospheric Birds, Moon Tether, Magnetic Shield) waited 5-8 generations
for their requirements."""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tmbot.briefing import all_cards
from tmbot import evaluator as ev

GAME = {"temperature": -30, "oxygenLevel": 0, "oceans": 0, "venusScaleLevel": 4, "spaces": [],
        "milestones": [], "awards": [], "moon": {"spaces": [], "miningRate": 0, "habitatRate": 0, "logisticRate": 0},
        "gameOptions": {"expansions": {"venus": True, "moon": True, "colonies": True, "turmoil": True},
                        "solarPhaseOption": True, "requiresMoonTrackCompletion": True,
                        "requiresVenusTrackCompletion": True}}


def _p(color, name, **kw):
    p = {"color": color, "name": name, "megacredits": 0, "steel": 0, "titanium": 0, "plants": 0, "energy": 0,
         "heat": 0, "terraformRating": 20, "megaCreditProduction": 0, "steelProduction": 0,
         "titaniumProduction": 0, "plantProduction": 0, "energyProduction": 0, "heatProduction": 0,
         "tableau": [], "tags": {}, "victoryPointsBreakdown": {"total": 20}}
    p.update(kw)
    return p


def _host_gen4():
    """Host at the start of gen 4: 24 M€, 1 M€ production, 2 space tags."""
    names = ("Crescent Research Association", "Pharmacy Union", "Earth Elevator", "Spin-off Department", "Saturn Surfing")
    return _p("yellow", "Host", megacredits=24, megaCreditProduction=1, terraformRating=19, heatProduction=2,
              energyProduction=1, titaniumProduction=3, tableau=[{"name": n, "resources": 0} for n in names],
              tags={"science": 1, "moon": 1, "earth": 2, "space": 2, "jovian": 1, "microbe": 1, "power": 1})


def _brain(me, gen, knobs, hand=()):
    view = {"game": dict(GAME, generation=gen), "thisPlayer": me,
            "players": [me, _p("blue", "Eric"), _p("red", "b2")],
            "cardsInHand": [{"name": n, "calculatedCost": all_cards()[n]["cost"]} for n in hand], "draftedCards": []}
    b = ev.Brain(6, {}, random.Random(1))
    b.knobs = dict(knobs)
    b.observe(view)
    return b


def _node(names, mx=4):
    return {"cards": [{"name": n, "calculatedCost": all_cards()[n]["cost"]} for n in names], "min": 0, "max": mx}


def test_locked_card_waits_on_own_tag_rate():
    b = _brain(_host_gen4(), 4, {"dly": 1})
    assert ev._wait_gens("Acquired Company", b.st) == 0.0
    assert ev._wait_gens("Moon Tether", b.st) > 5  # 4 more space tags at about half a tag a generation
    later, wait = b.later_cv("Moon Tether")
    assert later < 0.5 * b.cv("Moon Tether"), (later, b.cv("Moon Tether"))


def test_poor_buys_income_not_moon_tether():
    offer = ["Acquired Company", "Sponsors", "Moon Tether", "Magnetic Shield"]
    old = _brain(_host_gen4(), 4, {"poor": 0, "dly": 0}, ["Floating Habs"])._buy(_node(offer))
    assert "Moon Tether" in old  # what the live code did
    new = _brain(_host_gen4(), 4, {"poor": 1, "dly": 1}, ["Floating Habs"])._buy(_node(offer))
    assert "Acquired Company" in new and "Sponsors" in new, new
    assert "Moon Tether" not in new and "Magnetic Shield" not in new, new


def test_poor_buys_more_than_one_card():
    offer = ["Asteroid Hollowing", "Stratospheric Birds", "GHG Import From Venus", "CEO's Favorite Project"]
    assert len(_brain(_host_gen4(), 4, {"poor": 0, "dly": 0}, ["Floating Habs"])._buy(_node(offer))) == 1
    assert len(_brain(_host_gen4(), 4, {"poor": 1, "dly": 1}, ["Floating Habs"])._buy(_node(offer))) >= 2


def test_poor_draft_prefers_playable_income():
    b = _brain(_host_gen4(), 4, {"poor": 1, "dly": 1})
    pick = b._draft_pick(_node(["Moon Tether", "Acquired Company"])["cards"], {"title": "Select a card"})
    assert pick == "Acquired Company"


def test_opening_knapsack_keeps_income_cards():
    """With Mining Guild's 30 M€, best-first kept Earth Elevator alone; the best set that fits is
    four income cards."""
    offer = ["Earth Elevator", "Tropical Resort", "Spin-off Department", "Acquired Company", "Sponsors", "Comet",
             "Miranda Resort", "GHG Factories", "WG Project", "Power Grid"]
    ctx = {"opening_corp": "Mining Guild", "opening_preludes": ["Polar Industries", "Merger"]}
    fresh = _p("yellow", "Host")
    old = _brain(fresh, 1, {"kbuy": 0})._initial_buy(_node(offer, 10), ctx)
    assert old == ["Earth Elevator"], old
    new = _brain(fresh, 1, {"kbuy": 1})._initial_buy(_node(offer, 10), ctx)
    assert "Tropical Resort" in new and "Acquired Company" in new and "Earth Elevator" not in new, new


def test_defaults_are_poor_and_dly_on_kbuy_off():
    offer = ["Acquired Company", "Sponsors", "Moon Tether", "Magnetic Shield"]
    a = _brain(_host_gen4(), 4, {}, ["Floating Habs"])._buy(_node(offer))
    b = _brain(_host_gen4(), 4, {"poor": 1, "dly": 1, "kbuy": 0}, ["Floating Habs"])._buy(_node(offer))
    assert a == b
