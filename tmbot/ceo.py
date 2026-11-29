"""CEO expansion: selection value, OPG timing, and sub-prompt heuristics.

CEOs are either once-per-game (OPG) actions, ongoing effects, or both (e.g. Naomi).
The old evaluator scored every OPG as `10 if gens_left<=2 else 1`, which made the bot
burn Jansson as filler on a near-empty board. This module scores each CEO from its
actual effect and only recommends OPG when current value is near its expected peak
(or the game is ending).
"""
from __future__ import annotations

from .moves import text

# SpaceBonus M€-equivalents (mirrored from evaluator_v1 to avoid import cycles)
BONUS_V = {0: 3, 1: 2, 2: 1.8, 3: 3.5, 4: 0.8, 6: 1, 9: 1}

# Ongoing / OPG catalog. `kind`: "opg" | "ongoing" | "hybrid".
# `base`: setup-pick prior (M€-ish). `compat`: expansion keys that must be on (empty = always).
CEO = {
    "Apollo":   dict(kind="opg", base=14, compat=("moon",),
                     desc="OPG: 3 M€ per Moon tile."),
    "Asimov":   dict(kind="opg", base=16, compat=(),
                     desc="OPG: draw awards, fund one free. Early = more awards."),
    "Bjorn":    dict(kind="opg", base=12, compat=(),
                     desc="OPG: steal (gen+2) M€ from richer players."),
    "Caesar":   dict(kind="opg", base=10, compat=("ares",),
                     desc="OPG: place gen hazard tiles; opponents lose production."),
    "Clarke":   dict(kind="opg", base=18, compat=(),
                     desc="OPG: +1 plant & heat prod; gain plants/heat = prod+4."),
    "Duncan":   dict(kind="opg", base=14, compat=(),
                     desc="OPG: (7-gen) VP + 4*gen M€. Early = VP, late = cash."),
    "Ender":    dict(kind="opg", base=11, compat=(),
                     desc="OPG: discard up to 2*gen cards to draw that many."),
    "Faraday":  dict(kind="ongoing", base=15, compat=(),
                     desc="Ongoing: on a multiple-of-5 tag, pay 3 M€ to draw that tag."),
    "Floyd":    dict(kind="opg", base=16, compat=(),
                     desc="OPG: play a card for 13+2*gen less. Better late / with a fat hand."),
    "Gaia":     dict(kind="opg", base=12, compat=("ares",),
                     desc="OPG: gain Ares adjacency bonuses of all owned Mars tiles."),
    "Gordon":   dict(kind="ongoing", base=20, compat=(),
                     desc="Ongoing: ignore city/greenery placement restrictions; +2 M€ on each."),
    "Greta":    dict(kind="opg", base=17, compat=(),
                     desc="OPG: THIS GEN, +4 M€ per TR raise (max 10). Use before a TR burst."),
    "HAL 9000": dict(kind="opg", base=8, compat=(),
                     desc="OPG: -1 each production → +4 of that resource. Situational."),
    "Huan":     dict(kind="opg", base=14, compat=("colonies",),
                     desc="OPG: +1 trade fleet; opponents cannot trade next gen."),
    "Ingrid":   dict(kind="opg", base=16, compat=(),
                     desc="OPG: THIS GEN, draw a card for each Mars tile you place. Use before a tile burst."),
    "Jansson":  dict(kind="opg", base=14, compat=(),
                     desc="OPG: re-gain placement bonuses under your Mars tiles. Wait for a full board."),
    "Karen":    dict(kind="opg", base=15, compat=("prelude",),
                     desc="OPG: draw gen Preludes, play one. Better mid/late."),
    "Lowell":   dict(kind="opg", base=13, compat=(),
                     desc="OPG: pay 8 M€, draw 3 CEOs, play one (replaces Lowell)."),
    "Maria":    dict(kind="opg", base=15, compat=("colonies",),
                     desc="OPG: draw gen colony tiles, put one in play and colonize free."),
    "Musk":     dict(kind="opg", base=12, compat=(),
                     desc="OPG: discard Earth cards → that many space cards + titanium + 6."),
    "Naomi":    dict(kind="hybrid", base=18, compat=("colonies",),
                     desc="Ongoing: +2 energy +3 M€ on colony. OPG: set each track high or low."),
    "Neil":     dict(kind="hybrid", base=14, compat=("moon",),
                     desc="Ongoing moon tags; OPG: +M€ prod = lowest Moon rate."),
    "Oscar":    dict(kind="hybrid", base=14, compat=("turmoil",),
                     desc="Ongoing +1 influence; OPG: become Chairman."),
    "Petra":    dict(kind="opg", base=16, compat=("turmoil",),
                     desc="OPG: replace Neutral delegates with yours; 3 M€ each; place 3 Neutrals."),
    "Quill":    dict(kind="opg", base=14, compat=("venus",),
                     desc="OPG: +2 floaters on each floater card, +2 any; 1 M€ per 2 added."),
    "Rogers":   dict(kind="opg", base=15, compat=("venus",),
                     desc="OPG: THIS GEN ignore Venus reqs; Venus tags cost 3 less."),
    "Ryu":      dict(kind="opg", base=10, compat=(),
                     desc="OPG: swap up to gen+2 production between two resources."),
    "Shara":    dict(kind="opg", base=12, compat=("pathfinders",),
                     desc="OPG: choose a planet tag; count as 2 of it; gain track M€."),
    "Stefan":   dict(kind="opg", base=8, compat=(),
                     desc="OPG: sell any hand cards for 3 M€ each. Emergency cash."),
    "Tate":     dict(kind="opg", base=13, compat=(),
                     desc="OPG: name a tag; reveal until 5; buy up to 2."),
    "Ulrich":   dict(kind="opg", base=16, compat=(),
                     desc="OPG: 4 M€ per ocean placed (15 if oceans done). Mid/late."),
    "Van Allen": dict(kind="ongoing", base=22, compat=(),
                      desc="Ongoing: milestones cost 0; +3 M€ whenever any milestone is claimed."),
    "Will":     dict(kind="opg", base=14, compat=("venus",),
                     desc="OPG: +2 animals, microbes, floaters, wild on your cards."),
    "Xavier":   dict(kind="opg", base=14, compat=("prelude",),
                     desc="OPG: gain 2 wild tags THIS GEN."),
    "Xu":       dict(kind="opg", base=14, compat=("venus",),
                     desc="OPG: 2 M€ per Venus tag in play; +8 if you lead Venus tags."),
    "Yvonne":   dict(kind="opg", base=15, compat=("colonies",),
                     desc="OPG: gain all your colony bonuses twice. Wait for colonies."),
    "Zan":      dict(kind="hybrid", base=12, compat=("turmoil",),
                     desc="Ongoing anti-Reds; OPG: dump all delegates into Reds for 1 M€ each."),
}


