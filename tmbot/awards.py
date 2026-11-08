"""Award scores as the server computes them, and how fast each player's score grows.

Growth rates were fitted on 11 archived live games (players' scores at gens 4-11 vs their final
scores): engine income predicts the rest of the game better than a player's pace so far, because
engines accelerate. Eric's Innovator score grew 9.2 a generation after mid-game against a linear
pace of about 2.6; the bots grew 3.7 (they sell cards and play fewer).
"""
from .briefing import all_cards

CITY_TILES = (2, 3, 20, 37, 43)  # city, Capital, ocean city, Red City, New Holland (server TileType)
_STD = ("megacredits", "steel", "titanium", "plants", "energy", "heat")


def _mcprod(p):
    return p.get("megaCreditProduction") or p.get("megacreditProduction") or 0


def income(p):
    """Rough M€-equivalent income per generation (same weights as evaluator.engine_income)."""
    return (_mcprod(p) + p.get("terraformRating", 20) + 1.8 * (p.get("steelProduction") or 0)
            + 2.6 * (p.get("titaniumProduction") or 0) + 1.6 * (p.get("plantProduction") or 0)
            + 0.8 * (p.get("energyProduction") or 0) + 0.5 * (p.get("heatProduction") or 0))


def _ctype(name):
    return (all_cards().get(name) or {}).get("type")


def _tab(p):
    out = []
    for x in p.get("tableau") or []:
        if isinstance(x, (list, tuple)):
            out.append((x[0], x[1] if len(x) > 1 else 0))
        elif isinstance(x, dict):
            out.append((x.get("name"), x.get("resources") or 0))
        else:
            out.append((x, 0))
    return out


def _tag(p, *ks):
    t = p.get("tags") or {}
    return float(sum(t.get(k) or 0 for k in ks))


def _tiles(g, p, types=None, moon=False):
    col = p.get("color")
    sp = ((g.get("moon") or {}).get("spaces") or []) if moon else (g.get("spaces") or [])
    return float(sum(1 for s in sp if s.get("color") == col and s.get("tileType") is not None
                     and (types is None or s.get("tileType") in types)))


def score(g, p, name):
    """Award score for player `p`, or None when the award isn't modelled here."""
    n = (name or "").lower()
    if n == "innovator":
        return float(sum(1 for c, _ in _tab(p) if _ctype(c) in ("automated", "active"))) + _tag(p, "event")
    if n == "a. manufacturer":
        return float(sum(1 for c, _ in _tab(p) if _ctype(c) == "active"))
    if n == "physicist":
        return _tag(p, "science", "space")
    if n == "scientist":
        return _tag(p, "science")
    if n == "space baron":
        return _tag(p, "space")
    if n == "venuphile":
        return _tag(p, "venus")
    if n == "full moon":
        return _tag(p, "moon")
    if n in ("contractor", "builder"):
        return _tag(p, "building")
    if n == "collector":
        std = sum(1 for k in _STD if (p.get(k) or 0) > 0)
        kinds = set()
        for c, r in _tab(p):
            if (r or 0) > 0:
                kinds.add((all_cards().get(c) or {}).get("resourceType") or c)
        return float(std + len(kinds))
    if n == "constructor":
        return float(p.get("coloniesCount") or 0) + _tiles(g, p, CITY_TILES)
    if n == "manufacturer":
        return float((p.get("steelProduction") or 0) + (p.get("heatProduction") or 0))
    if n == "industrialist":
        return float((p.get("steel") or 0) + (p.get("steelProduction") or 0) + (p.get("energyProduction") or 0))
    if n == "botanist":
        return float(p.get("plantProduction") or 0)
    if n == "banker":
        return float(_mcprod(p))
    if n == "miner":
        return float((p.get("steel") or 0) + (p.get("titanium") or 0))
    if n == "thermalist":
        return float(p.get("heat") or 0)
    if n == "landlord":
        return _tiles(g, p) + _tiles(g, p, moon=True)
    if n == "lunar magnate":
        return _tiles(g, p, moon=True)
    if n == "cultivator":
        return _tiles(g, p, (0,))
    return None


# Score gained per remaining generation: a*income + b*(score so far / generations played) + c.
# (fit on the live archives; sd of the per-generation rate in brackets)
_FIT = {
    "innovator": (0.086, 0.73, -0.27),    # (2.2)
    "physicist": (0.038, 0.46, -0.29),    # (1.06)
    "a. manufacturer": (0.036, 0.0, 0.30),  # (0.94)
    "space baron": (0.019, 0.35, 0.05),   # (0.67)
    "contractor": (0.028, 0.41, -0.38),   # (0.83)
    "builder": (0.028, 0.41, -0.38),
    "scientist": (0.021, 0.0, -0.23),     # (0.63)
    "venuphile": (0.007, 0.0, 0.21),      # (0.36)
    "full moon": (0.005, 0.0, 0.30),      # (0.39)
    "manufacturer": (0.003, 0.65, 0.18),  # (0.74) steel + heat production
    "industrialist": (0.0, 0.39, 0.95),   # (2.6) steel stock swings a lot
    "botanist": (0.022, 0.0, -0.53),      # (0.78)
    "banker": (0.149, 0.84, -2.85),       # (4.1)
}
_SD = {"innovator": 2.2, "physicist": 1.06, "a. manufacturer": 0.94, "space baron": 0.67,
       "contractor": 0.83, "builder": 0.83, "scientist": 0.63, "venuphile": 0.36, "full moon": 0.39,
       "manufacturer": 0.74, "industrialist": 2.6, "botanist": 0.78, "banker": 4.1}


def growth(p, name, cur, gen):
    """Expected score gained per generation for the rest of the game, or None if not fitted."""
    f = _FIT.get((name or "").lower())
    if not f:
        return None
    a, b, c = f
    return max(0.0, a * income(p) + b * cur / max(0.5, gen - 0.5) + c)


def rate_sd(name):
    return _SD.get((name or "").lower(), 0.7)
