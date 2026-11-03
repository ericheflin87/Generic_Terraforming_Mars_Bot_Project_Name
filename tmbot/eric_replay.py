"""Learn from Eric's games: replay his play decisions and score how often the bot agrees.

What we can see in an archived game (logs_by_gen.json + a final view from a bot seat): every card
Eric played and in which generation, and the global tracks each generation. What we can't see (yet):
his hand and draft packs. So the question we ask the bot is about *timing*:

    At the start of generation g, Eric played card P and held card Q until a later generation
    (within `window` gens). Does the bot also value P above Q at that point?

Eric's state at the start of each generation is rebuilt from the archive: his tableau (cards played
before g), production and tags from those cards, the global tracks from globalsPerGeneration. Money is
set high and requirements are ignored, so the score measures the bot's *preferences*, not
affordability (which we can't reconstruct).

Finding (Nov 2, 5 games, 8238 pairs): the bot agrees 51.5%, but so does every simple rule (cheaper
first 51.4%, production first 50.6%, tier score 51.2%). Without knowing when he drew a card, play
order mostly reflects draw order, so this score is NOT a tuning target. What we learn from instead:

  * shape():  Eric vs the bots per third of the game (cards played/bought, M€ production from the
    log's production entries, trades, colonies, standard projects, awards). Cheap and reliable.
  * draft_picks() / draft_agreement():  his exact pick from each pack, recovered from the two bot
    seats around him (journals from Nov 2 on log what each bot was offered). That is a real choice
    with a known menu, and the score to tune the card values against.

    python -m tmbot.eric_replay            # all three reports
"""
import copy
import glob
import json
import os
import random
import re
from collections import Counter, defaultdict

from .briefing import all_cards
from .moves import text as _text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVES = os.environ.get("TMBOT_ARCHIVES") or os.path.join(ROOT, "archives")
PROJECT_TYPES = ("automated", "active", "event")
START = {"temperature": -30, "oxygen": 0, "oceans": 0, "venus": 0,
         "moon-habitat": 0, "moon-mining": 0, "moon-logistic": 0}


def render(m, colors):
    s = m.get("message", "")
    for i, x in enumerate(m.get("data") or []):
        v = x.get("value")
        if x.get("type") == 2:
            v = colors.get(v, v)
        if isinstance(v, list):
            v = ",".join(map(str, v))
        s = s.replace("${%d}" % i, str(v))
    return s


def games(archives=ARCHIVES, player="Eric"):
    """Unique finished games with `player` in them: [(dir, final view, color)]. Two seats of the same
    game archive the same game twice; keep one."""
    out, seen = [], set()
    for d in sorted(glob.glob(os.path.join(archives, "*"))):
        fs = sorted(glob.glob(os.path.join(d, "final_*.json")))
        if not fs or not os.path.exists(os.path.join(d, "logs_by_gen.json")):
            continue
        v = json.load(open(fs[0], encoding="utf-8"))
        per = (v.get("game") or {}).get("globalsPerGeneration") or []
        color = next((p["color"] for p in v["players"] if p.get("name") == player), None)
        key = json.dumps(per)
        if not per or not color or key in seen:
            continue
        seen.add(key)
        out.append((d, v, color))
    return out


def plays_by_gen(gdir, view, player="Eric"):
    """{gen: [card names in play order]} for one player, from the game log."""
    colors = {p["color"]: p["name"] for p in view["players"]}
    logs = json.load(open(os.path.join(gdir, "logs_by_gen.json"), encoding="utf-8"))
    out = defaultdict(list)
    rx = re.compile(re.escape(player) + r" played (.+?)(?: \[.*)?$")
    for g, msgs in logs.items():
        for m in msgs:
            mm = rx.match(render(m, colors))
            if mm:
                out[int(g)].append(mm.group(1).strip())
    return dict(out)


def _prod_and_tags(names):
    from .evaluator_v1 import behaviors
    prod, tags = Counter(), Counter()
    for n in names:
        c = all_cards().get(n) or {}
        b = (behaviors().get(n) or {}).get("behavior") or {}
        for k, x in (b.get("production") or {}).items():
            if isinstance(x, (int, float)):
                prod[k] += x
        if c.get("type") != "event":
            for t in c.get("tags") or []:
                tags[t] += 1
    return prod, tags


