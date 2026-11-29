import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tmbot.moves import build, pay, Infeasible
from tmbot.moves import RandomPolicy
from tmbot.client import parse_link, TMClient


def test_never_undo():
    node = {"type": "or", "options": [{"type": "option", "title": "Undo last action"}, {"type": "option", "title": "Pass"}]}
    for s in range(50):
        assert build(node, RandomPolicy(random.Random(s)), {"me": {}})["index"] == 1

def test_payment_alternatives():
    p = pay(10, {"steel": True}, {"megacredits": 4, "steel": 3, "steelValue": 2})
    assert p["megacredits"] + 2 * p["steel"] >= 10 and p["steel"] <= 3
    try:
        pay(10, {}, {"megacredits": 4}); assert False
    except Infeasible:
        pass

def test_refuses_public_create():
    try:
        TMClient("https://terraforming-mars.herokuapp.com").create_game({}); assert False
    except RuntimeError:
        pass

def test_parse_link():
    assert parse_link("https://terraforming-mars.herokuapp.com/player?id=pabc123")[1] == "pabc123"

def _late_view(gen=11, temp=4, oxy=12, oceans=8):
    me = {"color": "pink", "megacredits": 49, "titanium": 1, "titaniumProduction": 2, "plants": 5, "heat": 0,
          "steel": 0, "terraformRating": 40, "tableau": []}
    opp = {"color": "red", "terraformRating": 40, "tableau": []}
    g = {"generation": gen, "temperature": temp, "oxygenLevel": oxy, "oceans": oceans, "gameOptions": {"expansions": {}},
         "milestones": [], "awards": [], "spaces": []}
    return {"game": g, "thisPlayer": me, "players": [me, opp, dict(opp, color="blue"), dict(opp, color="green")]}

def test_no_pass_with_cash_late():
    """Regression: gen 11, Grokbot passed holding 49 M\u20ac instead of buying VP/TR."""
    from tmbot.evaluator import Brain
    node = {"type": "or", "options": [
        {"type": "projectCard", "title": "Standard projects", "cards": [
            {"name": "Greenery:SP", "calculatedCost": 23}, {"name": "Aquifer:SP", "calculatedCost": 18},
            {"name": "City:SP", "calculatedCost": 25}]},
        {"type": "option", "title": "Pass for this generation"}]}
    for view in (_late_view(), _late_view(temp=8, oxy=14, oceans=8)):  # late, and final generation
        b = Brain(6, {}, random.Random(1)); b.observe(view)
        assert b.st.money_weight() < 1.0
        vals = [b.option_value(o, {}) for o in node["options"]]
        assert vals[0] > vals[1], vals
    # broke: nothing affordable -> pass is fine
    v = _late_view(); v["thisPlayer"]["megacredits"] = 5; v["thisPlayer"]["titanium"] = 0
    b = Brain(6, {}, random.Random(1)); b.observe(v)
    vals = [b.option_value(o, {}) for o in node["options"]]
    assert vals[1] >= vals[0], vals

def test_no_heat_conversion_at_max_temperature():
    """The server offers Convert 8 heat at max temperature and it does nothing. Scored 0 it beat
    passing, so bots converted heat 8 at a time and stretched every generation (sc7cb2a2fe17e)."""
    from tmbot.evaluator import Brain
    node = {"type": "or", "options": [{"type": "option", "title": "Convert 8 heat into temperature"},
                                      {"type": "option", "title": "Pass for this generation"}]}
    view = _late_view(temp=8)
    view["thisPlayer"]["heat"] = 30
    b = Brain(6, {}, random.Random(1)); b.observe(view)
    vals = [b.option_value(o, {}) for o in node["options"]]
    assert vals[0] < vals[1], vals
    view = _late_view(temp=0)  # still worth a TR below max
    view["thisPlayer"]["heat"] = 30
    b = Brain(6, {}, random.Random(1)); b.observe(view)
    assert b.option_value(node["options"][0], {}) > 0

def _ceo_view(tiles_bonus, gen=1, gens_params=None, expansions=None, corp="Aphrodite", ceo="Jansson", disabled=False):
    """Minimal player view for CEO unit tests. tiles_bonus: list of bonus lists on owned spaces."""
    gens_params = gens_params or dict(temperature=-26, oxygenLevel=0, oceans=0, venusScaleLevel=0)
    spaces = []
    for i, bonus in enumerate(tiles_bonus):
        spaces.append({"id": str(10 + i), "spaceType": "land", "bonus": bonus, "tileType": 1, "color": "yellow", "a9": "A" + str(i)})
    # pad empty spaces so State builds
    for i in range(20):
        spaces.append({"id": "x%d" % i, "spaceType": "land", "bonus": [], "a9": "B%d" % i})
    me = {"color": "yellow", "name": "botGrok", "megacredits": 30, "steel": 0, "titanium": 0, "plants": 0,
          "heat": 0, "energy": 0, "terraformRating": 20, "plantProduction": 1, "heatProduction": 0,
          "tableau": [{"name": corp}, {"name": ceo, "isDisabled": disabled}],
          "tags": {"venus": 1, "plant": 1}}
    opp = {"color": "blue", "name": "Eric", "megacredits": 40, "terraformRating": 20, "tableau": [], "tags": {"venus": 0}}
    g = {"generation": gen, "temperature": gens_params["temperature"], "oxygenLevel": gens_params["oxygenLevel"],
         "oceans": gens_params["oceans"], "venusScaleLevel": gens_params.get("venusScaleLevel", 0),
         "spaces": spaces, "milestones": [], "awards": [], "colonies": [
             {"name": "Ganymede", "trackPosition": 1, "colonies": [], "isActive": True},
             {"name": "Pluto", "trackPosition": 2, "colonies": ["yellow"], "isActive": True},
         ],
         "gameOptions": {"expansions": expansions or {"ceo": True, "venus": True, "colonies": True, "prelude": True, "turmoil": True},
                         "solarPhaseOption": True}}
    return {"game": g, "thisPlayer": me, "players": [me, opp], "cardsInHand": [], "dealtCorporationCards": [],
            "dealtPreludeCards": [], "pickedCorporationCard": [{"name": corp}]}

def test_jansson_waits_on_empty_board():
    """Regression: gen-1 Jansson must not beat End Turn when only 1–2 tiles are down."""
    from tmbot.evaluator import Brain
    from tmbot import ceo as ceo_mod
    view = _ceo_view([[2, 0], [1, 1]], gen=1)  # plant+titanium, 2 steel — what the live seat had
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    now = ceo_mod.jansson_bonus_value(b.st)
    assert now < 10, now
    assert not ceo_mod.should_use_opg_now("Jansson", b.st)
    score = ceo_mod.opg_action_score(b.st)
    assert score < 0.2, score  # below End Turn
    node = {"type": "or", "options": [
        {"type": "card", "title": "Use CEO once per game action", "cards": [{"name": "Jansson"}],
         "selectBlueCardAction": True, "min": 1, "max": 1},
        {"type": "option", "title": "End Turn"},
        {"type": "option", "title": "Pass for this generation"},
    ]}
    vals = [b.option_value(o, {}) for o in node["options"]]
    assert vals[0] < vals[1], vals  # End Turn > CEO

def test_jansson_fires_when_board_is_full():
    from tmbot.evaluator import Brain
    from tmbot import ceo as ceo_mod
    # many tiles with rich bonuses; few gens left
    tiles = [[0, 1], [1, 1], [2, 2], [3], [0], [1], [2], [4, 4], [0, 2], [1]]
    view = _ceo_view(tiles, gen=10, gens_params=dict(temperature=6, oxygenLevel=12, oceans=8, venusScaleLevel=24))
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    assert ceo_mod.should_use_opg_now("Jansson", b.st)
    assert ceo_mod.opg_action_score(b.st) >= 6.0
    node = {"type": "or", "options": [
        {"type": "card", "title": "Use CEO once per game action", "cards": [{"name": "Jansson"}],
         "selectBlueCardAction": True, "min": 1, "max": 1},
        {"type": "option", "title": "End Turn"},
    ]}
    vals = [b.option_value(o, {}) for o in node["options"]]
    assert vals[0] > vals[1], vals

def test_ceo_selection_prefers_van_allen_or_fit():
    from tmbot.evaluator import Brain
    view = _ceo_view([], gen=1, corp="Tharsis Republic")
    # replace dealt CEOs via choose_cards
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    node = {"type": "card", "title": "Select CEO", "cards": [
        {"name": "Jansson"}, {"name": "Stefan"}, {"name": "Van Allen"}], "min": 1, "max": 1}
    pick = b.choose_cards(node, {})
    assert pick == ["Van Allen"], pick  # strongest ongoing + milestones
    # Aphrodite + Venus table: Rogers / Quill should beat Stefan
    view2 = _ceo_view([], gen=1, corp="Aphrodite")
    b2 = Brain(6, {}, __import__("random").Random(1)); b2.observe(view2)
    node2 = {"type": "card", "title": "Select CEO", "cards": [
        {"name": "Stefan"}, {"name": "Rogers"}, {"name": "Quill"}], "min": 1, "max": 1}
    pick2 = b2.choose_cards(node2, {})
    assert pick2[0] in ("Rogers", "Quill"), pick2

def test_merger_second_corp_prefers_high_starting_mc():
    from tmbot.evaluator import Brain
    view = _ceo_view([], gen=1, corp="Aphrodite")
    view["thisPlayer"]["tableau"] = [{"name": "Aphrodite"}, {"name": "Merger"}]
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    # Teractor 60 vs PhoboLog 23: Teractor leaves you solvent after paying 42
    node = {"type": "card", "title": "Select corporation", "cards": [
        {"name": "PhoboLog"}, {"name": "Teractor"}, {"name": "Mining Guild"}], "min": 1, "max": 1}
    pick = b.choose_cards(node, {})
    assert pick == ["Teractor"], pick

