"""Copy community tier-list scores into data/tier_scores.json.

Source: github.com/rusliksu/tm-tierlist (MIT, (c) 2025 Ruslan Gayanov), live at
tm.knightbyte.win/tierlist. Scores are 0-100 for the format "3P / WGT / all expansions"
on the terraforming-mars.herokuapp.com card pool -- close to Eric's games.

Usage: python -I tools/export_tierlist.py C:/tmref/tm-tierlist
"""
import json, os, subprocess, sys


def main(src, out):
    d = json.load(open(os.path.join(src, "wiki", "wiki-data.json"), encoding="utf-8"))
    cards = {n: {"score": c["score"], "tier": c["tier"], "type": c.get("type")}
             for n, c in d["cards"].items() if isinstance(c.get("score"), (int, float))}
    try:
        commit = subprocess.run(["git", "-C", src, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:
        commit = ""
    data = {"_source": {"repo": "rusliksu/tm-tierlist", "license": "MIT (c) 2025 Ruslan Gayanov",
                        "commit": commit, "format": "3P / WGT / all expansions", "count": len(cards)},
            "cards": cards}
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, indent=0, sort_keys=True, ensure_ascii=False)
    print(json.dumps(data["_source"]))


if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "data", "tier_scores.json"))
