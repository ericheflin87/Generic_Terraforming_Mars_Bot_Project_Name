"""Countables: production and VP that scale with tags and tiles (knob cnt)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from test_awards import _p, _brain
from tmbot import countable as cnt


def _st(tags, tableau=(), knobs=None, gen=5):
    me = _p("green", "bot", tags=tags, tableau=[{"name": n, "resources": 0} for n in tableau])
    return _brain(me, [me, _p("blue", "Eric"), _p("red", "b2")], [], gen=gen, knobs=knobs or {"cnt": 1})


def test_tag_count_includes_the_card_and_wild_tags():
    b = _st({"earth": 3, "wild": 1})
    # Cartel: 1 M€ production per Earth tag, its own included -> 3 + 1 wild + 1
    assert cnt.count({"tag": "earth"}, b.st, "Cartel") == 5
    # Medical Lab: per 2 building tags, rounded down; its own building tag counts
    b = _st({"building": 4})
    assert cnt.count({"tag": "building", "per": 2}, b.st, "Medical Lab") == 2


def test_vp_per_tag_counts_future_tags_but_not_wild():
    b = _st({"jovian": 2, "wild": 3}, gen=5)
    now = cnt.count({"tag": "jovian"}, b.st, "Io Mining Industries", at_end=True)
    assert now > 3.0  # 2 + its own + some still to come; wild tags don't score VP


def test_countable_production_is_valued():
    # (knobs are per thread and installed by observe(): value each brain right after building it)
    off = _st({"earth": 5}, knobs={"cnt": 0}).cv("Cartel")
    on = _st({"earth": 5}, knobs={"cnt": 1}).cv("Cartel")
    # Cartel's 6 M€ production used to score as nothing
    assert on > off + 10


def test_jovian_tag_worth_more_next_to_io_mining():
    plain = _st({"jovian": 1}).cv("Callisto Penal Mines")
    with_io = _st({"jovian": 1}, tableau=["Io Mining Industries"]).cv("Callisto Penal Mines")
    assert with_io > plain + 3


def _hand_brain(hand, cash, knobs):
    from tmbot.evaluator import Brain
    import random
    me = _p("green", "bot", megacredits=cash, megaCreditProduction=2, terraformRating=22)
    g = {"generation": 3, "temperature": -24, "oxygenLevel": 2, "oceans": 1, "venusScaleLevel": 4,
         "spaces": [], "milestones": [], "awards": [], "gameOptions": {"expansions": {}, "solarPhaseOption": True}}
    view = {"game": g, "thisPlayer": me, "players": [me, _p("blue", "Eric"), _p("red", "b2")],
            "cardsInHand": [{"name": n, "calculatedCost": c} for n, c in hand]}
    b = Brain(6, {}, random.Random(1))
    b.knobs = dict(knobs)
    b.observe(view)
    return b


def test_money_is_worth_more_when_good_cards_wait():
    hand = [("Acquired Company", 10), ("Earth Office", 1), ("Mine", 4), ("Asteroid Mining", 30),
            ("Medical Lab", 13), ("Lightning Harvest", 8)]
    rich = _hand_brain(hand, 5, {"lam": 1})
    assert rich.st.lam > 1.0
    assert _hand_brain([], 5, {"lam": 1}).st.lam == 1.0
    assert _hand_brain(hand, 300, {"lam": 1}).st.lam == 1.0   # everything affordable
    assert not hasattr(_hand_brain(hand, 5, {"lam": 0}).st, "lam")


def test_space_tag_worth_more_with_satellites_in_hand():
    def val(hand, knobs):
        b = _hand_brain(hand, 20, knobs)
        return b.cv("Asteroid Mining")  # Jovian + space tags
    base = val([("Mine", 4)], {"hsyn": 1})
    syn = val([("Mine", 4), ("Satellites", 10)], {"hsyn": 1})
    assert syn > base + 1  # half of one M€ production step
    assert val([("Mine", 4), ("Satellites", 10)], {"hsyn": 0}) == base