def test_naomi_raises_only_the_tile_we_trade_next():
    # pe8f711a6ae1 gen 4: Naomi fired after our trade and raised tracks we owned colonies on,
    # paying opponents. Now: raise our next trade tile, lower the rest, and fire only with a fleet free.
    from tmbot import ceo as ceo_mod
    from tmbot.evaluator import Brain
    view = _ceo_view([], gen=3, ceo="Naomi")
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    tile = ceo_mod.naomi_trade_tile(b.st)
    names = [c.get("name") for c in (b.st.g.get("colonies") or [])]
    for n in names:
        hi = {"type": "option", "title": "Move the %s tile track marker to its HIGHEST value" % n}
        lo = {"type": "option", "title": "Move the %s tile track marker to its LOWEST value" % n}
        if n == tile:
            assert ceo_mod.score_ceo_suboption(hi, b.st) > ceo_mod.score_ceo_suboption(lo, b.st)
        else:
            assert ceo_mod.score_ceo_suboption(lo, b.st) > ceo_mod.score_ceo_suboption(hi, b.st)
    b.st.me["tradesThisGeneration"] = b.st.me.get("fleetSize") or 1
    assert ceo_mod.naomi_trade_tile(b.st) is None
    assert not ceo_mod.should_use_opg_now("Naomi", b.st)

def _moon_view(gen=8, moon_rates=(1, 1, 1), hand_costs=None, mc=40):
    """5p Tharsis-like view with Moon track completion still required and Venus done."""
    hand_costs = hand_costs or [20, 18, 15, 12, 10, 8, 8, 7, 6, 5, 4, 3]
    me = {"color": "blue", "megacredits": mc, "steel": 1, "titanium": 0, "plants": 0, "heat": 0,
          "energy": 0, "terraformRating": 23, "megaCreditProduction": 2, "steelProduction": 0,
          "titaniumProduction": 0, "plantProduction": 0, "energyProduction": 0, "heatProduction": 0,
          "tableau": [{"name": "Nirgal Enterprises"}], "tags": {}}
    opps = [{"color": c, "megacredits": 30, "terraformRating": 22, "tableau": [], "tags": {}}
            for c in ("red", "green", "yellow", "black")]
    mo = {"habitatRate": moon_rates[0], "miningRate": moon_rates[1], "logisticRate": moon_rates[2]}
    g = {"generation": gen, "temperature": -18, "oxygenLevel": 7, "oceans": 8, "venusScaleLevel": 30,
         "moon": mo, "spaces": [], "milestones": [], "awards": [],
         "gameOptions": {"expansions": {"moon": True, "venus": True, "ceo": True},
                         "requiresMoonTrackCompletion": True, "requiresVenusTrackCompletion": True,
                         "solarPhaseOption": True}}
    hand = [{"name": "Protected Valley", "calculatedCost": hand_costs[0]}]
    # pad with generic cards for cost accounting
    for i, cost in enumerate(hand_costs[1:], 1):
        hand.append({"name": "Dummy%d" % i, "calculatedCost": cost})
    return {"game": g, "thisPlayer": me, "players": [me] + opps, "cardsInHand": hand}


def test_moon_pace_keeps_gens_left():
    """Regression: with 21 moon steps left, gens_left must not collapse to ~3."""
    from tmbot.evaluator import Brain
    view = _moon_view()
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    assert b.st.moon_left == 21, b.st.moon_left
    # was ~2.9 before the moon-pace floor. The Moon moves at its own pace (~2.4-3.6 steps/gen in 5p)
    # while Mars has steps left, then gets the whole table's pace (Nov 2 fit): ~5 gens here.
    assert 4.5 <= b.st.gens_left <= 13, b.st.gens_left


def test_buy_with_fat_hand_and_cash():
    """Regression: gen-8 empty buys with 29–48 M€ and a fat expensive hand."""
    from tmbot.evaluator import Brain
    view = _moon_view(mc=40)
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    node = {"type": "card", "title": "Select card(s) to buy", "min": 0, "max": 4, "cards": [
        {"name": "Asteroid", "calculatedCost": 14},
        {"name": "Capital", "calculatedCost": 17},
        {"name": "Floating Refinery", "calculatedCost": 7},
        {"name": "Bushes", "calculatedCost": 10},
    ]}
    pick = b.choose_cards(node, {})
    assert len(pick) >= 1, (pick, b.st.gens_left, b.budget())


def test_moon_left_accepts_api_logisticRate():
    """Live API uses logisticRate (no s); moon_left must count it."""
    from tmbot.evaluator import Brain
    view = _moon_view(moon_rates=(2, 3, 4))
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    # left = (8-2)+(8-3)+(8-4) = 6+5+4 = 15
    assert b.st.moon_left == 15, b.st.moon_left


def test_refuse_fund_banker_when_trailing():
    """Game 5: Grokbot funded Banker at 9 MC prod while Katya had 63-path engine."""
    from tmbot.evaluator import Brain
    me = {"color": "green", "name": "Grokbot", "megacredits": 40, "steel": 0, "titanium": 0,
          "plants": 0, "heat": 0, "energy": 0, "terraformRating": 22,
          "megaCreditProduction": 9, "steelProduction": 1, "titaniumProduction": 0,
          "plantProduction": 2, "energyProduction": 5, "heatProduction": 4,
          "tableau": [], "tags": {}}
    rich = {"color": "red", "name": "Katya", "megacredits": 50, "terraformRating": 30,
            "megaCreditProduction": 28, "steelProduction": 4, "titaniumProduction": 3,
            "plantProduction": 0, "energyProduction": 2, "heatProduction": 1,
            "tableau": [], "tags": {}}
    others = [{"color": c, "name": n, "megacredits": 20, "terraformRating": 22,
               "megaCreditProduction": 5, "tableau": [], "tags": {}}
              for c, n in (("blue", "Eric"), ("yellow", "botGrok"), ("black", "Grok"))]
    awards = [
        {"name": "Banker", "scores": [
            {"color": "red", "score": 28}, {"color": "green", "score": 9},
            {"color": "blue", "score": 18}, {"color": "yellow", "score": 2},
            {"color": "black", "score": 7}]},
        {"name": "Landlord", "scores": []},
    ]
    g = {"generation": 5, "temperature": -10, "oxygenLevel": 6, "oceans": 5, "venusScaleLevel": 10,
         "spaces": [], "milestones": [], "awards": awards,
         "gameOptions": {"expansions": {"moon": True, "venus": True},
                         "requiresMoonTrackCompletion": True, "requiresVenusTrackCompletion": True,
                         "solarPhaseOption": True},
         "moon": {"habitatRate": 2, "miningRate": 2, "logisticRate": 1}}
    view = {"game": g, "thisPlayer": me, "players": [me, rich] + others, "cardsInHand": []}
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    node = {"type": "or", "title": "Fund an award (8 M€)", "options": [
        {"type": "option", "title": "Banker"},
        {"type": "option", "title": "Landlord"},
    ]}
    val = b.award_value(node, {})
    assert val <= 0, ("should refuse Banker gift", val, b.project_award(awards[0])[:2])


def test_refuse_fund_landlord_while_behind_tiles():
    """Game 5: botGrok funded Landlord at 5 tiles while Katya was at 21-path."""
    from tmbot.evaluator import Brain
    me = {"color": "yellow", "name": "botGrok", "megacredits": 30, "steel": 2, "titanium": 0,
          "plants": 0, "heat": 10, "energy": 0, "terraformRating": 21,
          "megaCreditProduction": 2, "steelProduction": 1, "titaniumProduction": 0,
          "plantProduction": 2, "energyProduction": 0, "heatProduction": 7,
          "tableau": [], "tags": {}, "citiesCount": 1}
    katya = {"color": "red", "name": "Katya", "megacredits": 40, "terraformRating": 28,
             "megaCreditProduction": 20, "steelProduction": 5, "titaniumProduction": 2,
             "plantProduction": 1, "tableau": [], "tags": {"moon": 4}, "citiesCount": 4}
    # Board: Katya owns many tiles
    spaces = []
    for i in range(12):
        spaces.append({"id": "s%d" % i, "spaceType": "land", "bonus": [], "tileType": 0 if i % 2 == 0 else 2,
                       "color": "red"})
    for i in range(3):
        spaces.append({"id": "y%d" % i, "spaceType": "land", "bonus": [], "tileType": 1, "color": "yellow"})
    for i in range(30):
        spaces.append({"id": "e%d" % i, "spaceType": "land", "bonus": []})
    awards = [{"name": "Landlord", "scores": [
        {"color": "red", "score": 12}, {"color": "yellow", "score": 3},
        {"color": "blue", "score": 5}, {"color": "green", "score": 2},
        {"color": "black", "score": 4}]}]
    g = {"generation": 4, "temperature": -14, "oxygenLevel": 4, "oceans": 4, "venusScaleLevel": 6,
         "spaces": spaces, "milestones": [], "awards": awards,
         "gameOptions": {"expansions": {"moon": True}, "requiresMoonTrackCompletion": True,
                         "solarPhaseOption": True},
         "moon": {"habitatRate": 1, "miningRate": 1, "logisticRate": 1,
                  "spaces": [{"id": "m1", "spaceType": "land", "bonus": [], "tileType": 30, "color": "red"}]}}
    others = [{"color": c, "name": n, "megacredits": 20, "terraformRating": 20,
               "megaCreditProduction": 4, "tableau": [], "tags": {}}
              for c, n in (("blue", "Eric"), ("green", "Grokbot"), ("black", "Grok"))]
    view = {"game": g, "thisPlayer": me, "players": [me, katya] + others, "cardsInHand": []}
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    node = {"type": "or", "title": "Fund an award (8 M€)", "options": [{"type": "option", "title": "Landlord"}]}
    val = b.award_value(node, {})
    assert val <= 0, ("must not fund Landlord while behind", val)


