"""Eric-style prior from his logged games (soft, refreshable, not hard-coded rules)."""
from __future__ import annotations

import json, os, re, time, urllib.request
from collections import Counter, defaultdict
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
_DATA = _ROOT / "data" / "eric_style.json"
_REPLAYS = _ROOT / "data" / "eric_replays"
_SEATS = Path(os.path.expanduser("~/.local/share/tmbot/seats.json"))
_CARDS_PATH = _ROOT / "data" / "cards.json"
_MODEL = None
_MODEL_MTIME = None
UA = {"User-Agent": "tmbot-eric-style/1.0"}
BASE = "https://terraforming-mars.herokuapp.com"


def _cards():
    if not _CARDS_PATH.exists():
        return {}
    raw = json.loads(_CARDS_PATH.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        return {c.get("name"): c for c in raw if isinstance(c, dict) and c.get("name")}
    return raw if isinstance(raw, dict) else {}


CARDS = _cards()


def load(force=False):
    global _MODEL, _MODEL_MTIME
    if not _DATA.exists():
        return {}
    mtime = _DATA.stat().st_mtime
    if force or _MODEL is None or _MODEL_MTIME != mtime:
        _MODEL = json.loads(_DATA.read_text(encoding="utf-8"))
        _MODEL_MTIME = mtime
    return _MODEL


def phase_for(gen, gens_left, max_gen_hint=None):
    model = load()
    switch = float(model.get("engine_to_vp_switch_frac_mean") or 0.70)
    if max_gen_hint and max_gen_hint > 1:
        frac = (gen - 1) / (max_gen_hint - 1)
    else:
        est = max(gen + max(0.0, float(gens_left or 5)), gen + 1.0)
        frac = (gen - 1) / max(1.0, est - 1.0)
    if gen <= 4 or frac < 0.35:
        return "early"
    if frac >= switch or (gens_left is not None and float(gens_left) <= 3):
        return "late"
    if frac < 0.70:
        return "mid"
    return "late"


def option_kind(title: str):
    t = (title or "").lower()
    if "undo" in t:
        return None
    if "sell patent" in t:
        return "sell_patents"
    if "delegate" in t or "lobby" in t:
        return "delegate"
    if "trade" in t:
        return "trade"
    if ("build" in t or "place" in t) and "colony" in t:
        return "build_colony"
    if t.startswith("pass for this generation"):
        return "pass"
    if "standard project" in t:
        return "standard_project"
    if "play project" in t or "project card" in t:
        return "play_card"
    if "perform an action" in t:
        return "card_action"
    if "milestone" in t:
        return "milestone"
    if "fund an award" in t:
        return "award"
    if "ceo" in t or "once per game" in t:
        return "ceo"
    if "end turn" in t:
        return "end_turn"
    if "convert" in t and ("plant" in t or "greenery" in t or "heat" in t):
        return "standard_action"
    return None


def _tags(name):
    c = CARDS.get(name) or {}
    return [str(t).lower() for t in (c.get("tags") or [])]


def prior_for_kind(st, kind: str) -> float:
    """Behavior-clone soft prior. Higher blend → closer to Eric's phase frequencies."""
    model = load()
    if not model or not kind:
        return 0.0
    blend = float(model.get("blend", 0.65))
    gen = (st.g or {}).get("generation", 1)
    ph = phase_for(gen, getattr(st, "gens_left", 5.0))
    rates = (model.get("prior_by_phase") or {}).get(ph) or {}
    r = float(rates.get(kind, 0.0))
    if kind in ("pass", "end_turn"):
        # Eric almost never idles while the board is still open for plays
        return blend * (-3.0 if ph == "early" else (-2.2 if ph == "mid" else -0.8))
    baseline = 0.06
    bonus = blend * 28.0 * (r - baseline)
    # --- phase-specific cloning (from his logged rates) ---
    if kind == "play_card":
        bonus += blend * (5.0 if ph != "late" else 3.5)
    if kind == "card_action":
        bonus += blend * (2.5 if ph != "early" else 1.5)
    if kind == "sell_patents":
        # Eric sells near-zero until late cash-out; bots were dumping engines.
        # Exception: truly broke with no play budget — selling dead weight is fine.
        cash = st.me.get("megacredits") or st.me.get("megaCredits") or 0
        if cash < 3:
            bonus += blend * (-1.0 if ph != "late" else 0.0)
        else:
            bonus += blend * (-8.0 if ph == "early" else (-6.0 if ph == "mid" else -1.5))
    if kind == "standard_project" and ph == "late":
        bonus += blend * 6.0
    if kind == "standard_project" and ph == "early":
        bonus += blend * 0.5  # only colony / power plant, not TR rush
    if kind == "trade" and ph in ("mid", "late"):
        bonus += blend * 3.0
    if kind == "trade" and ph == "early":
        bonus += blend * 1.5
    if kind == "build_colony" and ph in ("early", "mid"):
        bonus += blend * 5.0
    if kind == "milestone" and ph in ("mid", "late"):
        bonus += blend * 3.0
    if kind == "award" and ph == "late":
        bonus += blend * 2.5
    if kind == "buy_cards":
        avg_buy = ((model.get("phase_profiles") or {}).get(ph) or {}).get("avg_buy_count") or 2.5
        bonus += blend * min(3.0, float(avg_buy) * 0.7)
    mcprod = st.me.get("megaCreditProduction") or st.me.get("megacreditProduction") or 0
    if ph in ("early", "mid") and mcprod < 8 and kind in ("play_card", "card_action", "trade", "build_colony"):
        bonus += blend * 3.0
    # Delegate: Eric uses lobby, but not instead of the engine
    if kind == "delegate" and ph == "early" and mcprod < 5:
        bonus -= blend * 2.5
    return max(-10.0, min(14.0, bonus))


def prior_for_card(st, name: str) -> float:
    model = load()
    if not model or not name:
        return 0.0
    blend = float(model.get("blend", 0.65))
    gen = (st.g or {}).get("generation", 1)
    ph = phase_for(gen, getattr(st, "gens_left", 5.0))
    tag_rates = ((model.get("phase_profiles") or {}).get(ph) or {}).get("tag_rates") or {}
    tags = _tags(name)
    score = sum(float(tag_rates.get(t, 0.0)) for t in tags) if tags else 0.0
    top = ((model.get("phase_profiles") or {}).get(ph) or {}).get("top_cards") or []
    if name in {c for c, _ in top}:
        score += 0.2
    # Production-first: Eric's early/mid engine is tag-income + MCp, not warehouse VP
    from pathlib import Path as _P
    # behavior lookup is lazy to avoid circular imports at module load
    try:
        import json as _json
        beh_path = _ROOT / "data" / "behavior.json"
        if not hasattr(prior_for_card, "_beh"):
            raw = _json.loads(beh_path.read_text(encoding="utf-8")) if beh_path.exists() else {}
            prior_for_card._beh = {b["name"]: b for b in raw} if isinstance(raw, list) else (raw or {})
        bd = prior_for_card._beh.get(name) or {}
        prod = (bd.get("behavior") or {}).get("production") or {}
        mc_gain = prod.get("megacredits") or 0
        mcprod = st.me.get("megaCreditProduction") or st.me.get("megacreditProduction") or 0
        if ph in ("early", "mid") and mcprod < 10 and isinstance(mc_gain, (int, float)) and mc_gain > 0:
            score += 0.12 * mc_gain
        if any(isinstance(n, (int, float)) and n > 0 for n in prod.values()):
            if ph in ("early", "mid") and mcprod < 8:
                score += 0.08
    except Exception:
        pass
    return max(-4.0, min(8.0, blend * 12.0 * score))


def prior_for_standard_project(st, project_name: str) -> float:
    """Bias SP choice toward Eric's phase mix (colony/power early; city/greenery/air late)."""
    model = load()
    if not model or not project_name:
        return 0.0
    blend = float(model.get("blend", 0.65))
    gen = (st.g or {}).get("generation", 1)
    ph = phase_for(gen, getattr(st, "gens_left", 5.0))
    rates = ((model.get("phase_profiles") or {}).get(ph) or {}).get("sp_rates") or {}
    # normalize name keys loosely
    key = project_name
    r = 0.0
    for k, v in rates.items():
        if k and (k.lower() in project_name.lower() or project_name.lower() in k.lower()):
            r = max(r, float(v))
    bonus = blend * 10.0 * (r - 0.1)
    low = project_name.lower()
    if ph in ("early", "mid"):
        if "colony" in low or "power plant" in low:
            bonus += blend * 4.0
        if any(x in low for x in ("asteroid", "aquifer", "air scrap", "greenery")):
            bonus -= blend * 2.0
    if ph == "late":
        if any(x in low for x in ("greenery", "city", "air scrap", "asteroid")):
            bonus += blend * 5.0
        if "sell patent" in low:
            bonus -= blend * 1.0
    return max(-6.0, min(10.0, bonus))


def prior_for_option(st, title: str, card_name: str | None = None) -> float:
    kind = option_kind(title)
    if not kind:
        return 0.0
    v = prior_for_kind(st, kind)
    if card_name and kind in ("play_card", "card_action"):
        v += prior_for_card(st, card_name)
    return v


def buy_count_target(st) -> float:
    model = load()
    if not model:
        return 2.0
    gen = (st.g or {}).get("generation", 1)
    ph = phase_for(gen, getattr(st, "gens_left", 5.0))
    return float(((model.get("phase_profiles") or {}).get(ph) or {}).get("avg_buy_count") or 2.5)


# ----- parse / rebuild -----

def _card_type(name):
    c = CARDS.get(name) or {}
    return (c.get("type") or c.get("cardType") or "").lower()


def _classify(entry, color):
    msg = entry.get("message") or ""
    data = entry.get("data") or []
    vals = [d.get("value") for d in data if isinstance(d, dict)]
    actor = None
    for d in data:
        if isinstance(d, dict) and d.get("type") == 2:
            actor = d.get("value")
            break
    if actor != color and color not in vals:
        return None
    if actor is not None and actor != color:
        return None
    ts = entry.get("timestamp")
    if "played ${1}" in msg or msg.startswith("${0} played"):
        card = next((d.get("value") for d in data if isinstance(d, dict) and d.get("type") == 3), None)
        if not card and len(vals) > 1:
            card = vals[1]
        return {"kind": "play_card", "card": card, "tags": _tags(card or ""), "ctype": _card_type(card or ""), "ts": ts}
    if "used ${1} action" in msg:
        return {"kind": "card_action", "card": vals[1] if len(vals) > 1 else None, "ts": ts}
    if "standard project" in msg:
        return {"kind": "standard_project", "project": vals[1] if len(vals) > 1 else None, "ts": ts}
    if "standard action" in msg:
        return {"kind": "standard_action", "action": vals[1] if len(vals) > 1 else None, "ts": ts}
    if "patent" in msg and "sold" in msg:
        n = next((int(d.get("value")) for d in data if isinstance(d, dict) and d.get("type") == 1 and str(d.get("value")).isdigit()), 1)
        return {"kind": "sell_patents", "count": n, "ts": ts}
    if "delegate" in msg:
        party = next((v for v in vals if v in ("Mars First", "Scientists", "Unity", "Greens", "Reds", "Kelvinists")), None)
        return {"kind": "delegate", "party": party, "ts": ts}
    if "trade with" in msg:
        return {"kind": "trade", "colony": vals[-1] if vals else None, "ts": ts}
    if "built a colony" in msg:
        return {"kind": "build_colony", "colony": vals[1] if len(vals) > 1 else None, "ts": ts}
    if msg.strip() in ("${0} passed",) or msg.endswith("passed"):
        if actor == color or (vals and vals[0] == color):
            return {"kind": "pass", "ts": ts}
    if "milestone" in msg.lower() and ("claim" in msg.lower() or "claimed" in msg.lower()):
        return {"kind": "milestone", "name": vals[1] if len(vals) > 1 else None, "ts": ts}
    if "award" in msg.lower() and ("fund" in msg.lower() or "funded" in msg.lower()):
        return {"kind": "award", "name": vals[1] if len(vals) > 1 else None, "ts": ts}
    if "card(s)" in msg:
        verb = vals[1] if len(vals) > 1 else ""
        try:
            n = int(vals[2]) if len(vals) > 2 else 1
        except Exception:
            n = 1
        if verb in ("bought", "buy", "purchased"):
            return {"kind": "buy_cards", "count": n, "ts": ts}
        if verb in ("drew", "draw"):
            return {"kind": "draw_cards", "count": n, "ts": ts}
        return {"kind": "cards_misc", "verb": verb, "count": n, "ts": ts}
    return None


def _phase_of(gen, max_gen):
    if max_gen <= 1:
        return "early"
    frac = (gen - 1) / max(1, max_gen - 1)
    if frac < 0.35 or gen <= 4:
        return "early"
    if frac < 0.70 or gen <= max(8, int(max_gen * 0.7)):
        return "mid"
    return "late"


def _rates(counter):
    tot = sum(counter.values()) or 1
    return {k: round(v / tot, 4) for k, v in counter.most_common()}


def _avg(xs):
    return round(sum(xs) / len(xs), 3) if xs else 0.0


_ARCHIVES = Path(os.environ.get("TMBOT_ARCHIVES") or (_ROOT / "archives"))


def _sources():
    """(dir, meta, logs_by_gen) for every game with Eric: Grok's replay folders plus the bot service's
    archives (one per game; Katya counts as a human only when no bot seat was named Katya)."""
    seen = set()
    if _REPLAYS.exists():
        for gdir in sorted(_REPLAYS.iterdir()):
            meta_p, logs_p = gdir / "meta.json", gdir / "logs_by_gen.json"
            if gdir.is_dir() and meta_p.exists() and logs_p.exists():
                seen.add(gdir.name)
                yield gdir, json.loads(meta_p.read_text(encoding="utf-8")), json.loads(logs_p.read_text(encoding="utf-8"))
    if not _ARCHIVES.exists():
        return
    keys = set()
    for gdir in sorted(_ARCHIVES.iterdir()):
        logs_p = gdir / "logs_by_gen.json"
        finals = sorted(gdir.glob("final_*.json"))
        if not gdir.is_dir() or not logs_p.exists() or not finals or gdir.name in seen:
            continue
        view = json.loads(finals[0].read_text(encoding="utf-8"))
        per = (view.get("game") or {}).get("globalsPerGeneration") or []
        key = json.dumps(per)
        eric = next((p["color"] for p in view["players"] if p.get("name") == "Eric"), None)
        if not per or not eric or key in keys:
            continue
        keys.add(key)
        bot_seats = set()
        jp = gdir / "decision_journal.jsonl"
        if jp.exists():
            for line in jp.read_text(encoding="utf-8").splitlines():
                try:
                    bot_seats.add(json.loads(line).get("seat"))
                except ValueError:
                    pass
        katya = next((p["color"] for p in view["players"]
                      if p.get("name") == "Katya" and "Katya" not in bot_seats), None)
        meta = {"eric_color": eric, "katya_color": katya, "max_gen": len(per),
                "players": [{"name": p["name"], "color": p["color"],
                             "vp": (p.get("victoryPointsBreakdown") or {}).get("total"),
                             "tr": p.get("terraformRating")} for p in view["players"]]}
        yield gdir, meta, json.loads(logs_p.read_text(encoding="utf-8"))


def rebuild_model(out_path=None):
    """Parse data/eric_replays → data/eric_style.json."""
    out_path = Path(out_path or _DATA)
    kind_by_phase = defaultdict(Counter)
    tags_played = defaultdict(Counter)
    sp_by_phase = defaultdict(Counter)
    buys_by_phase = defaultdict(list)
    passes = Counter()
    cards_played = defaultdict(Counter)
    delegates = Counter()
    trades = Counter()
    colonies = Counter()
    sells = Counter()
    milestones, awards = [], []
    prod_snapshots = []
    eric_n = katya_n = 0
    katya_kinds = defaultdict(Counter)
    games_meta = []

    if not _REPLAYS.exists() and not _ARCHIVES.exists():
        raise FileNotFoundError(_REPLAYS)

    for gdir, meta, logs_by_gen in _sources():
        eric, katya = meta.get("eric_color"), meta.get("katya_color")
        max_gen = meta.get("max_gen") or max(int(k) for k in logs_by_gen)
        games_meta.append({"id": gdir.name, "eric": eric, "katya": katya, "max_gen": max_gen,
                           "players": meta.get("players")})
        for gen_s, logs in logs_by_gen.items():
            gen = int(gen_s)
            ph = _phase_of(gen, max_gen)
            for e in logs:
                if eric:
                    a = _classify(e, eric)
                    if a:
                        eric_n += 1
                        kind_by_phase[ph][a["kind"]] += 1
                        if a["kind"] == "play_card":
                            cards_played[ph][a.get("card") or "?"] += 1
                            for t in a.get("tags") or []:
                                tags_played[ph][t] += 1
                        elif a["kind"] == "standard_project":
                            sp_by_phase[ph][a.get("project") or "?"] += 1
                        elif a["kind"] == "buy_cards":
                            buys_by_phase[ph].append(a.get("count") or 1)
                        elif a["kind"] == "pass":
                            passes[ph] += 1
                        elif a["kind"] == "delegate":
                            delegates[ph] += 1
                        elif a["kind"] == "trade":
                            trades[ph] += 1
                        elif a["kind"] == "build_colony":
                            colonies[ph] += 1
                        elif a["kind"] == "sell_patents":
                            sells[ph] += 1
                        elif a["kind"] == "milestone":
                            milestones.append({"gen": gen, "phase": ph, "name": a.get("name"),
                                               "frac": (gen - 1) / max(1, max_gen - 1)})
                        elif a["kind"] == "award":
                            awards.append({"gen": gen, "phase": ph, "name": a.get("name"),
                                           "frac": (gen - 1) / max(1, max_gen - 1)})
                if katya:
                    ka = _classify(e, katya)
                    if ka:
                        katya_n += 1
                        katya_kinds[ph][ka["kind"]] += 1
        snapdir = gdir / "snapshots"
        if snapdir.exists() and eric:
            for sp in sorted(snapdir.glob("players_gen*.json")):
                m = re.search(r"gen(\d+)", sp.name)
                if not m:
                    continue
                gen = int(m.group(1))
                for p in json.loads(sp.read_text(encoding="utf-8")):
                    if p.get("color") == eric or (p.get("name") or "").strip().lower() == "eric":
                        prod_snapshots.append({
                            "game": gdir.name, "gen": gen, "phase": _phase_of(gen, max_gen),
                            "mcprod": p.get("megacreditProduction") or p.get("megaCreditProduction") or 0,
                            "steel": p.get("steelProduction") or 0,
                            "ti": p.get("titaniumProduction") or 0,
                            "plant": p.get("plantProduction") or 0,
                            "energy": p.get("energyProduction") or 0,
                            "heat": p.get("heatProduction") or 0,
                            "tr": p.get("terraformRating") or 20,
                            "hand": p.get("cardsInHandNbr") or 0,
                            "tableau": len(p.get("tableau") or []),
                        })

    def prior_weights(ph):
        r = _rates(kind_by_phase[ph])
        return {
            "play_card": r.get("play_card", 0) + 0.5 * r.get("card_action", 0),
            "trade": r.get("trade", 0),
            "build_colony": r.get("build_colony", 0),
            "standard_project": r.get("standard_project", 0),
            "delegate": r.get("delegate", 0),
            "sell_patents": r.get("sell_patents", 0),
            "pass": r.get("pass", 0),
            "milestone": r.get("milestone", 0),
            "award": r.get("award", 0),
            "ceo": r.get("ceo", 0),
            "buy_cards": r.get("buy_cards", 0),
            "card_action": r.get("card_action", 0),
            "standard_action": r.get("standard_action", 0),
        }

    phase_profiles = {}
    for ph in ("early", "mid", "late"):
        kc = kind_by_phase[ph]
        phase_profiles[ph] = {
            "kind_rates": _rates(kc),
            "kind_counts": dict(kc),
            "tag_rates": _rates(tags_played[ph]),
            "sp_rates": _rates(sp_by_phase[ph]),
            "avg_buy_count": _avg(buys_by_phase[ph]),
            "buy_samples": len(buys_by_phase[ph]),
            "passes": passes[ph],
            "delegates": delegates[ph],
            "trades": trades[ph],
            "colonies_built": colonies[ph],
            "sell_patents": sells[ph],
            "top_cards": cards_played[ph].most_common(25),
            "actions_in_phase": sum(kc.values()),
        }

    switch_fracs = []
    for game in {s["game"] for s in prod_snapshots}:
        rows = sorted([s for s in prod_snapshots if s["game"] == game], key=lambda x: x["gen"])
        if len(rows) < 3:
            continue
        start_tr = rows[0]["tr"]
        for s in rows:
            if s["tr"] >= start_tr + 8 and s["mcprod"] >= 15:
                switch_fracs.append((s["gen"] - 1) / max(1, max(r["gen"] for r in rows) - 1))
                break
        else:
            switch_fracs.append(0.7)

    model = {
        "version": 2,
        "source": "eric_replays+snapshots",
        "games": games_meta,
        "eric_actions_parsed": eric_n,
        "katya_actions_parsed": katya_n,
        "phase_profiles": phase_profiles,
        "prior_by_phase": {ph: prior_weights(ph) for ph in ("early", "mid", "late")},
        "engine_to_vp_switch_frac_mean": _avg(switch_fracs) if switch_fracs else 0.68,
        "engine_to_vp_switch_fracs": switch_fracs,
        "milestones": milestones,
        "awards": awards,
        "prod_trajectory": prod_snapshots,
        "katya_kind_rates": {ph: _rates(katya_kinds[ph]) for ph in ("early", "mid", "late")},
        "blend": 0.65,
    }
    # Extra cloning stats: plays/buys per gen averages
    plays_per_gen = []
    buys_per_gen = []
    for gdir, meta, logs_by_gen in _sources():
        eric = meta.get("eric_color")
        if not eric:
            continue
        for gen_s, logs in logs_by_gen.items():
            n_play = n_buy = 0
            for e in logs:
                a = _classify(e, eric)
                if not a:
                    continue
                if a["kind"] == "play_card":
                    n_play += 1
                elif a["kind"] == "buy_cards":
                    n_buy += a.get("count") or 1
            plays_per_gen.append(n_play)
            if n_buy:
                buys_per_gen.append(n_buy)
    model["avg_plays_per_gen"] = _avg(plays_per_gen)
    model["avg_buys_per_buy_event"] = _avg(buys_per_gen)
    model["play_to_buy_ratio"] = round(
        (sum(plays_per_gen) / max(1, sum(buys_per_gen))) if buys_per_gen else 0.0, 3)

    out_path.write_text(json.dumps(model, indent=2), encoding="utf-8", newline="\n")
    try:
        write_markdown(model)
    except Exception as e:
        print("write_markdown:", e)
    load(force=True)
    return model


def write_markdown(model=None):
    """Refresh ERIC_STYLE.md from the rebuilt model."""
    model = model or load(force=True)
    lines = [
        "# Eric style model",
        "",
        "Data-driven prior from Eric's real games (and Katya as secondary counts).",
        "Not a hard-coded script — frequencies by generation phase, blended into the evaluator.",
        "",
        "## Sources",
        "",
    ]
    for g in model.get("games") or []:
        lines.append(
            f"- `{g.get('id')}`: max gen {g.get('max_gen')}, Eric={g.get('eric')}, "
            f"Katya={g.get('katya')}, players={g.get('players')}"
        )
    lines += [
        "",
        f"Parsed **{model.get('eric_actions_parsed')}** Eric actions, "
        f"**{model.get('katya_actions_parsed')}** Katya actions.",
        f"Engine→VP switch around **{int(100 * float(model.get('engine_to_vp_switch_frac_mean') or 0.7))}%** "
        f"of game length (from production/TR snapshots).",
        f"Avg plays/gen **{model.get('avg_plays_per_gen')}**, "
        f"play:buy ratio **{model.get('play_to_buy_ratio')}**.",
        "",
        "## What he does by phase",
        "",
    ]
    for ph in ("early", "mid", "late"):
        pp = (model.get("phase_profiles") or {}).get(ph) or {}
        kr = pp.get("kind_rates") or {}
        top = ", ".join(f"{k} {int(100*v)}%" for k, v in list(kr.items())[:8])
        lines.append(f"### {ph} ({pp.get('actions_in_phase', 0)} actions)")
        lines.append(f"Top action kinds: {top}")
        lines.append(f"- Avg cards bought in research: **{pp.get('avg_buy_count')}** (n={pp.get('buy_samples')})")
        lines.append(
            f"- Trades: {pp.get('trades')}, colonies built: {pp.get('colonies_built')}, "
            f"delegates: {pp.get('delegates')}, sell-patents actions: {pp.get('sell_patents')}, "
            f"passes: {pp.get('passes')}"
        )
        spr = pp.get("sp_rates") or {}
        if spr:
            lines.append("- Standard projects: " + ", ".join(f"{k} {int(100*v)}%" for k, v in list(spr.items())[:6]))
        tr = pp.get("tag_rates") or {}
        if tr:
            lines.append("- Tags on cards he played: " + ", ".join(f"{k} {int(100*v)}%" for k, v in list(tr.items())[:10]))
        lines.append("")
    lines += [
        "## Plain-language summary",
        "",
        "- **Early:** Play cards and blue actions first; buy ~2–3 cards a generation; build colonies; "
        "some lobby delegates; almost no cash-out SPs (Power Plant / Build Colony only). "
        "TR stays low while income and tags grow. **Do not sell patents.**",
        "- **Mid:** Keep playing and using card actions; trade more; claim milestones when ready; "
        "still buying ~3 cards/gen; still rarely sells patents.",
        "- **Late (~last quarter):** Card actions + plays continue, but **Greenery / City / Air Scrapping / Asteroid** "
        "standard projects spike; converts; more patent sells; passes less often as a share of actions "
        "because he is busy cashing out.",
        "- **Katya** (secondary): similar card-action volume; useful for Moon/Venus volume games — "
        "stored as `katya_kind_rates` but the live prior blends **Eric**.",
        "",
        "## How the bot uses this",
        "",
        f"- File: `data/eric_style.json` (blend={model.get('blend')}).",
        "- `tmbot/eric_style.py`: `prior_for_option` / `prior_for_card` / `prior_for_standard_project` / `buy_count_target`.",
        "- Evaluator adds these soft M€ biases on top of rollout scores (situational by phase / production).",
        "- Refresh after games: `python3 -m tmbot.eric_style` or `bin/refresh-eric-style.sh` (re-pulls logs gently, rebuilds JSON).",
        "",
    ]
    (_ROOT / "ERIC_STYLE.md").write_text(chr(10).join(lines), encoding="utf-8", newline="\n")
    return _ROOT / "ERIC_STYLE.md"


def _http_get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode())