def state_view(view, color, plays, gen):
    """The game as Eric saw it at the start of `gen` (approximate, see module doc)."""
    v = copy.deepcopy(view)
    g = v["game"]
    per = g["globalsPerGeneration"]
    G = len(per)
    src = START if gen == 1 else per[gen - 2]
    g.update(generation=gen, isTerraformed=False, phase="action")
    g["temperature"], g["oxygenLevel"], g["oceans"], g["venusScaleLevel"] = (
        src["temperature"], src["oxygen"], src["oceans"], src["venus"])
    if g.get("moon"):
        g["moon"].update(habitatRate=src.get("moon-habitat", 0), miningRate=src.get("moon-mining", 0),
                         logisticRate=src.get("moon-logistic", 0))
    before = [n for gg in sorted(plays) if gg < gen for n in plays[gg]]
    prod, tags = _prod_and_tags(before)
    me = next(p for p in v["players"] if p["color"] == color)
    final_tr = me.get("terraformRating", 20) or 20
    me.update(
        tableau=[{"name": n, "resources": 0} for n in before],
        megacredits=999, steel=0, titanium=0, plants=0, energy=0, heat=0,
        megaCreditProduction=prod.get("megacredits", 0), megacreditProduction=prod.get("megacredits", 0),
        steelProduction=prod.get("steel", 0), titaniumProduction=prod.get("titanium", 0),
        plantProduction=prod.get("plants", 0), energyProduction=prod.get("energy", 0),
        heatProduction=prod.get("heat", 0), tags=dict(tags),
        terraformRating=round(20 + (final_tr - 20) * (gen - 1) / max(1, G - 1)),
        victoryPointsBreakdown={},
    )
    v["thisPlayer"] = me
    v["cardsInHand"] = []
    v.pop("waitingFor", None)
    return v


def _is_project(name):
    return (all_cards().get(name) or {}).get("type") in PROJECT_TYPES


class _NoReqs:
    """Ignore card requirements while scoring (we can't rebuild them exactly mid-generation)."""
    def __enter__(self):
        from . import evaluator as ev
        self.ev, self.saved = ev, ev._reqs_ok
        ev._reqs_ok = lambda *a, **k: True
        return self

    def __exit__(self, *a):
        self.ev._reqs_ok = self.saved


def card_net(brain, name):
    cost = (all_cards().get(name) or {}).get("cost", 0) or 0
    return brain.project_net({"name": name, "calculatedCost": cost}, {})


def agreement(game_list=None, window=3, level=6, detail=False):
    """Pairwise agreement with Eric's play timing. Returns dict(overall=..., per_game=..., pairs=...)."""
    from .evaluator import Brain
    game_list = game_list if game_list is not None else games()
    tot_agree = tot_pairs = 0.0
    per_game, misses = {}, Counter()
    by_phase = defaultdict(lambda: [0.0, 0])
    with _NoReqs():
        for gdir, view, color in game_list:
            plays = plays_by_gen(gdir, view)
            G = len(view["game"]["globalsPerGeneration"])
            brain = Brain(level, {}, random.Random(1))
            agree = pairs = 0.0
            for gen in range(1, G + 1):
                brain.observe(state_view(view, color, plays, gen))
                now = [n for n in plays.get(gen, []) if _is_project(n)]
                later = [n for gg in range(gen + 1, min(G, gen + window) + 1)
                         for n in plays.get(gg, []) if _is_project(n)]
                if not now or not later:
                    continue
                val = {n: card_net(brain, n) for n in set(now + later)}
                ph = "early" if gen <= G * 0.4 else ("mid" if gen <= G * 0.75 else "late")
                for p in now:
                    for q in later:
                        a = 1.0 if val[p] > val[q] else (0.5 if val[p] == val[q] else 0.0)
                        agree += a
                        pairs += 1
                        by_phase[ph][0] += a
                        by_phase[ph][1] += 1
                        if a == 0.0:
                            misses[(q, p)] += 1
            per_game[os.path.basename(gdir)] = (agree / pairs if pairs else None, int(pairs))
            tot_agree += agree
            tot_pairs += pairs
    out = dict(overall=tot_agree / tot_pairs if tot_pairs else None, pairs=int(tot_pairs), per_game=per_game,
               by_phase={k: (a / n if n else None, n) for k, (a, n) in by_phase.items()})
    if detail:
        out["top_misses"] = misses.most_common(25)  # (bot preferred, Eric played first)
    return out


# ---------------------------------------------------------------- draft picks (games from Nov 2 on)

def _journal(gdir):
    path = os.path.join(gdir, "decision_journal.jsonl")
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def _pass_to(prompt):
    m = re.search(r"'value': '(\w+)'", prompt or "")
    return m.group(1) if m else None