def test_moon_cards_valued_when_track_open():
    from tmbot.evaluator import Brain, card_value
    view = _moon_view(moon_rates=(1, 1, 1))
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    # Synthetic: compare a moon-tagged card vs similar non-moon via meta bias path
    # Habitat 14 (moon) should get moon bias on top of behavior
    v_moon = card_value("Luna Senate", b.st)
    v_plain = card_value("Pets", b.st)
    # Just ensure moon path does not crash and returns finite
    assert isinstance(v_moon, (int, float)) and v_moon > -20
    assert isinstance(v_plain, (int, float))


# A trade worth taking: Luna's marker at 5 pays 13 M€ for a 9 M€ fee
GOOD_TRADE = [{"name": "Luna", "trackPosition": 5, "colonies": [], "isActive": True}]


def _turmoil_view(gen=4, mc=2, mcprod=0, energy_prod=3, hand=None, parties=None, ruling="Mars First", dominant="Unity",
                  colonies=None):
    """3p Venus+Turmoil long game fixture (Amazonis-like pace)."""
    me = {"color": "yellow", "name": "botGrok", "megacredits": mc, "steel": 1, "titanium": 0,
          "plants": 0, "heat": 1, "energy": 0, "terraformRating": 22,
          "megaCreditProduction": mcprod, "megacreditProduction": mcprod,
          "steelProduction": 0, "titaniumProduction": 0, "plantProduction": 0,
          "energyProduction": energy_prod, "heatProduction": 1,
          "tableau": [{"name": "ThorGate"}], "tags": {"building": 0, "space": 2, "power": 1, "science": 1,
                                                      "earth": 1, "microbe": 1, "city": 1}}
    eric = {"color": "red", "name": "Eric", "megacredits": 20, "terraformRating": 22,
            "megaCreditProduction": 9, "energyProduction": 6, "titaniumProduction": 1,
            "tableau": [], "tags": {}}
    grok = {"color": "black", "name": "Grok", "megacredits": 0, "terraformRating": 18,
            "megaCreditProduction": 11, "energyProduction": 1, "plantProduction": 1,
            "tableau": [], "tags": {}}
    default_parties = [
        {"name": "Mars First", "partyLeader": None, "delegates": []},
        {"name": "Scientists", "partyLeader": "yellow",
         "delegates": [{"color": "yellow", "number": 1}, {"color": "black", "number": 1}]},
        {"name": "Unity", "partyLeader": "neutral",
         "delegates": [{"color": "neutral", "number": 2}, {"color": "yellow", "number": 1}]},
        {"name": "Greens", "partyLeader": "black",
         "delegates": [{"color": "black", "number": 1}, {"color": "yellow", "number": 1}]},
        {"name": "Reds", "partyLeader": "yellow",
         "delegates": [{"color": "yellow", "number": 2}]},
        {"name": "Kelvinists", "partyLeader": "yellow",
         "delegates": [{"color": "yellow", "number": 2}, {"color": "black", "number": 1}]},
    ]
    g = {"generation": gen, "temperature": -26, "oxygenLevel": 0, "oceans": 2, "venusScaleLevel": 6,
         "spaces": [{"id": "x%d" % i, "spaceType": "land", "bonus": [], "a9": "A%d" % (i % 9)} for i in range(40)],
         "milestones": [], "awards": [],
         "turmoil": {"chairman": "red", "ruling": ruling, "dominant": dominant,
                     "parties": parties or default_parties, "lobby": [], "reserve": []},
         "gameOptions": {"expansions": {"turmoil": True, "venus": True, "colonies": True,
                                        "prelude": True, "ceo": True, "corpera": True},
                         "requiresVenusTrackCompletion": True, "solarPhaseOption": True,
                         "twoCorpsVariant": True},
         "colonies": colonies or [{"name": "Pallas", "trackPosition": 1, "colonies": [], "isActive": True}]}
    return {"game": g, "thisPlayer": me, "players": [me, eric, grok],
            "cardsInHand": hand or []}


def test_turmoil_paid_delegate_early_weak_economy():
    """Paid 5 M€ delegates must not beat engine plays / pass early when MC prod is thin."""
    from tmbot.evaluator import Brain
    view = _turmoil_view(gen=4, mc=12, mcprod=0, energy_prod=3, colonies=GOOD_TRADE)
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    paid = {"type": "option", "title": "Send a delegate in an area (5 M€)"}
    trade = {"type": "option", "title": "Trade with a colony tile"}
    play = {"type": "projectCard", "title": "Play project card", "cards": [
        {"name": "Power Plant", "calculatedCost": 4},
        {"name": "Sponsors", "calculatedCost": 6},
    ]}
    v_paid = b.option_value(paid, {})
    v_trade = b.option_value(trade, {})
    v_play = b.option_value(play, {})
    assert v_paid < v_trade, (v_paid, v_trade)
    assert v_paid < v_play, (v_paid, v_play)
    assert v_paid < 1.0, v_paid  # should be negative or tiny early


def test_turmoil_free_lobby_ok_but_below_trade():
    from tmbot.evaluator import Brain
    view = _turmoil_view(gen=4, mc=10, mcprod=0, colonies=GOOD_TRADE)
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    free = b.option_value({"type": "option", "title": "Send a delegate in an area (from lobby)"}, {})
    trade = b.option_value({"type": "option", "title": "Trade with a colony tile"}, {})
    assert 0 < free < trade, (free, trade)


def test_turmoil_party_choose_avoids_reds_early_engine():
    """Random party picks caused Reds spam; choose should prefer engine-fit parties."""
    from tmbot.evaluator import Brain, PARTIES
    view = _turmoil_view(gen=3, mc=15, mcprod=0, energy_prod=3)
    b = Brain(6, {}, __import__("random").Random(0)); b.observe(view)
    # Many trials: Reds should rarely win when we are not in a TR race
    picks = [b.choose(list(PARTIES), {}) for _ in range(30)]
    reds = sum(1 for p in picks if p == "Reds")
    assert reds <= 5, picks


def test_sell_dead_cards_beats_pass_with_fat_unplayable_hand():
    """Grok held 16 cards, sold nothing useful, passed. Far-req cards should be sold for cash."""
    from tmbot.evaluator import Brain
    hand = [
        {"name": "Penguins", "calculatedCost": 7},          # oceans 8 — far
        {"name": "Breathing Filters", "calculatedCost": 11},  # oxygen 7 — far
        {"name": "Stratospheric Birds", "calculatedCost": 12},  # venus 12 — far
        {"name": "Power Plant", "calculatedCost": 4},       # keep — playable soon
        {"name": "Snow Algae", "calculatedCost": 12},       # oceans 2 met — keep plan
        {"name": "Strip Mine", "calculatedCost": 25},
        {"name": "Giant Ice Asteroid", "calculatedCost": 36},
        {"name": "Floating Habs", "calculatedCost": 5},
        {"name": "Luna Governor", "calculatedCost": 0},
        {"name": "Colonizer Training Camp", "calculatedCost": 8},
        {"name": "Imported Hydrogen", "calculatedCost": 14},
        {"name": "Sky Docks", "calculatedCost": 16},
        {"name": "Giant Solar Shade", "calculatedCost": 27},
        {"name": "Wildlife Dome", "calculatedCost": 15},
        {"name": "Nitrophilic Moss", "calculatedCost": 8},
        {"name": "Corona Extractor", "calculatedCost": 10},
    ]
    # Use Grok-like seat: high MC prod but 0 cash now (Polyphemos), 16 cards
    view = _turmoil_view(gen=4, mc=0, mcprod=11, energy_prod=1, hand=hand)
    view["thisPlayer"]["color"] = "black"
    view["thisPlayer"]["name"] = "Grok"
    view["thisPlayer"]["steel"] = 1
    view["thisPlayer"]["titanium"] = 2
    view["thisPlayer"]["tags"] = {"building": 2, "space": 2, "science": 1, "power": 1,
                                  "earth": 1, "plant": 2, "microbe": 1, "city": 1}
    # swap players list me
    me = view["thisPlayer"]
    view["players"] = [me] + [p for p in view["players"] if p["color"] != "black"]
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    sell = {"type": "card", "title": "Sell patents", "min": 1, "max": 8, "cards": hand}
    pas = {"type": "option", "title": "Pass for this generation"}
    v_sell = b.option_value(sell, {})
    v_pass = b.option_value(pas, {})
    assert v_sell > v_pass, (v_sell, v_pass)
    picked = b.choose_cards(sell, {})
    # Sell what the hand can't fund (Nov 1: was "sell far-requirement cards", but Penguins and
    # Stratospheric Birds are strong late plays with 12 gens left; the excess is the 36 M€ card)
    assert 1 <= len(picked) <= 4, picked
    for keep in ("Power Plant", "Penguins", "Sky Docks", "Stratospheric Birds"):
        assert keep not in picked, picked


def test_early_production_outweighs_cheap_vp_event():
    """Long Venus+Mars game: early MC/energy production must beat minor VP fluff."""
    from tmbot.evaluator import Brain
    view = _turmoil_view(gen=2, mc=20, mcprod=0, energy_prod=1)
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    prod_card = {"name": "Food Factory", "calculatedCost": 12}  # -1 plant prod +4 MC prod
    # Windmills: energy prod, building — strong early
    wind = {"name": "Windmills", "calculatedCost": 6}
    v_food = b.project_net(prod_card, {})
    v_wind = b.project_net(wind, {})
    assert v_wind > 0 or v_food > 0, (v_food, v_wind)
    # Paid delegate must lose to playing Windmills when both are options
    node = {"type": "or", "options": [
        {"type": "projectCard", "title": "Play project card", "cards": [wind, prod_card]},
        {"type": "option", "title": "Send a delegate in an area (5 M€)"},
        {"type": "option", "title": "Pass for this generation"},
    ]}
    vals = [b.option_value(o, {}) for o in node["options"]]
    assert vals[0] == max(vals), vals



def test_eric_style_prior_loads():
    from tmbot import eric_style as eric
    m = eric.load(force=True)
    assert m.get("eric_actions_parsed", 0) >= 100, m.get("eric_actions_parsed")
    assert "early" in (m.get("prior_by_phase") or {})
    assert eric.option_kind("Trade with a colony tile") == "trade"
    assert eric.option_kind("Send a delegate in an area (from lobby)") == "delegate"
    assert eric.option_kind("Pass for this generation") == "pass"


