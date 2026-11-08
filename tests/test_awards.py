"""Award projection and award-slot denial (knob aw2)."""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tmbot import awards as awd


def _p(color, name, **kw):
    p = {"color": color, "name": name, "megacredits": 20, "steel": 0, "titanium": 0, "plants": 0,
         "energy": 0, "heat": 0, "terraformRating": 25, "megaCreditProduction": 5,
         "steelProduction": 0, "titaniumProduction": 0, "plantProduction": 0,
         "energyProduction": 0, "heatProduction": 0, "tableau": [], "tags": {},
         "victoryPointsBreakdown": {"total": 30}}
    p.update(kw)
    return p


def _brain(me, players, awards, gen=7, spaces=None, knobs=None):
    from tmbot.evaluator import Brain
    g = {"generation": gen, "temperature": -10, "oxygenLevel": 7, "oceans": 5, "venusScaleLevel": 10,
         "spaces": spaces or [], "milestones": [], "awards": awards,
         "gameOptions": {"expansions": {}, "solarPhaseOption": True}}
    view = {"game": g, "thisPlayer": me, "players": players, "cardsInHand": []}
    b = Brain(6, {}, random.Random(1))
    b.knobs = dict(knobs or {"aw2": 1})
    b.observe(view)
    return b


def test_innovator_counts_projects_and_events():
    p = _p("red", "x", tableau=[["Ants", 0], ["Adapted Lichen", 0], ["Ecoline", 0]], tags={"event": 4})
    # Ants (active) + Adapted Lichen (automated) + 4 events; Ecoline is a corporation
    assert awd.score({}, p, "Innovator") == 6.0


def test_physicist_and_industrialist():
    p = _p("red", "x", tags={"science": 3, "space": 4}, steel=5, steelProduction=2, energyProduction=3)
    assert awd.score({}, p, "Physicist") == 7.0
    assert awd.score({}, p, "Industrialist") == 10.0


def test_wont_fund_a_lead_a_big_engine_will_overtake():
    """Leading Physicist 8 to 6 at gen 7 against a 60-income engine: the old gate (leading now,
    projected margin) funded this; the fitted projection sees the engine pass us."""
    me = _p("green", "bot", tags={"science": 4, "space": 4}, megaCreditProduction=8, megacredits=40)
    eric = _p("blue", "Eric", tags={"science": 3, "space": 3}, megaCreditProduction=30,
              terraformRating=35, titaniumProduction=3, steelProduction=3)
    other = _p("red", "bot2")
    awards = [{"name": "Physicist", "scores": []}]
    b = _brain(me, [me, eric, other], awards)
    node = {"type": "or", "title": "Fund an award (8 M€)", "options": [{"type": "option", "title": "Physicist"}]}
    assert b.award_value(node, {}) <= 0, b.project_award(awards[0])[:3]


def test_funds_a_safe_lead_and_counts_slot_denial():
    """A big lead nobody can catch is worth funding, and more so when Eric leads two other awards
    he'd fund with the remaining slots."""
    me = _p("green", "bot", tags={"venus": 9}, megaCreditProduction=15, megacredits=40)
    eric = _p("blue", "Eric", tags={"science": 8, "space": 9, "venus": 1}, megaCreditProduction=25,
              terraformRating=32, victoryPointsBreakdown={"total": 50},
              tableau=[["Ants", 0], ["Adapted Lichen", 0]] * 8)
    other = _p("red", "bot2")
    # Eric leads three other awards, so he'd fill all three slots; taking one costs him his third
    awards = [{"name": "Venuphile", "scores": []}, {"name": "Physicist", "scores": []},
              {"name": "Innovator", "scores": []}, {"name": "Space Baron", "scores": []}]
    b = _brain(me, [me, eric, other], awards)
    ven = awards[0]
    assert b.project_award(ven)[0] > 0.8
    assert b._slot_denial(ven) > 2.0
    node = {"type": "or", "title": "Fund an award (8 M€)", "options": [{"type": "option", "title": "Venuphile"}]}
    assert b.award_value(node, {}) > 0


def test_old_award_logic_when_knob_off():
    me = _p("green", "bot", tags={"venus": 9}, megaCreditProduction=15)
    b = _brain(me, [me, _p("blue", "Eric"), _p("red", "b2")], [{"name": "Venuphile", "scores": []}],
               knobs={"aw2": 0})
    assert not hasattr(b, "_x") and b.project_award({"name": "Venuphile", "scores": []})[0] > 0
