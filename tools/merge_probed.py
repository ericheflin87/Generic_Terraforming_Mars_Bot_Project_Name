"""Build data/behavior_probed.json: card behaviors corrected from what the cards actually did when
played on the server (data/probed_effects.json, from tools/probe_card_effects.ts).

The exported data/behavior.json only has the cards' declarative behavior blocks, so it misses
everything done in custom code: production costs (Noctis City's -1 energy), city tiles
(Corporate Stronghold), Immigrant City's whole effect. For each card the probe played without a
real decision, the probe's own-player result replaces production / stock / globals / tiles / TR /
card draw; everything the probe can't see (effects on opponents, actions, ongoing effects,
choices, colonies) is kept from the export.

    python tools/merge_probed.py            # writes the overlay, prints what changed
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

CITY_TILES = {"CITY", "CAPITAL", "OCEAN_CITY", "RED_CITY", "NEW_HOLLAND", "MAXWELL_BASE"}
MOON_TILE = {"MOON_HABITAT": ("habitatTile", "habitatRate"), "MOON_MINE": ("mineTile", "miningRate"),
             "MOON_ROAD": ("roadTile", "logisticRate")}
# Expansions in Eric's games (the probe also plays Underworld/Pathfinders cards, which never come up)
MODULES = {"base", "corpera", "promo", "venus", "colonies", "prelude", "prelude2", "turmoil", "community", "moon", "ceo"}
# Who-pays choices that don't change what the card does for its owner
VICTIM = ("removeAnyPlants", "decreaseAnyProduction", "removeResourcesFromAnyCard")


def _resources(probe, old, placed, reserve):
    """Probe deltas for production or stock, cleaned of what isn't the card's own fixed effect."""
    old = old or {}
    out = {}
    for k, n in probe.items():
        if not isinstance(old.get(k, 0), (int, float)):
            continue  # scales with the game ("2 M€ per Earth tag"): keep the export's formula
        if abs(n) >= 10 and old.get(k) != n:
            continue  # "lose all energy", "gain 5 M€ per ...": depends on the probe's numbers
        if n > 0 and placed and k not in old:
            continue  # the placement bonus of the space the probe picked
        if n < 0 and reserve.get(k) == -n:
            continue  # Moon reserve units, paid separately when the card is played
        out[k] = n
    for k, n in old.items():
        if not isinstance(n, (int, float)):
            out[k] = n
    return out


def probed_behavior(p, old, reserve=None):
    """Own-player behavior from one probe result, merged onto the exported behavior `old`."""
    b = {k: v for k, v in (old or {}).items()
         if k not in ("production", "stock", "global", "tr", "ocean", "greenery", "city", "tile", "drawCard", "moon")}
    placed = bool(p["tiles"] or p["moonTiles"] or p["oceans"])
    prod = _resources(p["production"], (old or {}).get("production"), False, {})
    if prod:
        b["production"] = prod
    stock = _resources(p["stock"], (old or {}).get("stock"), placed, reserve or {})
    if stock:
        b["stock"] = stock
    tiles = dict(p["tiles"])
    glob = {}
    oxy = p["oxygenSteps"] - tiles.get("GREENERY", 0)
    if p["temperatureSteps"]:
        glob["temperature"] = p["temperatureSteps"]
    if oxy > 0:
        glob["oxygen"] = oxy
    if p["venusSteps"]:
        glob["venus"] = p["venusSteps"]
    steps = p["temperatureSteps"] + p["oxygenSteps"] + p["oceans"] + p["venusSteps"]
    if p["oceans"] == 1:
        b["ocean"] = (old or {}).get("ocean") or {}
    elif p["oceans"] > 1:
        glob["oceans"] = p["oceans"]
    tiles.pop("OCEAN", None)
    if glob:
        b["global"] = glob
    if tiles.pop("GREENERY", 0):
        b["greenery"] = (old or {}).get("greenery") or {}
    if any(tiles.pop(t, 0) for t in list(tiles) if t in CITY_TILES):
        b["city"] = (old or {}).get("city") or {}
    if tiles:
        b["tile"] = (old or {}).get("tile") or {}
    moon = {}
    rates = dict(p["moonSteps"])
    for t, n in p["moonTiles"].items():
        if t in MOON_TILE:
            key, rate = MOON_TILE[t]
            moon[key] = {}
            rates[rate] = rates.get(rate, 0) - n  # placing the tile raised the rate
    for rate, n in rates.items():
        if n > 0:
            moon[rate] = n
    steps += sum(p["moonSteps"].values())
    om = (old or {}).get("moon") or {}
    if "tile" in om:
        moon["tile"] = om["tile"]  # special Moon tiles (Luna Trade Station) aren't habitat/mine/road
    if moon:
        b["moon"] = moon
    tr = p["tr"] - steps
    if tr:
        b["tr"] = tr
    od = (old or {}).get("drawCard")
    if isinstance(od, dict) and not isinstance(od.get("count", 1), (int, float)):
        b["drawCard"] = od  # draws per tag: the probe only saw its own empty tableau
    elif p["cardsDrawn"] > 0:
        b["drawCard"] = p["cardsDrawn"]
    return b


def main():
    probed = json.load(open(os.path.join(DATA, "probed_effects.json"), encoding="utf-8"))["cards"]
    exported = json.load(open(os.path.join(DATA, "behavior.json"), encoding="utf-8"))
    cards = {c["name"]: c for c in json.load(open(os.path.join(DATA, "cards.json"), encoding="utf-8"))}
    reserve = json.load(open(os.path.join(DATA, "reserve_units.json"), encoding="utf-8"))
    out, changed, skipped = {}, [], 0
    for name, p in probed.items():
        old = (exported.get(name) or {}).get("behavior")
        if (cards.get(name) or {}).get("module") not in MODULES or (old and "underworld" in old):
            continue  # expansion not in Eric's games
        if min(p["temperatureSteps"], p["oxygenSteps"], p["venusSteps"], p["oceans"]) < 0:
            skipped += 1  # lowering a parameter doesn't lower TR; the diff would misread it
            continue
        ok_choice = all(c == "OrOptions" for c in p["choices"]) and old and any(k in old for k in VICTIM)
        if p["choices"] and not ok_choice:
            skipped += 1
            continue
        if p["colonies"] or p["fleet"]:
            skipped += 1  # colony placement needs a choice the probe can't make well
            continue
        new = probed_behavior(p, old, reserve.get(name))
        if new != (old or {}):
            out[name] = new
            changed.append((name, old, new))
    json.dump(out, open(os.path.join(DATA, "behavior_probed.json"), "w", encoding="utf-8", newline="\n"), indent=1, sort_keys=True)
    print(f"{len(probed)} probed, {skipped} skipped (decisions/colonies), {len(out)} corrected")
    if "-v" in sys.argv:
        for name, old, new in changed:
            print(f"- {name}\n    was {json.dumps(old)}\n    now {json.dumps(new)}")


if __name__ == "__main__":
    main()