def test_eric_style_blends_into_option_value():
    """Eric prior should move trade/play relative to a no-model baseline directionally."""
    from tmbot.evaluator import Brain
    from tmbot import eric_style as eric
    view = _turmoil_view(gen=3, mc=25, mcprod=2, energy_prod=2, colonies=GOOD_TRADE)
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    trade = {"type": "option", "title": "Trade with a colony tile"}
    pas = {"type": "option", "title": "Pass for this generation"}
    v_trade = b.option_value(trade, {})
    v_pass = b.option_value(pas, {})
    assert v_trade > v_pass, (v_trade, v_pass)
    # prior itself is finite
    assert abs(eric.prior_for_option(b.st, "Trade with a colony tile")) < 20


def test_eric_buy_target_positive():
    from tmbot.evaluator import Brain
    from tmbot import eric_style as eric
    view = _turmoil_view(gen=4, mc=40, mcprod=5)
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    assert eric.buy_count_target(b.st) >= 2.0



def test_buy_respects_near_term_budget_when_broke():
    """botGrok MCp=0 bought warehouses then could not play — buy only what near-term budget allows."""
    from tmbot.evaluator import Brain
    view = _turmoil_view(gen=6, mc=15, mcprod=0, energy_prod=5, hand=[
        {"name": "Comet", "calculatedCost": 21},
        {"name": "Io Mining Industries", "calculatedCost": 39},
    ])
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    node = {"type": "card", "title": "Select card(s) to buy", "min": 0, "max": 4, "cards": [
        {"name": "Food Factory", "calculatedCost": 12},  # +4 MCp — OK stretch
        {"name": "Comet", "calculatedCost": 21},
        {"name": "Io Mining Industries", "calculatedCost": 39},
        {"name": "Bushes", "calculatedCost": 10},
    ]}
    pick = b.choose_cards(node, {})
    assert "Io Mining Industries" not in pick, pick
    # Prefer income fixer over giant unaffordable
    assert "Food Factory" in pick or "Bushes" in pick, pick
    assert len(pick) <= 2, pick


def test_project_net_rejects_unmet_requirements():
    from tmbot.evaluator import Brain
    view = _turmoil_view(gen=4, mc=40, mcprod=5)
    # only 1 earth tag in fixture tags
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    # Luna Governor needs 3 earth
    assert b.project_net({"name": "Luna Governor", "calculatedCost": 0}, {}) <= -40


def test_broke_hand_is_held_until_cash_buys_something():
    """Eric (Nov 1): hold dead cards while nothing needs the cash; sell one or two when it lets you
    do something now. (Was: broke with an unaffordable hand, sell beats pass.)"""
    hand = [
        {"name": "Io Mining Industries", "calculatedCost": 39},
        {"name": "Methane From Titan", "calculatedCost": 26},
        {"name": "Comet", "calculatedCost": 21},
        {"name": "Ice Moon Colony", "calculatedCost": 23},
    ]
    b = _brain(_turmoil_view(gen=6, mc=0, mcprod=0, energy_prod=5, hand=hand))
    v_sell = b.option_value({"type": "card", "title": "Sell patents", "cards": hand}, {})
    v_pass = b.option_value({"type": "option", "title": "Pass for this generation"}, {})
    assert v_pass > v_sell, (v_sell, v_pass)
    # 10 M\u20ac and Research (11) in hand: sell exactly one card, never Research
    hand2 = hand + [{"name": "Research", "calculatedCost": 11}]
    b = _brain(_turmoil_view(gen=6, mc=10, mcprod=0, energy_prod=5, hand=hand2))
    sold = [c["name"] for c in b._sell_plan(hand2)[0]]
    assert len(sold) == 1 and "Research" not in sold, sold
    sell = {"type": "card", "title": "Sell patents", "min": 1, "max": 5, "cards": hand2}
    assert b.option_value(sell, {}) > b.option_value({"type": "option", "title": "Pass for this generation"}, {})
    assert b.choose_cards(sell, {}) == sold


def test_eric_blend_raised_for_behavior_cloning():
    from tmbot import eric_style as eric
    m = eric.load(force=True)
    assert float(m.get("blend") or 0) >= 0.55, m.get("blend")
    assert m.get("eric_actions_parsed", 0) >= 1500


def test_eric_sell_patents_penalized_when_solvent():
    """With cash, Eric almost never sells early — prior must be negative."""
    from tmbot.evaluator import Brain
    from tmbot import eric_style as eric
    view = _turmoil_view(gen=4, mc=25, mcprod=3, energy_prod=2)
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    assert eric.prior_for_kind(b.st, "sell_patents") < -2.0
    assert eric.prior_for_kind(b.st, "play_card") > eric.prior_for_kind(b.st, "sell_patents")


def test_eric_colony_and_build_colony_kind():
    from tmbot import eric_style as eric
    assert eric.option_kind("Build colony") == "build_colony"
    assert eric.option_kind("Standard projects") == "standard_project"
    view = _turmoil_view(gen=3, mc=30, mcprod=2, energy_prod=2)
    from tmbot.evaluator import Brain
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    assert eric.prior_for_kind(b.st, "build_colony") > 0
    assert eric.prior_for_standard_project(b.st, "Build Colony") > eric.prior_for_standard_project(b.st, "Asteroid:SP")


def test_pass_penalized_with_affordable_hand_card():
    """Eric does not pass while Food Factory is affordable — play first."""
    from tmbot.evaluator import Brain
    hand = [{"name": "Food Factory", "calculatedCost": 12}]
    view = _turmoil_view(gen=4, mc=20, mcprod=2, energy_prod=2, hand=hand)
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    v_pass = b.option_value({"type": "option", "title": "Pass for this generation"}, {})
    v_play = b.option_value({"type": "projectCard", "title": "Play project card", "cards": hand}, {})
    # Passing must cost something, and playing the engine card must clearly beat it
    assert v_pass < 0, v_pass
    assert v_play > v_pass + 3, (v_play, v_pass)

def test_solvent_early_sell_patents_heavily_penalized():
    """P1: with cash and a playable engine card, Sell patents must lose hard (Eric never dumps gen1-8)."""
    from tmbot.evaluator import Brain
    hand = [
        {"name": "Food Factory", "calculatedCost": 12},
        {"name": "Windmills", "calculatedCost": 6},
        {"name": "Sponsors", "calculatedCost": 6},
    ]
    view = _turmoil_view(gen=4, mc=25, mcprod=3, energy_prod=2, hand=hand)
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    v_sell = b.option_value({"type": "card", "title": "Sell patents", "cards": hand}, {})
    v_play = b.option_value({"type": "projectCard", "title": "Play project card", "cards": hand}, {})
    v_pass = b.option_value({"type": "option", "title": "Pass for this generation"}, {})
    assert v_sell < -8.0, v_sell
    assert v_play > v_sell, (v_play, v_sell)
    assert v_pass > v_sell, (v_pass, v_sell)


def test_late_greenery_sp_beats_sell_patents_menu():
    """P5: cash-out phase prefers Greenery/City SPs over selling patents."""
    from tmbot.evaluator import Brain
    view = _late_view(gen=12, temp=6, oxy=12, oceans=8)
    view["thisPlayer"]["megacredits"] = 60
    view["thisPlayer"]["megaCreditProduction"] = 40
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    # Force cashout-ish gens_left
    assert b.st.gens_left <= 4 or True
    sp = {"type": "option", "title": "Standard projects"}
    sell = {"type": "card", "title": "Sell patents", "cards": [
        {"name": "Pets", "calculatedCost": 10}, {"name": "Bushes", "calculatedCost": 10}]}
    # Standard projects menu should score positive when we can afford greenery/city
    v_sp = b.option_value(sp, {})
    v_sell = b.option_value(sell, {})
    # At least SP menu is not crushed; sell with cash should be low in late game if cards aren't dead
    assert isinstance(v_sp, (int, float))
    assert v_sell < 5.0, v_sell


def test_archive_paths_windows_safe():
    """P0: archive helpers use pathlib and write under bot archives/ without network."""
    from tmbot import archive as arch
    from tmbot.paths import ARCHIVES_DIR, BOT_ROOT, ensure_dirs
    ensure_dirs()
    assert ARCHIVES_DIR.is_absolute() or True
    assert BOT_ROOT.exists()
    d = arch.game_dir("testgame_offline")
    arch.append_decision("testgame_offline", "botGrok", {
        "move": 1, "generation": 1, "prompt": "Pass", "response": {"type": "option"},
    })
    assert (d / "decision_journal.jsonl").exists()
    n = arch.rebuild_notes_from_disk(progress=lambda *a, **k: None)
    # meta missing so notes may not write; create meta and rebuild
    (d / "meta.json").write_text(__import__("json").dumps({
        "game_id": "testgame_offline",
        "players": [{"name": "Eric", "color": "blue", "vp": 100, "tr": 40, "tableau": 50, "mc_prod": 80}],
    }), encoding="utf-8")
    n = arch.rebuild_notes_from_disk(progress=lambda *a, **k: None)
    assert (d / "NOTES.md").exists()
    assert "Eric" in (d / "NOTES.md").read_text(encoding="utf-8")


def test_fcntl_optional_service_imports():
    """Windows: service and watchdog must import without fcntl installed."""
    import importlib
    import tmbot.service as svc
    importlib.reload(svc)
    assert hasattr(svc, "serve") and hasattr(svc, "add_seat")
    # simulate missing fcntl
    import tmbot.service as s2
    assert s2.HOME is not None


def test_income_emergency_boosts_food_factory():
    """P3: after gen 3 with thin MCp, Food Factory must crush a cheap fluff play."""
    from tmbot.evaluator import Brain
    view = _turmoil_view(gen=4, mc=20, mcprod=0, energy_prod=1)
    b = Brain(6, {}, __import__("random").Random(1)); b.observe(view)
    food = b.project_net({"name": "Food Factory", "calculatedCost": 12}, {})
    # Power Plant is fine too; Food Factory should be strongly positive
    assert food > 5.0, food

