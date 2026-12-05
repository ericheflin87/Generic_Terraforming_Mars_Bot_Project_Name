"""Legal-move generation over the server's waitingFor input tree.

Every response is built only from what the server offers. A `Policy` scores choices; level 0 is random.
"""
import random
import re
import re

SPENDABLE = ["megacredits", "heat", "steel", "titanium", "plants", "microbes", "floaters",
             "lunaArchivesScience", "spireScience", "seeds", "auroraiData", "graphene", "kuiperAsteroids"]


def text(t):
    if isinstance(t, dict):
        s = t.get("message", "")
        for d in t.get("data", []) or []:
            s = s.replace("${%d}" % (t["data"].index(d)), str(d.get("value", "")), 1)
        return s
    return str(t or "")


class Infeasible(Exception):
    """This sub-input has no legal answer we can construct; parent OR should pick another branch."""


def is_undo(o):
    return text(o.get("title")).strip().lower() == "undo last action"


def empty_payment():
    return {k: 0 for k in SPENDABLE}


class RandomPolicy:
    """Picks uniformly among legal choices, with light nudges so games terminate."""
    def __init__(self, rng=None):
        self.rng = rng or random.Random()

    def choose_or(self, node, ctx):
        opts = node["options"]
        return self.rng.randrange(len(opts))

    def choose_cards(self, node, ctx):
        cards = [c for c in node["cards"] if not c.get("isDisabled")]
        lo, hi = node.get("min", 0), min(node.get("max", 1), len(cards))
        lo = min(lo, hi)
        n = self.rng.randint(lo, hi)
        return [c["name"] for c in self.rng.sample(cards, n)]

    def choose_space(self, node, ctx):
        return self.rng.choice(node["spaces"])

    def choose_amount(self, node, ctx):
        return self.rng.randint(node["min"], node["max"])

    def choose(self, seq, ctx):
        return self.rng.choice(list(seq))


def _ti_value(opts, me):
    """Titanium's worth for this payment. Luna Trade Federation may spend titanium where it isn't
    normally allowed, at 1 M€ less (server Player.payingAmount). Counting it at full value
    underpaid a 5 M€ delegate with 2 M€ + 1 Ti; the server rejected it every retry and the seat hung."""
    v = me.get("titaniumValue", 3)
    return v - 1 if not opts.get("titanium") and opts.get("lunaTradeFederationTitanium") else v


