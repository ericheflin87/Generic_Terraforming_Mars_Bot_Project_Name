"""Placing tiles on The Moon (rules/moon.md).

The Mars placement code only knows Mars spaces, so Moon tiles went on whichever legal space came
first: placement bonuses (steel, titanium, cards) and road adjacency were ignored. Endgame scoring:
1 VP per road; mines and habitats score 1 VP per adjacent road (anyone's road).

Moon spaces come in the game view as game.moon.spaces with the same fields as Mars (id m01..m37,
spaceType land / lunar_mine / colony, bonus list, a9 row+column, tileType, color). Rows skip a
letter (S T V W X Y Z), so adjacency ranks rows by order rather than by letter.
"""
from .evaluator_v1 import BONUS_V

MINE = (29, 33, 35)
HABITAT = (30, 32)
ROAD = (31, 34)


def spaces(st):
    return {s["id"]: s for s in ((st.g.get("moon") or {}).get("spaces") or []) if s.get("id")}


def adjacency(st):
    cache = getattr(st, "_moon_adj", None)
    if cache is not None:
        return cache
    rows = {}
    for s in spaces(st).values():
        a9 = s.get("a9")
        if a9:
            rows.setdefault(a9[0], []).append((int(a9[1:]), s["id"]))
    pos = {}
    for rank, r in enumerate(sorted(rows)):
        cells = sorted(rows[r])
        n = len(cells)
        for i, (_, sid) in enumerate(cells):
            pos[sid] = (rank, (9 - n) / 2 + i)
    adj = {sid: [] for sid in pos}
    for a, (ra, xa) in pos.items():
        for b, (rb, xb) in pos.items():
            if a != b and ((ra == rb and abs(xa - xb) == 1) or (abs(ra - rb) == 1 and abs(xa - xb) == 0.5)):
                adj[a].append(b)
    try:
        st._moon_adj = adj
    except Exception:
        pass
    return adj


def kind_from_title(title):
    t = (title or "").lower()
    if "road" in t:
        return "road"
    if "mine" in t or "mining" in t:
        return "mine"
    if "habitat" in t or "colony" in t:
        return "habitat"
    return "other"


def space_value(st, sid, kind):
    """M€-now value of putting a `kind` tile (road / mine / habitat) on Moon space `sid`."""
    sp, adj, me = spaces(st), adjacency(st), st.my_color
    s = sp.get(sid) or {}
    vp = st.mc(1.0)
    gift = 1.0 if st.np <= 2 else (0.6 if st.np == 3 else 0.4)
    G = max(0.0, st.gens_left - 0.5)
    fill = max(0.15, min(0.6, 0.05 * G + 0.1))  # chance an empty neighbour gets the tile we'd want
    v = sum(BONUS_V.get(b, 0.5) for b in s.get("bonus", []))
    for n in adj.get(sid, []):
        ns = sp.get(n) or {}
        tt, col = ns.get("tileType"), ns.get("color")
        if kind == "road":
            if tt in MINE + HABITAT:
                v += vp if col == me else -vp * gift  # their mine/habitat scores from our road
        elif kind in ("mine", "habitat"):
            if tt in ROAD:
                v += vp
            elif tt is None and ns.get("spaceType") != "colony":
                v += vp * fill * 0.5  # a road may come later
            elif tt in MINE + HABITAT:
                v -= 0.2  # one less spot for a scoring road
    return v


def best_spot(st, kind):
    """Value of the best open spot for this tile kind (for pricing cards before placing)."""
    best = None
    for sid, s in spaces(st).items():
        if s.get("tileType") is not None or s.get("spaceType") == "colony":
            continue
        if kind == "mine" and s.get("spaceType") != "lunar_mine":
            continue
        if kind != "mine" and s.get("spaceType") == "lunar_mine":
            continue  # conservative: the server may keep mine spots for mines
        v =space_value(st, sid, kind)
        best = v if best is None else max(best, v)
    return best