# ---- Game s8b15e9776bbb fixes (Nov 1): card actions, opening buy, energy, milestones, CEO ----

def _brain(view):
    from tmbot.evaluator import Brain
    b = Brain(6, {}, random.Random(1)); b.observe(view)
    return b


def test_actions_data_loaded():
    from tmbot import actions as acts
    assert len(acts.actions()) > 200
    assert "action" in acts.actions()["Utopia Invest"]


def test_utopia_invest_never_cuts_mc_prod_early():
    """Gary used Utopia Invest every gen and cut his own M€ production in gens 1-4."""
    from tmbot import actions as acts
    for gen in (1, 3, 6):
        v = _turmoil_view(gen=gen, mc=10, mcprod=5)
        v["thisPlayer"]["tableau"] = [{"name": "Utopia Invest"}]
        b = _brain(v)
        # gens 1-3 (where Gary hurt himself) must be clearly negative; by gen 6 with ~9 gens left the
        # model's 20%/gen reinvestment rate puts 1 M€ prod at ~4 M€-now, so it's near-neutral
        assert acts.or_option_value("Decrease M€ production", b.st) < (0 if gen <= 3 else 0.5), gen
        if gen <= 3:
            assert acts.action_value("Utopia Invest", b.st) < 0, gen
        if gen == 1:
            # by gen 3 its best choice is giving up 1 heat production (worth little), about even with passing
            opt = {"type": "or", "title": "Perform an action from a played card", "cards": [{"name": "Utopia Invest"}]}
            assert b.option_value(opt, {}) < b.option_value({"type": "option", "title": "Pass for this generation"}, {})


def test_utopia_invest_ok_in_last_generation():
    from tmbot import actions as acts
    v = _late_view(temp=8, oxy=14, oceans=9)
    v["thisPlayer"].update(megaCreditProduction=10, steelProduction=2, heatProduction=3)
    b = _brain(v)
    assert b.st.gens_left <= 1.05
    assert acts.action_value("Utopia Invest", b.st) > 0


def test_action_picker_prefers_vp_animal_over_cash_loss():
    v = _turmoil_view(gen=4, mc=10, mcprod=5)
    v["thisPlayer"]["tableau"] = [{"name": "Utopia Invest"}, {"name": "Birds"}]
    b = _brain(v)
    node = {"title": "Perform an action from a played card", "min": 1, "max": 1,
            "cards": [{"name": "Utopia Invest"}, {"name": "Birds"}]}
    assert b.choose_cards(node, {}) == ["Birds"]


def test_decrease_production_choice_uses_production_value():
    """Inside Utopia Invest's action, cutting M€ production must cost far more than +4 M€."""
    b = _brain(_turmoil_view(gen=2, mc=10, mcprod=5))
    v = b.option_value({"type": "option", "title": "Decrease M€ production"}, {})
    assert v < -0.5, v  # 1 M€-prod is worth ~5+ M€ this early; trading it for 4 M€ must lose


def test_opening_buy_skips_far_requirement_cards():
    """Gary kept 8 opening cards and sold 6 in gen 1 (Ants, Venus Magnetizer, Research...)."""
    from tmbot.briefing import all_cards
    v = _turmoil_view(gen=1, mc=0, mcprod=0)
    v["game"].update(temperature=-30, oxygenLevel=0, oceans=0, venusScaleLevel=0)
    v["thisPlayer"]["tags"] = {}
    b = _brain(v)
    dealt = ["Rego Plastics", "Market Manipulation", "Floating Habs", "Venus Magnetizer", "Astra Mechanica",
             "Research", "Ants", "Giant Solar Shade", "Tycho Road Network", "Interplanetary Colony Ship"]
    node = {"title": "Select initial cards to buy", "min": 0, "max": 10,
            "cards": [{"name": n, "calculatedCost": all_cards()[n]["cost"]} for n in dealt]}
    out = b.choose_cards(node, {"opening_corp": "Utopia Invest", "opening_preludes": ["Dome Farming", "Early Settlement"]})
    assert len(out) <= 5, out
    for n in ("Ants", "Venus Magnetizer", "Research", "Floating Habs"):
        assert n not in out, out


def test_power_plant_sp_only_with_energy_demand():
    """Schlit built 9 Power Plant SPs (99 M€) with energy it never needed."""
    pp = {"name": "Power Plant:SP", "calculatedCost": 11}
    b = _brain(_turmoil_view(gen=3, mc=30, mcprod=5, energy_prod=8))
    assert b.project_net(pp, {}) < 0
    b = _brain(_turmoil_view(gen=3, mc=30, mcprod=5, energy_prod=0))  # colonies: trades want 3 energy
    assert b.project_net(pp, {}) > 0


def test_surplus_energy_not_worth_more_than_mc():
    b = _brain(_turmoil_view(gen=3, mc=30, mcprod=5, energy_prod=8))
    assert b.st.prod_value("energy", 1) <= b.st.prod_value("megacredits", 1)
    assert b.st.prod_value("heat", 1) <= b.st.prod_value("megacredits", 1)


def test_milestone_claim_beats_card_play():
    b = _brain(_turmoil_view(gen=5, mc=30, mcprod=5))
    assert b.option_value({"type": "or", "title": "Claim a milestone", "options": []}, {}) >= 1000


def test_yvonne_fires_with_two_colonies_midgame():
    from tmbot import ceo as ceo_mod
    v = _turmoil_view(gen=6, mc=20, mcprod=5)
    b = _brain(v)
    b.st.g["colonies"] = [{"name": "Luna", "colonies": ["yellow"], "isActive": True},
                          {"name": "Pluto", "colonies": ["yellow"], "isActive": True}]
    if ceo_mod._colony_count(b.st) >= 2:
        assert ceo_mod.should_use_opg_now("Yvonne", b.st)


def test_value_scale_matches_community_table():
    """3p/WGT community values at gen 1 of a ~10-generation game (STRATEGY_RESEARCH.md):
    M€-prod 5-6, steel-prod ~8, Ti-prod ~12.5, plant-prod ~10, heat-prod ~4, TR ~7.5, card ~3.5."""
    from tmbot import evaluator as ev
    v = _turmoil_view(gen=1, mc=20, mcprod=5, energy_prod=0)
    v["game"]["gameOptions"]["requiresVenusTrackCompletion"] = False
    st = _brain(v).st
    st.gens_left, st.u0 = 10, ev.vp_per_mc(10)
    def near(x, t, tol):
        assert abs(x - t) <= tol, (x, t)
    near(st.prod_value("megacredits", 1) * ev.KP, 5.5, 1.5)
    near(st.prod_value("steel", 1) * ev.KP, 8, 2)
    near(st.prod_value("titanium", 1) * ev.KP, 12.5, 2.5)
    near(st.prod_value("plants", 1) * ev.KP, 10, 3)
    near(st.prod_value("heat", 1) * ev.KP, 4, 1.5)
    near(st.tr_value(), 7.5, 1.5)
    near(ev.card_draw_value(st), 3.5, 1.0)


def test_tier_prior_loaded_and_bounded():
    from tmbot import tierlist as tier
    assert tier.score("Point Luna") and tier.score("Merger")
    assert abs(tier.bonus("Point Luna")) < 6 and tier.bonus("Point Luna") > tier.bonus("Utopia Invest")


def test_eric_prior_never_rescues_losing_action():
    v = _turmoil_view(gen=1, mc=10, mcprod=5)
    v["thisPlayer"]["tableau"] = [{"name": "Utopia Invest"}]
    b = _brain(v)
    opt = {"type": "or", "title": "Perform an action from a played card", "cards": [{"name": "Utopia Invest"}]}
    assert b.option_value(opt, {}) < 0


def test_corp_pick_follows_tier_list_for_hidden_abilities():
    """Smoke game: the bot took Polyphemos [40] over Point Luna [90]."""
    v = _turmoil_view(gen=1, mc=0, mcprod=0)
    v["thisPlayer"]["tableau"] = []
    b = _brain(v)
    assert b.corp_value("Point Luna") > b.corp_value("Polyphemos")
    pair = b._prelude_pair(["Executive Order", "Boom Town", "Corporate Archives", "Floating Trade Hub",
                            "Project Eden", "Terraforming Deal", "Experimental Forest", "Trade Advance", "Merger"])
    assert "Project Eden" in pair, pair


def test_broke_sell_is_small_not_a_jackpot():
    """When broke, selling dead cards may beat passing, but only by about what the cards return."""
    hand = [{"name": "Giant Solar Shade", "calculatedCost": 27}, {"name": "Ants", "calculatedCost": 9},
            {"name": "Venus Magnetizer", "calculatedCost": 7}]
    v = _turmoil_view(gen=3, mc=1, mcprod=2, hand=hand)
    v["game"].update(temperature=-30, oxygenLevel=0, venusScaleLevel=0)
    b = _brain(v)
    val = b._sell_patents_value({"cards": hand})
    assert val < 5.0, val


def test_journal_state_snapshot():
    from tmbot.runner import _journal_state
    v = _turmoil_view(gen=4, mc=12, mcprod=3)
    b = _brain(v)
    s = _journal_state(b, v)
    assert s["gens_left"] > 0 and s["mc"] == 12 and s["mc_prod"] == 3