def pay(cost, opts, me, card=None, alt_first=False):
    """Build a Payment covering `cost`. Default MC first; alt_first spends steel/titanium etc. first
    (what strong players do), keeping MC for other plays."""
    if alt_first:
        return _pay_alt_first(cost, opts, me, card)
    p = empty_payment()
    mc = me.get("megacredits", 0)
    rest = cost
    p["megacredits"] = min(mc, rest)
    rest -= p["megacredits"]
    values = {"steel": me.get("steelValue", 2), "titanium": _ti_value(opts, me), "heat": 1,
              "plants": 3, "microbes": 2, "floaters": 3, "seeds": 5, "graphene": 4}
    avail = {"heat": me.get("heat", 0), "steel": me.get("steel", 0), "titanium": me.get("titanium", 0),
             "plants": me.get("plants", 0)}
    if card is not None:
        for k in ("microbes", "floaters", "seeds", "graphene", "lunaArchivesScience", "spireScience",
                  "auroraiData", "kuiperAsteroids"):
            if isinstance(card.get(k), int):
                avail[k] = card[k]
    for k in ("heat", "steel", "titanium", "plants", "microbes", "floaters", "seeds", "graphene"):
        if rest <= 0:
            break
        allowed = opts.get(k) or (k == "titanium" and opts.get("lunaTradeFederationTitanium"))
        if not allowed or avail.get(k, 0) <= 0:
            continue
        v = values.get(k, 1)
        use = min(avail[k], -(-rest // v))
        p[k] = use
        rest -= use * v
    if rest > 0:
        raise Infeasible("cannot afford")
    # trim MC overpayment if alternatives over-covered
    over = -rest
    if over > 0:
        p["megacredits"] = max(0, p["megacredits"] - over)
    return p


def _pay_alt_first(cost, opts, me, card):
    p = empty_payment()
    rest = cost
    vals = {"titanium": _ti_value(opts, me), "steel": me.get("steelValue", 2), "seeds": 5, "graphene": 4,
            "floaters": 3, "microbes": 2, "plants": 3}
    for k in ("titanium", "steel", "seeds", "graphene", "floaters", "microbes"):
        allowed = opts.get(k) or (k == "titanium" and opts.get("lunaTradeFederationTitanium"))
        have = (card or {}).get(k) if k not in ("titanium", "steel") else me.get(k, 0)
        if not allowed or not have or rest <= 0:
            continue
        use = min(have, rest // vals[k])  # never overpay with alternatives
        p[k], rest = use, rest - use * vals[k]
    if rest > me.get("megacredits", 0):
        # fall back: allow one overpaying unit or heat
        for k in ("titanium", "steel"):
            allowed = opts.get(k)
            if allowed and me.get(k, 0) > p[k] and rest > me.get("megacredits", 0):
                p[k] += 1; rest -= vals[k]
        if rest > me.get("megacredits", 0) and opts.get("heat"):
            h = min(me.get("heat", 0), rest - me.get("megacredits", 0)); p["heat"] = h; rest -= h
    rest = max(0, rest)
    if rest > me.get("megacredits", 0):
        raise Infeasible("cannot afford")
    p["megacredits"] = rest
    return p


def _neutral_and_reserve(ctx, party_name):
    """min(neutral delegates in party_name, our delegates in reserve), or None if unknown."""
    view = ctx.get("view") or {}
    t = ((view.get("game") or {}).get("turmoil")) or {}
    me = (ctx.get("me") or {}).get("color")
    def count(dels, color):
        n = 0
        for d in dels or []:
            if isinstance(d, dict) and d.get("color") == color:
                n += int(d.get("number") or 1)
            elif d == color:
                n += 1
        return n
    party = next((p for p in t.get("parties") or [] if isinstance(p, dict) and p.get("name") == party_name), None)
    if party is None:
        return None
    cap = count(party.get("delegates"), "neutral")
    if t.get("reserve") is not None and me:
        cap = min(cap, count(t.get("reserve"), me))
    return cap


def build(node, policy, ctx):
    """Return an InputResponse dict for one PlayerInputModel node."""
    t = node["type"]
    me = ctx["me"]
    if t == "option":
        return {"type": "option"}
    if t == "or":
        # HARD RULE (Eric): never undo. Hide the undo option from every policy.
        keep = [j for j, o in enumerate(node["options"]) if not is_undo(o)]
        if node is ctx.get("root"):  # top-level branches the server kept rejecting this turn
            keep = [j for j in keep if j not in ctx.get("ban_top", set())] or keep
        while keep:
            sub = dict(node, options=[node["options"][j] for j in keep])
            i = keep[policy.choose_or(sub, ctx)]
            try:
                return {"type": "or", "index": i, "response": build(node["options"][i], policy, ctx)}
            except Infeasible:
                keep.remove(i)
        raise Infeasible("no feasible option")
    if t == "and":
        subs = node["options"]
        if len(subs) > 1 and all(o["type"] == "amount" and o.get("min", 0) == 0 for o in subs) \
                and len({o["max"] for o in subs}) == 1:
            # "gain N resources of your choice" style: amounts must sum to N; put them all on one resource
            pref = ["titanium", "steel", "plants", "megacredits", "energy", "heat"]
            names = [text(o.get("title")).lower() for o in subs]
            pick = min(range(len(subs)), key=lambda i: next((j for j, w in enumerate(pref) if w in names[i]), 9))
            if getattr(policy, "level", 6) <= 2 and policy.rng.random() < 0.3:
                pick = policy.rng.randrange(len(subs))
            return {"type": "and", "responses": [{"type": "amount", "amount": (o["max"] if i == pick else 0)}
                                                 for i, o in enumerate(subs)]}
        ttl = text(node.get("title")).lower()
        if subs and "steal" in ttl and all(o["type"] == "amount" for o in subs):
            # Road Piracy: one amount per opponent, and the total is capped (6 steel or 4 titanium).
            # Asking for every opponent's whole stock was refused 9 times in 96 bench games (Nov 16).
            m = re.search(r"(\d+)", ttl)
            left = int(m.group(1)) if m else (4 if "titanium" in ttl else 6)
            take = [0] * len(subs)
            for i in sorted(range(len(subs)), key=lambda i: -(subs[i].get("max") or 0)):
                take[i] = min(left, subs[i].get("max") or 0)
                left -= take[i]
            return {"type": "and", "responses": [{"type": "amount", "amount": n} for n in take]}
        lim = re.search(r"steal (?:up to )?(\d+) (steel|titanium)", text(node.get("title")).lower())
        if lim and subs and all(o["type"] == "amount" for o in subs):
            # Road Piracy: one amount per opponent, and the total is capped (6 steel or 4 titanium).
            # The bot asked for every opponent's whole stock; 16 rejections in 96 bench games (Nov 16),
            # and after both options were refused the card stole nothing. Take from the biggest stock first.
            left, amounts = int(lim.group(1)), [0] * len(subs)
            for i in sorted(range(len(subs)), key=lambda i: -(subs[i].get("max") or 0)):
                amounts[i] = min(left, subs[i].get("max") or 0)
                left -= amounts[i]
            return {"type": "and", "responses": [{"type": "amount", "amount": a} for a in amounts]}
        kinds = [o.get("type") for o in subs]
        if kinds == ["amount", "party"]:
            # Collusion (Underworld): send 1-2 of our delegates to replace neutral ones in a party.
            # The server only accepts as many as that party has neutral delegates (and we have in
            # reserve). Nov 27 live: Host asked for 2 in parties with 1 and was rejected 16 times.
            # Only parties with a neutral delegate to replace are legal (Dec 4 live: SLUTERODACTYL
            # picked Reds with none and was refused for 77 s).
            pnode = subs[1]
            legal = [p for p in pnode.get("parties") or [] if (_neutral_and_reserve(ctx, p) or 0) >= 1]
            if legal and len(legal) < len(pnode.get("parties") or []):
                pnode = dict(pnode, parties=legal)
            party = build(pnode, policy, ctx)
            n = policy.choose_amount(subs[0], ctx)
            cap = _neutral_and_reserve(ctx, party.get("partyName"))
            if cap is not None:
                n = max(subs[0].get("min", 1), min(n, cap))
            return {"type": "and", "responses": [{"type": "amount", "amount": n}, party]}
        return {"type": "and", "responses": [build(o, policy, ctx) for o in node["options"]]}
    if t == "initialCards":
        return {"type": "initialCards", "responses": [build(o, policy, ctx) for o in node["options"]]}
    if t == "card":
        return {"type": "card", "cards": policy.choose_cards(node, ctx)}
    if t == "projectCard":
        banned = ctx.setdefault("banned", set())
        cards = [c for c in node["cards"] if not c.get("isDisabled") and c["name"] not in banned]
        if not cards:
            raise Infeasible("no playable card")
        res = {k: node.get(k, 0) for k in ("microbes", "floaters", "seeds", "graphene", "lunaArchivesScience",
                                           "spireScience", "auroraiData", "kuiperAsteroids")}
        from .briefing import all_cards
        while cards:
            c = policy.choose(cards, ctx) if not hasattr(policy, "choose_project") else policy.choose_project(cards, ctx)
            tags = set((all_cards().get(c["name"]) or {}).get("tags", []))
            po = dict(node.get("paymentOptions", {}))
            sp = c.get("standardProjectCanPayWith")
            if isinstance(sp, dict):  # standard project: steel/titanium per the project, not tags
                tags = tags | ({"building"} if sp.get("steel") else set()) | ({"space"} if sp.get("titanium") else set())
            po["steel"] = po.get("steel", True) and "building" in tags
            po["titanium"] = po.get("titanium", True) and "space" in tags
            # card-resource payments are corp-specific; only use when the server exposes a count
            # Units a card makes you spend on top of its price (Moon cards) can't also pay for it.
            # 60 live rejections ("1 units of steel must be reserved for Mare Serenitatis Mine"),
            # each one a retry and sometimes a worse move.
            ru = c.get("reserveUnits")
            if not isinstance(ru, dict):
                try:
                    from .evaluator import reserve_units
                    ru = reserve_units(c["name"])
                except Exception:
                    ru = {}
            me_pay = me
            if any(ru.get(k) for k in ("steel", "titanium", "heat", "plants", "megacredits")):
                me_pay = dict(me)
                for k in ("steel", "titanium", "heat", "plants", "megacredits"):
                    if ru.get(k):
                        me_pay[k] = max(0, (me.get(k, 0) or 0) - ru[k])
            try:
                ctx["last_card"] = c["name"]
                return {"type": "projectCard", "card": c["name"],
                        "payment": pay(c.get("calculatedCost", 0), po, me_pay, res, getattr(policy, "alt_first", False))}
            except Infeasible:
                cards = [x for x in cards if x is not c]
        raise Infeasible("no affordable card")
    if t == "payment":
        res = {k: node.get(k, 0) for k in ("seeds", "auroraiData", "kuiperAsteroids", "spireScience")}
        return {"type": "payment", "payment": pay(node["amount"], node.get("paymentOptions", {}), me, res,
                                                  getattr(policy, "alt_first", False))}
    if t == "space":
        if not node["spaces"]:
            raise Infeasible("no space")
        return {"type": "space", "spaceId": policy.choose_space(node, ctx)}
    if t == "player":
        if hasattr(policy, "choose_player"):
            return {"type": "player", "player": policy.choose_player(node, ctx)}
        return {"type": "player", "player": policy.choose(node["players"], ctx)}
    if t == "delegate":
        return {"type": "delegate", "player": policy.choose(node["players"], ctx)}
    if t == "party":
        return {"type": "party", "partyName": policy.choose(node["parties"], ctx)}
    if t == "colony":
        names = [c["name"] for c in node["coloniesModel"]]
        if hasattr(policy, "choose_colony"):
            return {"type": "colony", "colonyName": policy.choose_colony(names, node, ctx)}
        return {"type": "colony", "colonyName": policy.choose(names, ctx)}
    if t == "amount":
        return {"type": "amount", "amount": policy.choose_amount(node, ctx)}
    if t == "productionToLose":
        pp = node["payProduction"]
        need = pp["cost"]
        units = {k: max(0, int(v)) for k, v in pp["units"].items()}  # MC production may be negative
        out = {k: 0 for k in units}
        keys = list(units)
        policy.rng.shuffle(keys)  # randomized split; server rejections drive retries to a valid one
        for k in sorted(keys, key=lambda k: k != "heat" and policy.rng.random() < 0.5):
            take = min(units[k], need, policy.rng.choice([need, max(1, need // 2), 2]))
            out[k], need = out[k] + take, need - take
        for k in keys:
            if need <= 0:
                break
            take = min(units[k] - out[k], need)
            out[k], need = out[k] + take, need - take
        return {"type": "productionToLose", "units": out}
    if t == "aresGlobalParameters":
        return {"type": "aresGlobalParameters", "response": {
            "lowOceanDelta": 0, "highOceanDelta": 0, "temperatureDelta": 0, "oxygenDelta": 0}}
    if t == "globalEvent":
        return {"type": "globalEvent", "globalEventName": policy.choose(node["globalEventNames"], ctx)}
    if t == "policy":
        ids = node.get("policies") or node.get("options") or []
        pid = policy.choose([p.get("id", p) if isinstance(p, dict) else p for p in ids], ctx)
        return {"type": "policy", "policyId": pid}
    if t == "resource":
        return {"type": "resource", "resource": policy.choose(node["include"], ctx)}
    if t == "resources":
        u = {k: 0 for k in ("megacredits", "steel", "titanium", "plants", "energy", "heat")}
        u[policy.choose(list(u), ctx)] = node["count"]
        return {"type": "resources", "units": u}
    if t == "claimedUndergroundToken":
        n = node.get("min", 0)
        idx = list(range(len(node["tokens"])))
        return {"type": "claimedUndergroundToken", "selected": policy.rng.sample(idx, n)}
    if t == "deltaProject":
        return {"type": "deltaProject", "amount": policy.choose(node["validSteps"], ctx)}
    raise ValueError(f"unknown input type {t}")