def draft_picks(gdir, color):
    """Eric's draft picks, recovered from the two bot seats around him:
    [(gen, pack he was handed, his pick, public table at that moment, color he passed to)].
    The seat that passes to Eric shows his pack (its offer minus its pick); the seat after him is
    later offered that pack minus Eric's pick. Needs the 'offered' field (journals from Nov 2 on)."""
    rows = [r for r in _journal(gdir) if r.get("phase") in ("drafting", "initial_drafting")
            and isinstance(r.get("offered"), list)]
    out = []
    by_gen = defaultdict(list)
    for r in rows:
        by_gen[r.get("generation")].append(r)
    for gen, rs in sorted(by_gen.items(), key=lambda x: x[0] or 0):
        to_eric = [r for r in rs if _pass_to(r.get("prompt")) == color]
        others = [r for r in rs if _pass_to(r.get("prompt")) != color]
        for r in to_eric:
            picked = set(((r.get("response") or {}).get("cards")) or [])
            pack = [n for n in r["offered"] if n not in picked]
            if len(pack) < 2:
                continue
            for o in others:
                left = o["offered"]
                if len(left) == len(pack) - 1 and set(left) <= set(pack):
                    pick = (set(pack) - set(left)).pop()
                    names = {p.get("name"): p.get("color") for p in ((r.get("table") or {}).get("players") or [])}
                    out.append((gen, pack, pick, r.get("table"), names.get(o.get("seat"))))
                    break
    return out


def table_view(view, color, gen, table):
    """A view of the game for Eric from a logged public snapshot."""
    v = copy.deepcopy(view)
    g = v["game"]
    gl = (table or {}).get("globals") or {}
    g.update(generation=gen, isTerraformed=False, phase="action")
    for k_view, k_tab in (("temperature", "temperature"), ("oxygenLevel", "oxygen"), ("oceans", "oceans"),
                          ("venusScaleLevel", "venus")):
        if gl.get(k_tab) is not None:
            g[k_view] = gl[k_tab]
    if g.get("moon") and gl.get("moon"):
        h, m, l = (gl["moon"] + [0, 0, 0])[:3]
        g["moon"].update(habitatRate=h or 0, miningRate=m or 0, logisticRate=l or 0)
    pub = {p.get("color"): p for p in (table or {}).get("players") or []}
    for p in v["players"]:
        t = pub.get(p["color"])
        if t:
            p.update({k: x for k, x in t.items() if k != "tableau"})
            p["tableau"] = [{"name": n, "resources": r} for n, r in t.get("tableau") or []]
    v["thisPlayer"] = next(p for p in v["players"] if p["color"] == color)
    v["cardsInHand"] = []
    v.pop("waitingFor", None)
    return v


def draft_agreement(game_list=None, level=6):
    """Share of Eric's draft picks the bot would also make, and the mean rank of Eric's pick."""
    from .evaluator import Brain
    game_list = game_list if game_list is not None else games()
    hits = n = rank_sum = 0
    misses = []
    for gdir, view, color in game_list:
        for gen, pack, pick, table, nxt in draft_picks(gdir, color):
            if any((all_cards().get(x) or {}).get("type") in ("prelude", "ceo", "corporation") for x in pack):
                continue  # project-card drafts only; preludes and CEOs are picked by other code
            brain = Brain(level, {}, random.Random(1))
            brain.observe(table_view(view, color, gen, table))
            node = {"type": "card", "min": 1, "max": 1,
                    "title": {"message": "Select a card to keep and pass the rest to ${0}",
                              "data": [{"type": 2, "value": nxt}]},
                    "cards": [{"name": x, "calculatedCost": (all_cards().get(x) or {}).get("cost", 0)} for x in pack]}
            got = (brain.choose_cards(node, {}) or [None])[0]
            hits += got == pick
            n += 1
            order = sorted(pack, key=lambda x: -brain.cv(x))
            rank_sum += order.index(pick) if pick in order else len(pack)
            if got != pick:
                misses.append((os.path.basename(gdir), gen, pick, got, pack))
    return dict(picks=n, agree=hits / n if n else None, mean_rank=rank_sum / n if n else None, misses=misses)


# ---------------------------------------------------------------- game shape (all archived games)