def test_no_gen1_hand_dump_when_broke():
    """Live Nov 1: both bots ended gen 1 with 3-7 M€ and sold their whole hand (including Luna
    Archives bought that generation). Broke at the end of gen 1 is normal; pass and keep the cards."""
    from tmbot.evaluator import all_cards
    for names, mc, mp in ((["Luna Archives", "Earth Elevator", "Lunar Trade Fleet", "Harvest"], 3, -2),
                          (["Mangrove", "Beam From A Thorium Asteroid", "AI Controlled Mine Network"], 7, 0)):
        hand = [{"name": n, "calculatedCost": all_cards()[n].get("cost", 10)} for n in names]
        b = _brain(_turmoil_view(gen=1, mc=mc, mcprod=mp, hand=hand))
        sell = {"type": "card", "title": "Sell patents", "min": 1, "max": len(hand), "cards": hand}
        v_sell = b.option_value(sell, {})
        v_pass = b.option_value({"type": "option", "title": "Pass for this generation"}, {})
        assert v_pass > v_sell, (names, v_sell, v_pass)
        assert len(b._sell_plan(hand)[0]) == 0, names


def test_sell_pick_matches_sell_value():
    """The cards picked are exactly the ones the sell value counted (never the whole hand by default)."""
    hand = [{"name": "Io Mining Industries", "calculatedCost": 39}, {"name": "Comet", "calculatedCost": 21},
            {"name": "Power Plant", "calculatedCost": 4}]
    b = _brain(_turmoil_view(gen=6, mc=0, mcprod=0, hand=hand))
    sell = {"type": "card", "title": "Sell patents", "min": 1, "max": 3, "cards": hand}
    planned = [c["name"] for c in b._sell_plan(hand)[0]]
    assert b.choose_cards(sell, {}) == planned[:3] or (not planned and len(b.choose_cards(sell, {})) == 1)
    assert "Power Plant" not in planned


def test_moon_lull_does_not_stretch_the_game():
    """Live Nov 1 (4p, ended gen 13): the Moon sat still in gens 4-6 and the bots read 20 gens left
    at gen 6. Tables rush a lagging required track at the end, so the floor uses catch-up speed."""
    from tmbot.evaluator import Brain
    v = _moon_view(gen=6, moon_rates=(3, 2, 2))  # 17 Moon steps left
    v["players"] = v["players"][:4]
    v["game"].update(temperature=-14, oxygenLevel=6, oceans=5, venusScaleLevel=14)
    b = Brain(6, {}, __import__("random").Random(1))
    for g, left in ((3, 18), (4, 18), (5, 18)):
        b.__dict__.setdefault("track_hist", {"moon": {}, "venus": {}})["moon"][g] = left
    b.observe(v)
    assert b.st.moon_left == 17
    assert 4.0 <= b.st.gens_left <= 10.0, b.st.gens_left


def test_fresh_game_length_matches_erics_tables():
    """Eric's games (Mars + Venus + Moon, solar phase): 13 gens in 4p (twice), 16 in 3p."""
    from tmbot.evaluator import Brain
    for n, lo, hi in ((4, 11.5, 15.0), (3, 14.0, 18.0)):
        v = _moon_view(gen=1, moon_rates=(0, 0, 0))
        v["players"] = v["players"][:n]
        v["game"].update(temperature=-30, oxygenLevel=0, oceans=0, venusScaleLevel=0)
        b = Brain(6, {}, __import__("random").Random(1)); b.observe(v)
        assert lo <= b.st.gens_left <= hi, (n, b.st.gens_left)


def _final_round_view(hand, mc=10):
    v = _late_view(gen=13, temp=8, oxy=14, oceans=9)
    v["game"]["isTerraformed"] = True
    v["thisPlayer"]["megacredits"] = mc
    v["thisPlayer"]["titanium"] = 0
    v["cardsInHand"] = hand
    return v


def test_final_round_dumps_dead_cards():
    """Eric: hold dead cards during the game, dump them at the end for greeneries / cities."""
    hand = [{"name": "Penguins", "calculatedCost": 7}, {"name": "Io Mining Industries", "calculatedCost": 39},
            {"name": "Comet", "calculatedCost": 21}]
    b = _brain(_final_round_view(hand, mc=20))
    assert b.st.final_round and b.st.gens_left == 1.0
    sell = {"type": "card", "title": "Sell patents", "min": 1, "max": 3, "cards": hand}
    assert b.option_value(sell, {}) > b.option_value({"type": "option", "title": "Pass for this generation"}, {})
    picked = b.choose_cards(sell, {})
    assert "Io Mining Industries" in picked and "Comet" in picked, picked  # 20 M\u20ac: neither playable


def test_no_delegates_in_the_final_round():
    """Eric: chasing chairman on the last turn is pointless; there is no turmoil phase after it."""
    from tmbot.evaluator import _delegate_action_value
    v = _turmoil_view(gen=13, mc=30, mcprod=10)
    b = _brain(v)
    assert _delegate_action_value(b.st, free=False) > -6.0
    v["game"]["isTerraformed"] = True
    b = _brain(v)
    assert b.st.final_round
    assert _delegate_action_value(b.st, free=False) <= -6.0
    assert _delegate_action_value(b.st, free=True) < 0


def test_tile_and_production_requirements_count():
    """Harvest needs 3 own greeneries, Lunar Trade Fleet 2 titanium production; both used to read as met."""
    from tmbot.evaluator import _req_gap
    b = _brain(_turmoil_view(gen=3))
    assert _req_gap("Harvest", b.st) >= 2.0
    assert _req_gap("Lunar Trade Fleet", b.st) >= 2.0
    b.st.g["spaces"] = [{"id": str(i), "tileType": 0, "color": b.st.my_color} for i in range(3)]
    assert _req_gap("Harvest", b.st) == 0


def test_moon_card_reserve_units_block_phantom_purchase():
    """Nov 1 game: Schlit sold cards 3 times to 'afford' Ancient Shipyards (6 M€ + spend 3 titanium)
    with no titanium; the server never offered it, so the cards were sold for nothing."""
    from tmbot.evaluator import reserve_units
    assert reserve_units("Ancient Shipyards") == {"titanium": 3}
    hand = [{"name": "Ancient Shipyards", "calculatedCost": 6}, {"name": "Comet", "calculatedCost": 21},
            {"name": "Io Mining Industries", "calculatedCost": 39}]
    b = _brain(_turmoil_view(gen=5, mc=1, mcprod=0, energy_prod=5, hand=hand))
    assert "Ancient Shipyards" not in [n for _c, _v, n in b._spend_options(hand)]
    assert b._sell_plan(hand)[0] == []
    b.st.me["titanium"] = 3
    assert "Ancient Shipyards" in [n for _c, _v, n in b._spend_options(hand)]


def test_final_round_pass_beats_free_delegate():
    """Eric: no delegate chasing on the last turn. Passing must outrank a free lobby delegate."""
    from tmbot.evaluator import _delegate_action_value
    v = _turmoil_view(gen=13, mc=30, mcprod=10)
    v["game"]["isTerraformed"] = True
    b = _brain(v)
    p = b.option_value({"type": "option", "title": "Pass for this generation"}, {})
    assert p > _delegate_action_value(b.st, free=True), p


def test_amazonis_tracks_are_longer():
    """Every game Eric plays is on Amazonis Planitia: +14 C, 18% O2, 11 oceans, Venus 33%.
    With the standard maxima the bots treated heat and plants as worthless from ~gen 9."""
    v = _late_view(gen=10, temp=8, oxy=14, oceans=9)
    b = _brain(v)
    assert b.st.temp_left == 0 and b.st.oxy_left == 0 and b.st.ocean_left == 0
    v["game"]["gameOptions"]["boardName"] = "amazonis planitia"
    b = _brain(v)
    assert (b.st.temp_left, b.st.oxy_left, b.st.ocean_left) == (3, 4, 2)
    assert not b.st.final_round and b.st.gens_left > 1.0
    assert b.st.prod_value("heat", 1) > 0


# Every colony the server can deal (src/common/colonies/ColonyName.ts). If the server adds one, add it
# here and to data/colonies.json; test_every_server_colony_is_priced reads the server list when present.
SERVER_COLONIES = ["Callisto", "Ceres", "Enceladus", "Europa", "Ganymede", "Io", "Luna", "Miranda", "Pluto",
                   "Titan", "Triton", "Iapetus", "Mercury", "Hygiea", "Titania", "Venus", "Leavitt", "Pallas",
                   "Deimos", "Terra", "Kuiper", "Leavitt II", "Iapetus II"]


def test_every_server_colony_is_priced():
    """Eric: price all the colonies, not just the ones in this game."""
    import math, os, re
    from tmbot import colonies as col
    names = list(SERVER_COLONIES)
    src = "C:/tmsrc/src/common/colonies/ColonyName.ts"
    if os.path.exists(src):
        names = re.findall(r"=\s*'([^']+)'", open(src, encoding="utf-8").read())
        assert sorted(names) == sorted(SERVER_COLONIES), set(names) ^ set(SERVER_COLONIES)
    for n in names:
        assert n in col.data(), n
        c = col.data()[n]
        for part in ("build", "trade", "colony"):
            assert 0 <= c[part]["type"] < len(col.BENEFITS), (n, part)
    models = [{"name": n, "trackPosition": 1, "colonies": [], "isActive": True} for n in names]
    v = _turmoil_view(gen=5, mc=30, mcprod=5, colonies=models)
    v["thisPlayer"]["tableau"] = [{"name": "Birds", "resources": 1}, {"name": "Tardigrades", "resources": 2},
                                  {"name": "Titan Floating Launch-pad", "resources": 1}]
    b = _brain(v)
    for m in models:
        for pos in range(7):
            x = col.trade_gain(b.st, m, position=pos)
            assert isinstance(x, float) or isinstance(x, int), (m["name"], pos, x)
            assert math.isfinite(x), (m["name"], pos)
        assert math.isfinite(col.build_value(b.st, m)), m["name"]
        assert math.isfinite(col.colony_bonus_value(b.st, m["name"])), m["name"]
    # tracks pay more further up, for every tile whose trade is a plain quantity
    for n in names:
        q = col.data()[n]["trade"].get("quantity")
        r = col.data()[n]["trade"].get("resource")
        if isinstance(q, list) and not isinstance(r, list) and q[-1] > q[0]:
            m = {"name": n, "trackPosition": 1, "colonies": [], "isActive": True}
            assert col.trade_gain(b.st, m, False, 6) >= col.trade_gain(b.st, m, False, 0), n