def _expansions(st):
    go = (st.g.get("gameOptions") or {})
    ex = go.get("expansions") or {}
    if isinstance(ex, dict):
        return {k for k, v in ex.items() if v}
    return set(ex or [])


def _my_ceo(st):
    """Return (name, card_dict) for our CEO in tableau, if any and not already spent."""
    for c in st.me.get("tableau") or []:
        name = c.get("name")
        if name in CEO:
            return name, c
    return None, None


def _owned_mars_spaces(st):
    me = st.my_color
    out = []
    for s in (st.g.get("spaces") or []):
        if s.get("color") != me:
            continue
        if s.get("spaceType") in ("colony", "moon"):
            continue
        if s.get("tileType") is None and not s.get("bonus"):
            continue
        out.append(s)
    return out


def jansson_bonus_value(st):
    """M€-equivalent of placement bonuses currently under our Mars tiles."""
    total = 0.0
    for s in _owned_mars_spaces(st):
        for b in s.get("bonus") or []:
            total += BONUS_V.get(b, 1.0)
    return total


def _tile_count(st):
    return len(_owned_mars_spaces(st))


def _hand_names(st):
    return [c.get("name") for c in (st.view.get("cardsInHand") or []) if c.get("name")]


def _tag_count(st, tag, all_players=False):
    total = 0
    players = st.view.get("players") if all_players else [st.me]
    for p in players or []:
        tags = p.get("tags") or {}
        if isinstance(tags, dict):
            total += tags.get(tag, 0) or 0
    return total


