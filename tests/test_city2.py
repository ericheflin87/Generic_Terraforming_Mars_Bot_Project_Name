"""City and greenery placement priced in end-game VP (knob city2), from game s7abdf94583b2.

The bots' cities scored 1.5-2.4 VP each against Eric's 3.2-3.6: they sat next to oceans and other
cities, which score nothing, where Eric's sat in open land that he filled with greeneries."""
import os, sys, json, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tmbot import evaluator as ev
from tests.test_s147 import GAME, _p

BOARD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "archives", "s7abdf94583b2",
                     "final_Host_McHostface.json")


def _brain(tiles, knobs, gen=6, late=False):
    """The real Amazonis board, emptied, with the given {space id: (tileType, color)} placed."""
    spaces = []
    for s in json.load(open(BOARD))["game"]["spaces"]:
        s = {k: v for k, v in s.items() if k not in ("tileType", "color")}
        if s["id"] in tiles:
            s["tileType"], s["color"] = tiles[s["id"]]
        spaces.append(s)
    me = _p("yellow", "Host", megacredits=30, megaCreditProduction=10)
    g = dict(GAME, generation=gen, spaces=spaces)
    if late:  # two or three generations from the end
        g.update(temperature=8, oxygenLevel=15, oceans=10, venusScaleLevel=28,
                 moon={"spaces": [], "miningRate": 7, "habitatRate": 7, "logisticRate": 7})
    view = {"game": g, "thisPlayer": me,
            "players": [me, _p("blue", "Eric"), _p("red", "b2")], "cardsInHand": [], "draftedCards": []}
    b = ev.Brain(6, {}, random.Random(1))
    b.knobs = dict(knobs)
    b.k = dict(b.k, temp=0.01)  # always the top choice
    b.observe(view)
    return b


def _spots(b):
    """(coast, inland): a land space with two ocean spaces next to it and one with six land neighbours."""
    adj, sp = b.st.adjacency(), b.st.spaces
    land = [i for i, s in sp.items() if s.get("spaceType") == "land" and not s.get("bonus")]
    kinds = lambda i: [sp[n].get("spaceType") for n in adj[i]]
    coast = next(i for i in land if kinds(i).count("ocean") >= 2)
    inland = next(i for i in land if kinds(i).count("land") == 6)
    return coast, inland


def test_city_goes_to_open_land_not_the_coast():
    b0 = _brain({}, {"city2": 0})
    coast, inland = _spots(b0)
    oceans = {n: (1, None) for n in b0.st.adjacency()[coast] if b0.st.spaces[n].get("spaceType") == "ocean"}
    node = {"title": "Select space for city tile", "spaces": [coast, inland]}
    assert _brain(oceans, {"city2": 0}).choose_space(node, {}) == coast  # what the live code did
    assert _brain(oceans, {"city2": 1}).choose_space(node, {}) == inland


def test_late_city_goes_next_to_greeneries():
    b0 = _brain({}, {"city2": 1})
    _, inland = _spots(b0)
    adj, sp = b0.st.adjacency(), b0.st.spaces
    near = next(i for i, s in sp.items() if s.get("spaceType") == "land" and i != inland and i not in adj[inland]
                and not s.get("bonus") and not set(adj[i]) & set(adj[inland])
                and sum(sp[n].get("spaceType") == "land" for n in adj[i]) >= 3)
    lands = [n for n in adj[near] if sp[n].get("spaceType") == "land"]
    tiles = {n: (0, "blue") for n in lands[:3]}
    node = {"title": "Select space for city tile", "spaces": [near, inland]}
    assert _brain(tiles, {"city2": 1}, gen=13, late=True).choose_space(node, {}) == near


def test_greenery_feeds_own_city_over_ocean_bonus():
    b0 = _brain({}, {"city2": 0})
    coast, inland = _spots(b0)
    adj, sp = b0.st.adjacency(), b0.st.spaces
    tiles = {n: (1, None) for n in adj[coast] if sp[n].get("spaceType") == "ocean"}
    far = next(n for n in adj[inland] if n not in adj[coast] and n != coast)
    tiles[far] = (2, "yellow")
    node = {"title": "Select space for greenery tile", "spaces": [coast, inland]}
    assert _brain(tiles, {"city2": 0}, gen=13, late=True).choose_space(node, {}) == coast
    assert _brain(tiles, {"city2": 1}, gen=13, late=True).choose_space(node, {}) == inland


def test_city2_is_off_by_default():
    assert ev.CITY2 == 0


def test_cityv_prices_a_city_by_our_greeneries():
    """Knob cityv: no plants -> a city is worth little; plant engine -> worth more; each extra city less."""
    from tmbot import evaluator as ev
    from tmbot.knobs import install
    b = _brain({}, {"cityv": 1})
    st = b.st
    st.me["plants"], st.me["plantProduction"] = 0, 0
    poor = ev.city_vp(st)
    st.me["plantProduction"] = 6
    rich = ev.city_vp(st)
    assert poor < 1.0 < rich
    st.me["plantProduction"] = 0
    new = ev.behavior_value({"city": {}}, st)
    install({"cityv": 0})
    assert ev.behavior_value({"city": {}}, st) > new  # the flat value was higher with no plants
    install({})