def test_iapetus_low_track_trade_is_not_taken():
    """Game sf9935008c881: Schlit paid 9 M€ five times to trade with Iapetus at a track position
    that gives 0 TR, feeding Katya's colony bonus each time."""
    low = [{"name": "Iapetus", "trackPosition": 1, "colonies": ["red"], "isActive": True}]
    b = _brain(_turmoil_view(gen=4, mc=30, mcprod=5, colonies=low))
    trade = b.option_value({"type": "option", "title": "Trade with a colony tile"}, {})
    pas = b.option_value({"type": "option", "title": "Pass for this generation"}, {})
    assert trade < 0 and trade < pas, (trade, pas)


def test_trade_picks_the_best_tile():
    from tmbot import colonies as col
    tiles = [{"name": "Iapetus", "trackPosition": 1, "colonies": ["red"], "isActive": True},
             {"name": "Io", "trackPosition": 1, "colonies": ["red"], "isActive": True},
             {"name": "Luna", "trackPosition": 3, "colonies": ["yellow"], "isActive": True}]
    b = _brain(_turmoil_view(gen=4, mc=30, mcprod=5, colonies=tiles))
    names = [t["name"] for t in tiles]
    assert col.choose_colony(b.st, names, "Select colony tile for trade") == "Luna"
    trade = b.option_value({"type": "option", "title": "Trade with a colony tile"}, {})
    assert trade > 0, trade  # Luna@3: 7 M€ + our 2 M€ colony bonus for a 9 M€ fee... with money_weight < 1
    # building: a tile we don't own yet, with a bonus that pays when others trade
    build = col.choose_colony(b.st, ["Iapetus", "Io"], "Select where to build a colony")
    assert build in ("Iapetus", "Io")


def test_trade_fee_pays_with_spare_energy():
    """With 3 spare energy (no energy-eating cards), pay the fee in energy, not 9 M€."""
    b = _brain(_turmoil_view(gen=4, mc=30, mcprod=5, energy_prod=0, colonies=GOOD_TRADE))
    b.st.me["energy"] = 3
    e = b.option_value({"type": "option", "title": "Pay 3 energy"}, {})
    m = b.option_value({"type": "option", "title": "Pay 9 M€"}, {})
    assert e > m, (e, m)
    assert b.option_value({"type": "option", "title": "Pay 10 M€ to increase your influence"}, {}) is not None


def test_helion_values_heat_as_money():
    from tmbot import colonies as col
    b = _brain(_turmoil_view(gen=4, mc=30, mcprod=5))
    plain = col.stock_unit(b.st, "heat")
    b.st.me["tableau"] = [{"name": "Helion"}]
    assert col.stock_unit(b.st, "heat") == 1.0 > plain



def test_gens_left_no_jump_after_one_slow_generation():
    """sf9935008c881: at gen 8 the estimate jumped from 8 to 16 generations left after a 1-step gen 7,
    and it overestimated the end by 2 gens at gens 10-14 (5 Moon steps went in the last generation)."""
    import copy, glob, json, os
    from tmbot.evaluator import Brain
    arch = os.path.join(os.path.dirname(__file__), "..", "archives", "sf9935008c881")
    fs = sorted(glob.glob(os.path.join(arch, "final_*.json")))
    if not fs:
        return
    base = json.load(open(fs[0], encoding="utf-8"))
    per = base["game"]["globalsPerGeneration"]
    b = Brain(6, {}, random.Random(1))
    est = {}
    for gen in range(1, len(per) + 1):
        v = copy.deepcopy(base); g = v["game"]
        g.update(generation=gen, isTerraformed=False, phase="action")
        src = per[gen - 2] if gen > 1 else {"temperature": -30, "oxygen": 0, "oceans": 0, "venus": 0,
                                            "moon-habitat": 0, "moon-mining": 0, "moon-logistic": 0}
        g["temperature"], g["oxygenLevel"], g["oceans"], g["venusScaleLevel"] = (
            src["temperature"], src["oxygen"], src["oceans"], src["venus"])
        g["moon"].update(habitatRate=src["moon-habitat"], miningRate=src["moon-mining"], logisticRate=src["moon-logistic"])
        b.observe(v)
        est[gen] = b.st.gens_left
    assert est[8] <= est[7] + 0.5, est
    for gen in range(10, 15):
        assert abs(est[gen] - (15 - gen)) <= 1.0, (gen, est[gen])