def collect_from_seats(seats_path=None, sleep_s=1.05, progress=print):
    seats = json.loads(Path(seats_path or _SEATS).read_text(encoding="utf-8"))
    _REPLAYS.mkdir(parents=True, exist_ok=True)
    seen = {}
    for s in seats:
        m = re.search(r"id=(p[a-f0-9]+)", s.get("link") or "")
        if not m:
            continue
        pid = m.group(1)
        try:
            view = _http_get(f"{BASE}/api/player?id={pid}")
        except Exception as e:
            progress(f"skip {pid}: {e}")
            time.sleep(sleep_s)
            continue
        time.sleep(sleep_s)
        g = view.get("game") or {}
        gid = g.get("spectatorId") or g.get("id") or pid
        if gid in seen:
            continue
        players = view.get("players") or []
        eric_c = katya_c = None
        for p in players:
            n = (p.get("name") or "").strip().lower()
            if n == "eric":
                eric_c = p["color"]
            if n == "katya":
                katya_c = p["color"]
        seen[gid] = (pid, int(g.get("generation") or 1), eric_c, katya_c, players, g)
        progress(f"game {gid} seat={pid} Eric={eric_c} Katya={katya_c}")

    index = []
    for gid, (pid, max_gen, eric_c, katya_c, players, g) in seen.items():
        gdir = _REPLAYS / gid
        gdir.mkdir(exist_ok=True)
        meta = {
            "spectatorId": gid, "seat": pid, "max_gen": max_gen,
            "eric_color": eric_c, "katya_color": katya_c,
            "players": [{"name": p.get("name"), "color": p.get("color"),
                         "vp": (p.get("victoryPointsBreakdown") or {}).get("total"),
                         "tr": p.get("terraformRating")} for p in players],
            "phase": g.get("phase"), "generation": g.get("generation"),
        }
        (gdir / "meta.json").write_text(json.dumps(meta, indent=2))
        logs_by_gen = {}
        for gen in range(1, max_gen + 1):
            try:
                logs_by_gen[str(gen)] = _http_get(f"{BASE}/api/game/logs?id={pid}&generation={gen}")
                progress(f"  {gid} gen {gen}: {len(logs_by_gen[str(gen)])} lines")
            except Exception as e:
                progress(f"  {gid} gen {gen} FAIL {e}")
                logs_by_gen[str(gen)] = []
            time.sleep(sleep_s)
        (gdir / "logs_by_gen.json").write_text(json.dumps(logs_by_gen))
        index.append(meta)
    (_REPLAYS / "index.json").write_text(json.dumps(index, indent=2))
    return index


def refresh(sleep_s=1.05, progress=print):
    """Re-collect logs from seats.json and rebuild eric_style.json."""
    collect_from_seats(sleep_s=sleep_s, progress=progress)
    return rebuild_model()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Refresh Eric-style model from seats.json logs")
    ap.add_argument("--rebuild-only", action="store_true", help="Only rebuild from existing eric_replays")
    ap.add_argument("--sleep", type=float, default=1.05)
    args = ap.parse_args()
    if args.rebuild_only:
        m = rebuild_model()
    else:
        m = refresh(sleep_s=args.sleep)
    print("eric_actions", m.get("eric_actions_parsed"), "games", len(m.get("games") or []))
