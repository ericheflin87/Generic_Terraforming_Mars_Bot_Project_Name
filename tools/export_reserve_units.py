"""Export the extra resources some cards make you spend on top of their price (reserveUnits).

Moon cards like Ancient Shipyards ("spend 3 titanium") can't be played unless you hold those
units in addition to paying the cost. The card JSON we ship doesn't carry them, so read them
from the game server's source and write data/reserve_units.json.

    python tools/export_reserve_units.py [path-to-terraforming-mars-checkout]
"""
import json, os, re, sys

src = sys.argv[1] if len(sys.argv) > 1 else "C:/tmsrc"
names = {}
for line in open(os.path.join(src, "src/common/cards/CardName.ts"), encoding="utf-8"):
    m = re.match(r"\s*(\w+)\s*=\s*'([^']+)'", line)
    if m:
        names[m.group(1)] = m.group(2)

out = {}
for root, _dirs, files in os.walk(os.path.join(src, "src/server/cards")):
    for f in files:
        if not f.endswith(".ts"):
            continue
        s = open(os.path.join(root, f), encoding="utf-8").read()
        ru = re.search(r"reserveUnits:\s*\{([^}]*)\}", s)
        nm = re.search(r"name:\s*CardName\.(\w+)", s)
        if not ru or not nm or nm.group(1) not in names:
            continue
        units = {k: int(v) for k, v in re.findall(r"(\w+):\s*(\d+)", ru.group(1)) if int(v) > 0}
        if units:
            out[names[nm.group(1)]] = units

path = os.path.join(os.path.dirname(__file__), "..", "data", "reserve_units.json")
with open(path, "w", encoding="utf-8", newline="\n") as fh:
    json.dump(dict(sorted(out.items())), fh, indent=1)
    fh.write("\n")
print(len(out), "cards ->", os.path.normpath(path))