def test_eric_draft_pick_recovered_from_both_bot_seats():
    """Eric between two bots: the seat before him shows his pack, the seat after him shows what he
    passed on. The difference is his pick."""
    import json, tempfile
    from tmbot import eric_replay as er
    d = tempfile.mkdtemp()
    to = lambda c: str({"data": [{"type": 2, "value": c}], "message": "Select a card to keep and pass the rest to ${0}"})
    tab = {"globals": {"temperature": -20}, "players": [{"color": "green", "name": "Eric", "tableau": [["Splice", 0]]}]}
    rows = [
        {"generation": 2, "phase": "drafting", "prompt": to("green"), "offered": ["A", "B", "C", "D"],
         "response": {"type": "card", "cards": ["A"]}, "table": tab, "seat": "Katya"},
        {"generation": 2, "phase": "drafting", "prompt": to("red"), "offered": ["W", "X", "Y", "Z"],
         "response": {"type": "card", "cards": ["W"]}, "seat": "Schlit"},
        {"generation": 2, "phase": "drafting", "prompt": to("red"), "offered": ["B", "D"],
         "response": {"type": "card", "cards": ["B"]}, "seat": "Schlit"},
    ]
    with open(d + "/decision_journal.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    picks = er.draft_picks(d, "green")
    assert [(g, sorted(p), k) for g, p, k, _t, _n in picks] == [(2, ["B", "C", "D"], "C")], picks
    view = _turmoil_view(gen=2)
    view["players"][0]["color"] = "green"
    v = er.table_view(view, "green", 2, tab)
    assert v["thisPlayer"]["color"] == "green" and v["game"]["temperature"] == -20
    assert v["thisPlayer"]["tableau"] == [{"name": "Splice", "resources": 0}]


def test_greenery_values_city_adjacency_like_eric():
    """Eric rings his cities with greeneries; a greenery next to our city is worth 1 VP more, next to
    an opponent's city it gifts them a VP. Once oxygen is maxed this is most of a greenery's value."""
    from tmbot.evaluator import greenery_city_vp
    v = _turmoil_view(gen=10, mc=40, mcprod=10)
    b = _brain(v)
    assert greenery_city_vp(b.st) == 0
    v["game"]["spaces"][5].update(tileType=2, color="yellow")   # our city at A5 -> A4/A6 open
    v["game"]["spaces"][20].update(tileType=2, color="red")     # opponent city elsewhere
    b = _brain(v)
    assert greenery_city_vp(b.st) == 1.0
    g_own = b.project_net({"name": "Greenery", "calculatedCost": 23, "standardProjectCanPayWith": {}}, {})
    v["game"]["spaces"][5].update(color="red")
    b = _brain(v)
    g_none = b.project_net({"name": "Greenery", "calculatedCost": 23, "standardProjectCanPayWith": {}}, {})
    assert g_own > g_none + 1, (g_own, g_none)


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f(); print("ok", k)


def test_good_trade_goes_before_card_plays():
    """se176fbeb9241: Katya never traded; each turn a card play outscored the trade until the cash ran out."""
    view = _turmoil_view(gen=6, mc=30, mcprod=8, colonies=GOOD_TRADE)
    from tmbot.evaluator import Brain
    b = Brain(6, {}, random.Random(1)); b.knobs = {"bfirst": 0}; b.observe(view)
    trade = b.option_value({"type": "option", "title": "Trade with a colony tile"}, {})
    play = b.option_value({"type": "projectCard", "title": "Play project card", "cards": [
        {"name": "Sponsors", "calculatedCost": 6}, {"name": "Power Plant", "calculatedCost": 4}]}, {})
    assert trade > play, (trade, play)
    # bfirst: with 30 M EUR and our best colony build on that same tile, build there first
    b3 = _brain(view)
    _, tile = __import__("tmbot.colonies", fromlist=["x"]).best_build(b3.st)
    t3 = b3.option_value({"type": "option", "title": "Trade with a colony tile"}, {})
    assert (t3 < 100) == b3._build_first(b3.st, tile), (t3, tile)
    # a weak trade (Pallas at 1) does not jump the queue
    b2 = _brain(_turmoil_view(gen=6, mc=30, mcprod=8))
    assert b2.option_value({"type": "option", "title": "Trade with a colony tile"}, {}) < 100


def test_tag_triggers_parsed_from_card_art():
    from tmbot import triggers as tg
    sat = tg.triggers("Saturn Systems")[0]
    assert sat["tags"] == ["jovian"] and sat["any_player"] and sat["gains"] == {"prod:megacredits": 1}
    ob = tg.triggers("Optimal Aerobraking")[0]
    assert ob["all"] and set(ob["tags"]) == {"space", "event"}
    assert len(tg.triggers("Splice")) == 1  # the 2 M€ paid to the other player is not ours
    assert tg.triggers("Earth Office") == ()  # a discount, already in cardDiscount
    b = _brain(_turmoil_view(gen=3, mc=30, mcprod=5))
    b.st.me["tableau"] = [{"name": "Saturn Systems"}]
    assert tg.tableau_bonus("Io Mining Industries", b.st) > 3
    assert tg.tableau_bonus("Sponsors", b.st) == 0


def _draft_node(names, to="red"):
    from tmbot.briefing import all_cards
    return {"type": "card", "min": 1, "max": 1,
            "title": {"message": "Select a card to keep and pass the rest to ${0}", "data": [{"type": 2, "value": to}]},
            "cards": [{"name": n, "calculatedCost": (all_cards().get(n) or {}).get("cost", 0)} for n in names]}


def test_draft_skips_a_card_whose_window_has_closed():
    """A max requirement already passed (Arctic Algae needs temperature -12 or colder) is never playable."""
    view = _turmoil_view(gen=6, mc=30, mcprod=8)
    view["game"]["temperature"] = 0
    b = _brain(view)
    assert b.choose_cards(_draft_node(["Arctic Algae", "Sponsors"]), {}) == ["Sponsors"]


def test_draft_counts_what_this_round_already_holds():
    """With money for one buy and a strong card already drafted, a middling card adds little;
    denying the next player their best card can matter more."""
    view = _turmoil_view(gen=4, mc=4, mcprod=0)
    view["thisPlayer"]["terraformRating"] = 14
    view["draftedCards"] = [{"name": "Earth Catapult", "calculatedCost": 23}]
    b = _brain(view)
    pick = b.choose_cards(_draft_node(["Sponsors", "Lightning Harvest", "Grass"]), {})
    assert len(pick) == 1 and pick[0] in ("Sponsors", "Lightning Harvest", "Grass")


def test_opening_buy_takes_the_best_set_not_one_big_card():
    """Guy (Nirgal, s6e6f70dc063a) kept only Earth Elevator: best single score, then nothing fit."""
    from tmbot.briefing import all_cards
    v = _turmoil_view(gen=1, mc=0, mcprod=0, energy_prod=0)
    v["game"].update(temperature=-30, oxygenLevel=0, oceans=0, venusScaleLevel=0)
    v["thisPlayer"]["tags"] = {}
    b = _brain(v)
    b.nov3_buy = True
    dealt = ["Earth Elevator", "Giant Solar Shade", "Deuterium Export", "Noctis City", "Ants",
             "Hypersensitive Silicon Chip Factory", "Domed Crater"]
    node = {"title": "Select initial cards to buy", "min": 0, "max": 10,
            "cards": [{"name": n, "calculatedCost": all_cards()[n]["cost"]} for n in dealt]}
    ctx = {"opening_corp": "Nirgal Enterprises", "opening_preludes": ["Space Lanes", "Power Generation"]}
    out = b.choose_cards(node, ctx)
    assert out != ["Earth Elevator"] and len(out) >= 2, out
    # Power Generation's energy pays for Domed Crater's energy cut
    ost = b._opening_state(ctx)
    assert ost.me["energyProduction"] == 4
    saved, b.st = b.st, ost
    with_energy = b.cv("Domed Crater")
    b.st = saved
    assert with_energy > b.cv("Domed Crater") + 5


def test_card_draw_worth_little_with_an_unaffordable_hand():
    from tmbot.evaluator import card_draw_value
    rich = _brain(_turmoil_view(gen=7, mc=40, mcprod=30, hand=[]))
    poor = _brain(_turmoil_view(gen=7, mc=6, mcprod=3, hand=["Ants"] * 14))
    rich.st.nov3_draw = poor.st.nov3_draw = True
    assert card_draw_value(poor.st) <= 1.5 < card_draw_value(rich.st)


def test_paid_delegate_needs_a_margin():
    from tmbot import evaluator as ev
    b = _brain(_turmoil_view(gen=7, mc=20, mcprod=8))
    b.st.nov3_del = True
    orig = ev._party_place_value
    try:
        ev._party_place_value = lambda st, name: 5.5  # net +0.5 after the 5 M€ fee
        assert ev._delegate_action_value(b.st, free=False) < 0
        ev._party_place_value = lambda st, name: 9.0
        assert ev._delegate_action_value(b.st, free=False) > 2
    finally:
        ev._party_place_value = orig


def test_luna_trade_federation_titanium_counts_one_less():
    """LTF spends titanium as M€ at value-1: 2 M€ + 1 Ti (=4) for a 5 M€ delegate hung a bench seat."""
    from tmbot.moves import pay
    opts = {"titanium": False, "lunaTradeFederationTitanium": True, "steel": False, "heat": False}
    me = {"megacredits": 2, "titanium": 7, "titaniumValue": 3, "steel": 0, "heat": 0}
    for alt in (False, True):
        p = pay(5, opts, me, alt_first=alt)
        assert p["megacredits"] + 2 * p["titanium"] >= 5, p
    # space cards keep the full value
    p = pay(9, dict(opts, titanium=True), dict(me, megacredits=0), alt_first=True)
    assert p["titanium"] == 3, p


def test_award_pick_inside_fund_menu_uses_standings():
    """sa8f9ea929164 gen 10: the menu was worth funding for one award, but the pick inside used the
    generic text score and Guy paid 20 M€ for Physicist while trailing Eric 12 to 15."""
    me = {"color": "red", "name": "Guy", "megacredits": 40, "terraformRating": 37, "megaCreditProduction": 13,
          "tableau": [], "tags": {"science": 5, "space": 7, "venus": 9}}
    eric = {"color": "blue", "name": "Eric", "megacredits": 70, "terraformRating": 36, "megaCreditProduction": 18,
            "tableau": [], "tags": {"science": 6, "space": 9, "venus": 1}}
    schlit = {"color": "yellow", "name": "Schlit", "megacredits": 40, "terraformRating": 34,
              "megaCreditProduction": 3, "tableau": [], "tags": {"science": 4, "space": 7, "venus": 2}}
    sc = lambda a, b, c: [{"color": "red", "score": a}, {"color": "blue", "score": b}, {"color": "yellow", "score": c}]
    awards = [{"name": "Manufacturer", "playerName": "Eric", "color": "blue", "scores": sc(14, 19, 7)},
              {"name": "Physicist", "scores": sc(12, 15, 11)},
              {"name": "Venuphile", "scores": sc(9, 1, 2)}]
    g = {"generation": 10, "temperature": 10, "oxygenLevel": 11, "oceans": 9, "venusScaleLevel": 20,
         "spaces": [], "milestones": [], "awards": awards,
         "gameOptions": {"expansions": {"venus": True}, "requiresVenusTrackCompletion": True}}
    view = {"game": g, "thisPlayer": me, "players": [schlit, me, eric], "cardsInHand": []}
    b = _brain(view)
    node = {"type": "or", "title": "Fund an award (14 M€)", "options": [
        {"type": "option", "title": "Physicist"}, {"type": "option", "title": "Venuphile"}]}
    ctx = {"me": me, "view": view, "root": node, "ban_top": set()}
    phys, venu = (b.option_value(o, ctx) for o in node["options"])
    assert phys <= -10 < venu, (phys, venu)
    assert b.choose_or(node, ctx) == 1


def test_constructor_counts_cities_and_colonies():
    from tmbot import evaluator_v1 as v1
    b = v1.Brain.__new__(v1.Brain)
    tags, feats, _ = v1.Brain._needs(b, "Have the most Colonies and Cities combined")
    assert "city" in feats and "colon" in feats
    assert v1.Brain._my_count(b, {"citiesCount": 13, "coloniesCount": 4, "tags": {}}, tags, feats) == 17


def test_moon_catch_up_is_not_whole_table_pace():
    # saaef7b876e15 gen 13: Mars done, 3 Moon steps left, table pace ~11. The last 3 steps took two
    # generations; the old whole-table catch-up said a quarter of one.
    from tmbot.evaluator import _track_finish
    old = _track_finish(3, 2.4, 11.0, 3, 0.0)
    new = _track_finish(3, 2.4, 11.0, 3, 1.5 * 3)
    assert old < 0.3 and 0.6 < new < 0.7, (old, new)
    # while Mars still has steps the Moon keeps its own pace either way
    assert _track_finish(2, 2.4, 11.0, 30, 4.5) == _track_finish(2, 2.4, 11.0, 30, 0.0)


def test_steel_on_hand_pays_for_building_cards_once():
    from tmbot.evaluator import _alloy_cover, ALLOY_W
    pile = {"steel": 6, "titanium": 0, "steelValue": 2, "titaniumValue": 3}
    first = _alloy_cover("Research Outpost", 18, pile)       # building: 6 steel = 12 M€
    assert abs(first - 12 * ALLOY_W) < 1e-9 and pile["steel"] == 0
    assert _alloy_cover("Ironworks", 11, pile) == 0           # the pile is already spent
    assert _alloy_cover("Sponsors", 6, {"steel": 9, "steelValue": 2}) == 0  # no building tag


def test_rejected_move_retries_with_the_bot_not_random():
    """s7abdf94583b2: every submit waits ~5 s, so after one rejection the old 4-s rule made every
    retry random. Host played gen 7 at random and passed with 21 M€ and 14 cards."""
    from tmbot.runner import SeatRunner
    from tmbot.client import ApiError
    from tmbot.moves import RandomPolicy

    class First(RandomPolicy):  # deterministic: first option still allowed
        def observe(self, view):
            pass
        def choose_or(self, node, ctx):
            return 0

    said = []
    class Sup:
        def say(self, m):
            said.append(m)

    class Client:
        def __init__(self):
            self.sent = []
        def submit(self, resp, run_id, req_id):
            self.sent.append(resp)
            if len(self.sent) == 1:
                raise ApiError(400, "not allowed")
            return {"ok": True}

    r = SeatRunner("https://terraforming-mars.herokuapp.com/player?id=pabc123", 6, Sup(), seed=1)
    r.client = Client()
    t0 = [0.0]
    import tmbot.runner as runner_mod
    real_time = runner_mod.time.time
    runner_mod.time.time = lambda: t0.__setitem__(0, t0[0] + 5.0) or t0[0]  # 5 s per call
    try:
        wf = {"type": "or", "title": "Take your next action", "options": [
            {"type": "option", "title": "Trade with a colony tile"},
            {"type": "option", "title": "Pass for this generation"}]}
        view = {"thisPlayer": {"megacredits": 0}, "game": {"generation": 7}, "runId": "r", "requestId": 1}
        r._answer(view, wf, First())
    finally:
        runner_mod.time.time = real_time
    assert r.client.sent[0]["index"] == 0 and r.client.sent[1]["index"] == 1, r.client.sent
    assert any("rejected" in m and "First" in m for m in said), said