def profile(gdir, view):
    """Per player, per generation: what they did, rebuilt from the log.
    {name: {gen: Counter(plays, buys, trades, colonies, sp:<name>, delegates, awards, milestones,
    prod_<res> (end of gen, cumulative), vp)}}"""
    colors = {p["color"]: p["name"] for p in view["players"]}
    logs = json.load(open(os.path.join(gdir, "logs_by_gen.json"), encoding="utf-8"))
    prod = {n: Counter() for n in colors.values()}
    out = {n: {} for n in colors.values()}
    vpg = {p["name"]: p.get("victoryPointsByGeneration") or [] for p in view["players"]}
    for g in sorted(logs, key=int):
        gen = int(g)
        cur = {n: Counter() for n in colors.values()}
        for m in logs[g]:
            d = m.get("data") or []
            who = colors.get(d[0].get("value")) if d and d[0].get("type") == 2 else None
            if who is None:
                continue
            msg = m.get("message", "")
            c = cur[who]
            if msg.startswith("${0} gained ${1}${2}") or msg.startswith("${0} lost ${1}${2}"):
                if len(d) >= 3 and d[2].get("type") == 16:
                    sign = 1 if "gained" in msg else -1
                    try:
                        prod[who][d[2]["value"]] += sign * int(d[1]["value"])
                    except (TypeError, ValueError):
                        pass
            elif msg.startswith("${0} played ${1}"):
                name = str(d[1].get("value")) if len(d) > 1 else ""
                if (all_cards().get(name) or {}).get("type") in PROJECT_TYPES:
                    c["plays"] += 1
            elif msg == "${0} ${1} ${2} card(s)" and len(d) > 2 and d[1].get("value") == "bought":
                c["buys"] += int(d[2].get("value") or 0)
            elif "to trade with" in msg:
                c["trades"] += 1
            elif msg.startswith("${0} built a colony"):
                c["colonies"] += 1
            elif msg.startswith("${0} used ${1} standard project"):
                c["sp:" + str(d[1].get("value"))] += 1
            elif msg.startswith("${0} sent ${1} delegate"):
                c["delegates"] += int(d[1].get("value") or 1)
            elif msg.startswith("${0} funded ${1} award"):
                c["awards"] += 1
            elif msg.startswith("${0} claimed ${1} milestone"):
                c["milestones"] += 1
            elif msg.startswith("${0} sold ${1} patents"):
                c["sold"] += int(d[1].get("value") or 0)
        for n in cur:
            for k, x in prod[n].items():
                cur[n]["prod_" + k] = x
            if gen - 1 < len(vpg.get(n, [])):
                cur[n]["vp"] = vpg[n][gen - 1]
            out[n][gen] = cur[n]
    return out


def shape(game_list=None, player="Eric"):
    """Eric vs the other seats, by thirds of the game: average per generation."""
    game_list = game_list if game_list is not None else games()
    keys = ("plays", "buys", "trades", "colonies", "delegates", "awards", "milestones", "sold",
            "prod_megacredits", "vp")
    acc = {"Eric": defaultdict(lambda: defaultdict(list)), "bots": defaultdict(lambda: defaultdict(list))}
    sps = {"Eric": Counter(), "bots": Counter()}
    for gdir, view, color in game_list:
        prof = profile(gdir, view)
        G = len(view["game"]["globalsPerGeneration"])
        for name, gens in prof.items():
            who = "Eric" if name == player else "bots"
            for gen, c in gens.items():
                ph = "early" if gen <= G / 3 else ("mid" if gen <= 2 * G / 3 else "late")
                for k in keys:
                    acc[who][ph][k].append(c.get(k, 0))
                for k, x in c.items():
                    if k.startswith("sp:"):
                        sps[who][(ph, k[3:])] += x
    def avg(xs):
        return round(sum(xs) / len(xs), 2) if xs else None
    table = {who: {ph: {k: avg(v) for k, v in d.items()} for ph, d in acc[who].items()} for who in acc}
    return table, sps


if __name__ == "__main__":
    r = agreement(detail=True)
    print("overall agreement %.3f over %d pairs" % (r["overall"], r["pairs"]))
    for k, v in r["by_phase"].items():
        print("  %-5s %.3f (%d pairs)" % (k, v[0], v[1]))
    for k, v in r["per_game"].items():
        print("  %s %s" % (k, v))
    d = draft_agreement()
    print("draft picks recovered: %d, bot agrees %s, mean rank of Eric's pick %s" % (d["picks"], d["agree"], d["mean_rank"]))
    t, sps = shape()
    keys = ("plays", "buys", "prod_megacredits", "trades", "colonies", "awards", "sold", "vp")
    print("game shape, average per generation:")
    print("  %-5s %-5s " % ("", "") + " ".join("%8s" % k[:8] for k in keys))
    for who in ("Eric", "bots"):
        for ph in ("early", "mid", "late"):
            print("  %-5s %-5s " % (who, ph) + " ".join("%8s" % t[who].get(ph, {}).get(k) for k in keys))