def _floater_cards(st):
    n = 0
    for c in st.me.get("tableau") or []:
        # server may expose resourceType on some views; fall back to name heuristics via behaviors
        if c.get("resourceType") == "Floater" or "floater" in str(c.get("name", "")).lower():
            n += 1
    return n


def _colony_count(st):
    me = st.my_color
    n = 0
    for col in st.g.get("colonies") or []:
        for owner in col.get("colonies") or []:
            if owner == me or owner == st.me.get("name"):
                n += 1
    # PlayerView often stores color strings in colonies[]
    if n == 0:
        for col in st.g.get("colonies") or []:
            for owner in col.get("colonies") or []:
                if owner == me:
                    n += 1
    return max(n, st.me.get("coloniesCount") or 0)


def current_opg_value(name, st):
    """Estimate M€-now value of firing this CEO's OPG *right now*."""
    gen = st.g.get("generation", 1)
    me = st.me
    if name == "Jansson":
        return jansson_bonus_value(st)
    if name == "Ulrich":
        oceans = st.g.get("oceans", 0)
        return 15.0 if oceans >= getattr(st, "max", {}).get("oceans", 9) else 4.0 * oceans
    if name == "Clarke":
        pp = (me.get("plantProduction") or 0) + 1
        hp = (me.get("heatProduction") or 0) + 1
        # +1 plant & heat prod for remaining gens, plus stock = new_prod + 4
        return (pp + 4) * 1.6 + (hp + 4) * 0.8 + 2.0 * max(1.0, st.gens_left) * 2.0
    if name == "Duncan":
        vp = max(0, 7 - gen)
        mc = 4 * gen
        return vp * st.vp_value() + mc
    if name == "Bjorn":
        richer = sum(1 for p in st.opps if (p.get("megaCredits") or p.get("megacredits") or 0) > (me.get("megacredits") or 0))
        return richer * (gen + 2)
    if name == "Apollo":
        moon_tiles = sum(1 for s in (st.g.get("spaces") or []) if s.get("spaceType") == "moon" and s.get("tileType") is not None)
        # also moon spaces may use board moon
        mo = st.g.get("moon") or {}
        return 3.0 * max(moon_tiles, (mo.get("habitatRate") or 0) + (mo.get("miningRate") or 0) + (mo.get("logisticsRate") or 0))
    if name == "Asimov":
        return 8.0 + max(1, 10 - gen) * 1.5  # free award + choice; better early
    if name == "Floyd":
        discount = 13 + 2 * gen
        hand = st.view.get("cardsInHand") or []
        if not hand:
            return 2.0
        # value of playing the best unaffordable-ish card at a discount
        return min(discount, 20) * 0.7 + 3.0
    if name == "Greta":
        # value if we expect to raise TR this generation
        expected_tr = min(10, 1 + (1 if st.temp_left else 0) + (1 if st.oxy_left else 0) + (1 if st.ocean_left else 0))
        return 4.0 * expected_tr
    if name == "Ingrid":
        expected_tiles = min(4, 1 + (1 if st.ocean_left else 0) + 1)
        return expected_tiles * 3.5
    if name == "Rogers":
        venus_hand = sum(1 for c in (st.view.get("cardsInHand") or []) if "venus" in str(c).lower())
        return 5.0 + 3.0 * max(1, venus_hand)
    if name == "Xavier":
        return 8.0 + 2.0 * min(3.0, st.gens_left)  # 2 wild tags this gen
    if name == "Karen":
        return 6.0 + 3.0 * min(gen, 6)
    if name == "Maria":
        return 8.0 + 2.0 * min(gen, 5)
    if name == "Musk":
        from .briefing import all_cards
        earth = sum(1 for n in _hand_names(st) if "earth" in (all_cards().get(n) or {}).get("tags", []))
        return earth * 4.0 + 6.0  # redraw space + titanium + 6
    if name == "Stefan":
        return 3.0 * len(_hand_names(st)) * 0.4  # only dead cards are worth selling; dampen
    if name == "Ender":
        return min(2 * gen, len(_hand_names(st))) * 2.0
    if name == "Quill":
        fc = max(1, _floater_cards(st))
        added = 2 * fc + 2
        return added * 1.5 + added / 2  # floater value + M€
    if name == "Will":
        return 12.0  # 8 resources across types
    if name == "Xu":
        vt = _tag_count(st, "venus", all_players=True)
        mine = _tag_count(st, "venus")
        opp_v = 0
        for p in st.opps or []:
            tags = p.get("tags") or {}
            if isinstance(tags, dict):
                opp_v = max(opp_v, tags.get("venus", 0) or 0)
        lead = 8.0 if mine >= opp_v and mine > 0 else 0.0
        return 2.0 * vt + lead
    if name == "Yvonne":
        return 6.0 * max(1, _colony_count(st))
    if name == "Naomi":
        # OPG: reposition tracks — ~3 M€ equivalent per active colony we can exploit
        cols = [c for c in (st.g.get("colonies") or []) if c.get("isActive", True)]
        return 3.0 * max(1, len(cols))
    if name == "Oscar":
        return 6.0 + (3.0 if (st.g.get("turmoil") or {}).get("ruling") else 0)
    if name == "Petra":
        turmoil = st.g.get("turmoil") or {}
        neut = 0
        for p in turmoil.get("parties") or []:
            for d in p.get("delegates") or []:
                if d in ("NEUTRAL", "Neutral", "") or (isinstance(d, dict) and d.get("color") == "NEUTRAL"):
                    neut += 1
            # delegates often {color: count} or list of colors
            if isinstance(p.get("delegates"), dict):
                neut += p["delegates"].get("NEUTRAL", 0) or p["delegates"].get("neutral", 0) or 0
        return max(6.0, 3.0 * neut)
    if name == "Zan":
        avail = me.get("availableDelegates") or me.get("lobbyDelegates") or 7
        if isinstance(avail, list):
            avail = len(avail)
        return max(3.0, float(avail or 5))
    if name == "Neil":
        mo = st.g.get("moon") or {}
        lowest = min(mo.get("habitatRate") or 0, mo.get("miningRate") or 0, mo.get("logisticsRate") or 0) if mo else 0
        return lowest * max(1.0, st.gens_left)
    if name == "Huan":
        return 8.0 + 4.0  # deny trades + fleet
    if name == "Gaia":
        return 2.0 * _tile_count(st)
    if name == "Lowell":
        return 10.0 if (me.get("megacredits") or 0) >= 8 else -5.0
    if name == "HAL 9000":
        # usually poor unless desperate for stock
        return 4.0
    if name == "Ryu":
        return 5.0
    if name == "Tate":
        return 8.0
    if name == "Shara":
        return 8.0
    if name == "Caesar":
        return 3.0 * gen
    # default OPG prior
    return CEO.get(name, {}).get("base", 8) * 0.5


