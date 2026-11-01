"""Export card actions from the Terraforming Mars server source into data/actions.json.

Reads the TypeScript card classes as text (nothing is executed). For each card:
  - "action": the declarative `action: {...}` block converted to JSON (same shape as the
    `behavior` blocks already in data/behavior.json), when the card declares one.
  - "imperative": true when the action is written as custom code instead; "text" holds the
    card's rendered action description so the evaluator can at least classify it.
  - "resourceType" / "vp": what the card collects and how it scores.

Usage: python -I tools/export_actions.py C:/tmsrc [out=data/actions.json]
"""
import json, os, re, sys


def card_names(src):
    """CardName.ENUM -> display name."""
    txt = open(os.path.join(src, "src/common/cards/CardName.ts"), encoding="utf-8").read()
    return dict(re.findall(r"^\s*([A-Z0-9_]+)\s*=\s*'((?:[^'\\]|\\.)*)'", txt, re.M))


def balanced(txt, i):
    """Return txt[i:j] for the {...} starting at txt[i] == '{', skipping strings."""
    depth, j, q = 0, i, None
    while j < len(txt):
        ch = txt[j]
        if q:
            if ch == "\\":
                j += 2
                continue
            if ch == q:
                q = None
        elif ch in "'\"`":
            q = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return txt[i:j + 1]
        j += 1
    return None


def ts_to_json(obj):
    """Convert a simple TS object literal to a Python value. Raises on anything exotic."""
    s = re.sub(r"//[^\n]*", "", obj)
    out, i = [], 0
    while i < len(s):  # re-quote strings first so later regexes don't touch their contents
        ch = s[i]
        if ch in "'`\"":
            j = i + 1
            buf = []
            while s[j] != ch:
                if s[j] == "\\":
                    buf.append(s[j + 1]); j += 2; continue
                buf.append(s[j]); j += 1
            out.append(json.dumps("".join(buf)))
            i = j + 1
        else:
            out.append(ch); i += 1
    s = "".join(out)
    # protect already-quoted strings while rewriting identifiers
    strs = []
    s = re.sub(r'"(?:[^"\\]|\\.)*"', lambda m: (strs.append(m.group(0)), f"\x00{len(strs)-1}\x00")[1], s)
    s = re.sub(r"\b[A-Z][A-Za-z]*\.([A-Z0-9_]+)\b", lambda m: json.dumps(m.group(1)), s)  # Enum.VALUE
    s = re.sub(r"\{\s*(\w+)\s*\}", r'{"\1": true}', s)                                    # {digit}
    s = re.sub(r"\{\s*(\w+)\s*,", r'{"\1": true,', s)                                      # {all, ...}
    s = re.sub(r",\s*(\w+)\s*\}", r', "\1": true}', s)
    s = re.sub(r"([{,]\s*)(\w+)\s*:", r'\1"\2":', s)                                       # keys
    s = re.sub(r"\bundefined\b", "null", s)
    s = re.sub(r",\s*([}\]])", r"\1", s)                                                   # trailing commas
    s = re.sub(r"\x00(\d+)\x00", lambda m: strs[int(m.group(1))], s)
    return json.loads(s)


def action_texts(txt):
    return re.findall(r"\.action\(\s*'((?:[^'\\]|\\.)*)'", txt)


def main(src, out):
    names = card_names(src)
    root = os.path.join(src, "src/server/cards")
    res, failed = {}, []
    for dp, _, fs in os.walk(root):
        for f in fs:
            if not f.endswith(".ts"):
                continue
            txt = open(os.path.join(dp, f), encoding="utf-8").read()
            txt = re.sub(r"(?m)^\s*//[^\n]*$", "", txt)  # whole-line comments can hold stray braces
            m = (re.search(r"\bname:\s*CardName\.([A-Z0-9_]+)", txt)
                 or re.search(r"\bname\s*=\s*CardName\.([A-Z0-9_]+)", txt))
            if not m or m.group(1) not in names:
                continue
            name = names[m.group(1)]
            rec = {}
            am = re.search(r"\n\s+action:\s*\{", txt)
            if am:
                block = balanced(txt, txt.index("{", am.start()))
                try:
                    rec["action"] = ts_to_json(block)
                except Exception:
                    failed.append(name)
                    rec["imperative"] = True
            if re.search(r"\n\s+public (?:override )?action\(|\n\s+action\(player", txt) and "action" not in rec:
                rec["imperative"] = True
            if rec:
                t = action_texts(txt)
                if t:
                    rec["text"] = t[0]
                rm = re.search(r"resourceType:\s*CardResource\.([A-Z_]+)", txt)
                if rm:
                    rec["resourceType"] = rm.group(1)
                vm = re.search(r"victoryPoints:\s*(\{[^\n]*\}|-?\d+)", txt)
                if vm:
                    try:
                        rec["vp"] = ts_to_json(vm.group(1)) if vm.group(1).startswith("{") else int(vm.group(1))
                    except Exception:
                        pass
                res[name] = rec
    commit = ""
    try:
        commit = open(os.path.join(src, ".git/HEAD")).read().strip()
        if commit.startswith("ref:"):
            commit = open(os.path.join(src, ".git", commit[5:].strip())).read().strip()
    except Exception:
        pass
    data = {"_source": {"repo": "terraforming-mars/terraforming-mars", "commit": commit,
                        "declared": sum(1 for r in res.values() if "action" in r),
                        "imperative": sum(1 for r in res.values() if r.get("imperative")),
                        "parse_failed": failed}, "cards": res}
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, indent=1, sort_keys=True, ensure_ascii=False)
    print(json.dumps(data["_source"]))


if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "data", "actions.json"))