def future_opg_value(name, st):
    """Expected OPG value if we wait toward a more natural peak."""
    gen = st.g.get("generation", 1)
    G = st.gens_left
    if name == "Jansson":
        now = jansson_bonus_value(st)
        # expect ~1.2 more tiles/gen while engine runs, ~2.5 M€ bonus each
        more = 2.5 * 1.2 * max(0.0, min(G - 1.0, 5.0))
        return now + more
    if name == "Ulrich":
        oceans = st.g.get("oceans", 0)
        omax = getattr(st, "max", {}).get("oceans", 9)
        if oceans >= omax:
            return 15.0
        # oceans will fill; peak just before the last ocean or at 9→15
        return max(4.0 * oceans, min(36.0, 4.0 * (oceans + min(G, omax - oceans))), 15.0)
    if name == "Duncan":
        # compare early VP-heavy vs late cash-heavy; take best over remaining gens
        best = current_opg_value(name, st)
        for dg in range(0, int(min(G, 6)) + 1):
            g2 = gen + dg
            best = max(best, max(0, 7 - g2) * st.vp_value() + 4 * g2)
        return best
    if name == "Asimov":
        return 8.0 + max(1, 10 - gen) * 1.5  # strictly better earlier
    if name == "Floyd":
        return min(13 + 2 * (gen + max(0, int(G) - 1)), 25) * 0.7 + 3.0
    if name == "Yvonne":
        # at most one more colony is a realistic wait (game s8b15e9776bbb: waiting for two
        # more meant Yvonne only fired in the final generation)
        return 6.0 * max(1, _colony_count(st) + (1 if G >= 3 else 0))
    if name == "Greta":
        return 4.0 * min(10, 3 + int(G // 2))  # bigger TR turns later
    if name == "Ingrid":
        return 3.5 * min(5, 2 + int(G // 2))
    if name == "Clarke":
        # production gift compounds; slightly better with some plant/heat engine already
        return current_opg_value(name, st) * (1.0 + 0.05 * max(0, 4 - gen))
    # default: mild growth of current
    cur = current_opg_value(name, st)
    return cur * (1.0 + 0.08 * min(G, 4))


def should_use_opg_now(name, st):
    """True when firing OPG now is close to peak (or the game is ending)."""
    info = CEO.get(name) or {}
    if info.get("kind") == "ongoing":
        return False  # no OPG
    cur = current_opg_value(name, st)
    fut = max(cur, future_opg_value(name, st))
    G = st.gens_left
    if name == "Naomi":
        # pe8f711a6ae1 gen 4: fired after our trade, raising tracks for the opponents' trades.
        # A high track only pays whoever trades next, so fire right before our own trade.
        return naomi_trade_tile(st) is not None
    # force before the game ends if still positive
    if G <= 2.0 and cur >= 3.0:
        return True
    if G <= 1.2 and cur > 0:
        return True
    # a once-per-game action that is never used is worth nothing: fire once the end is in sight
    if G <= 4.0 and cur >= 6.0:
        return True
    # THIS-GENERATION activators: use at start of a productive gen, not as filler
    if name in ("Greta", "Ingrid", "Rogers", "Xavier"):
        return cur >= 8.0 and G >= 1.5
    if name == "Yvonne":
        return _colony_count(st) >= 2 or (G <= 4.0 and cur >= 6.0)
    # Jansson / Yvonne / Ulrich: wait for board development
    if name in ("Jansson", "Yvonne", "Gaia", "Ulrich"):
        if cur < 6.0 and G > 2.5:
            return False
        return cur >= 0.75 * fut and cur >= 6.0
    # early-preferring
    if name in ("Asimov", "Duncan") and gen_prefer_early(name, st):
        return cur >= 0.85 * fut
    return cur >= 0.8 * fut and cur >= 5.0


def gen_prefer_early(name, st):
    gen = st.g.get("generation", 1)
    if name == "Asimov":
        return gen <= 4
    if name == "Duncan":
        # VP side prefers gen <= 3; cash side prefers late — current_opg already encodes
        return True
    return False


def opg_action_score(st):
    """Score for the top-level 'Use CEO once per game action' option.

    Positive and competitive only when we should fire now. Otherwise below End Turn (0.2)
    so the bot waits instead of burning the OPG as filler.
    """
    name, card = _my_ceo(st)
    if not name:
        return -2.0
    if card.get("isDisabled"):
        return -5.0
    info = CEO.get(name) or {}
    if info.get("kind") == "ongoing":
        return -5.0  # shouldn't appear
    cur = current_opg_value(name, st)
    if should_use_opg_now(name, st):
        # competitive with real plays; never below a clear "this is worth doing"
        return max(cur, 6.0)
    # waiting: stay below End Turn (0.2) and Pass(~0) so we don't burn it
    return -1.5


def select_value(name, st, ctx=None):
    """Value of keeping this CEO at setup (and fit with corp / preludes / hand)."""
    info = CEO.get(name)
    if not info:
        return 3.0
    ex = _expansions(st)
    for need in info.get("compat") or ():
        if need not in ex and need not in {k for k, v in ((st.g.get("gameOptions") or {}).get("expansions") or {}).items() if v}:
            # soft penalty if expansion missing (card usually wouldn't be dealt)
            pass
    v = float(info.get("base", 10))
    # Fit with corporations already chosen / in pool context
    corps = []
    if ctx:
        # initialCards: sibling responses may not be known; look at dealt / picked
        pass
    view = st.view
    picked = view.get("pickedCorporationCard") or []
    if isinstance(picked, dict):
        corps = [picked.get("name")]
    elif isinstance(picked, list):
        corps = [c.get("name") if isinstance(c, dict) else c for c in picked]
    for c in view.get("dealtCorporationCards") or []:
        pass
    tableau_corps = [c.get("name") for c in (st.me.get("tableau") or []) if c.get("name")]
    corps = [c for c in (corps + tableau_corps) if c]

    def has(*names):
        return any(n in corps for n in names)

    # Synergy bumps
    if name == "Jansson" and has("Mining Guild", "Tharsis Republic", "Lakefront Resorts", "Philares", "Factorum"):
        v += 6
    if name == "Jansson" and has("Aphrodite"):  # Venus plant corp: fewer Mars tiles early
        v -= 2
    if name == "Van Allen":
        v += 4  # milestones always strong
    if name == "Gordon":
        v += 3
    if name == "Naomi" and "colonies" in ex:
        v += 4
        if has("Poseidon", "Aridor", "Polyphemos"):
            v += 3
    if name == "Yvonne" and "colonies" in ex:
        v += 3
    if name in ("Rogers", "Quill", "Xu", "Will") and "venus" in ex:
        v += 2
        if has("Aphrodite", "Celestic", "Morning Star Inc."):
            v += 4
    if name in ("Oscar", "Petra", "Zan") and "turmoil" in ex:
        v += 3
    if name == "Greta":
        v += 2  # TR-heavy tables
    if name == "Ingrid":
        v += 2
    if name == "Clarke":
        v += 2
    if name == "Ulrich":
        v += 1
    # Preludes in hand / dealt
    preludes = [c.get("name") if isinstance(c, dict) else c for c in (view.get("dealtPreludeCards") or [])]
    preludes += [c.get("name") for c in (st.me.get("tableau") or [])]
    if name == "Jansson" and any(p in ("Experimental Forest", "Early Settlement", "Self-Sufficient Settlement", "Great Aquifer", "Polar Industries") for p in preludes):
        v += 3
    if name == "Karen" and "prelude" in ex:
        v += 2
    return v


def naomi_trade_tile(st):
    """The tile we would trade with next if its track were at the top, or None when we have no
    fleet free this generation or no trade there would pay."""
    from . import colonies as col
    if (st.me.get("fleetSize") or 0) <= (st.me.get("tradesThisGeneration") or 0):
        return None
    fee = min([c for c, _ in col.fee_options(st)] or [99])
    best, name = 0.0, None
    for m in col.tradeable(st):
        v = col.trade_gain(st, m, position=col.MAX_TRACK) - fee
        if v > best:
            best, name = v, m.get("name")
    return name


def want_highest_track(title_l, st):
    """Naomi: raise only the tile we are about to trade with; push every other track down.
    Owning a colony there doesn't matter: the colony bonus is paid at any track position,
    while a high track pays whoever trades next."""
    tile = (naomi_trade_tile(st) or "").lower()
    return bool(tile) and tile in title_l


def score_ceo_suboption(o, st):
    """Score nested CEO prompts (Naomi high/low, etc.)."""
    t = text(o.get("title")).lower()
    if "highest" in t or "lowest" in t:
        want_high = want_highest_track(t, st)
        if "highest" in t:
            return 5.0 if want_high else 1.0
        if "lowest" in t:
            return 5.0 if not want_high else 1.0
    return None
