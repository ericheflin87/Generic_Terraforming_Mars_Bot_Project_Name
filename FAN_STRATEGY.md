# Fan / non-core strategy (first principles + self-play + our games)

Published meta for CEOs, Merger, Prelude 2, The Moon (with track completion),
community corps/colonies, and World Government Terraforming is thin or absent.
This file is **our** strategy: card economics, local self-play, and lessons from
Eric's games. Soft biases only — the evaluator still reads the live table.

## First-principles economics

Convert everything to "M€-now", then to end-game VP via remaining generations `G`.

| Thing | Rough M€ (early, G≳6) | Late (G≲2) |
|---|---|---|
| 1 TR | ~1 VP + ~G M€ income ≈ 8–12 | ~1 VP only (~5–7 M€) |
| +1 MC production | ~G | near 0 |
| +1 steel / titanium prod | ~1.8G / ~2.6G | low |
| +1 plant prod | greenery race or ~1.6G | greenery VP if O₂ left |
| Card draw | option value ≈ 3–6 if you can play it | ~1–2 |
| Global discount −2 | ~2 × cards_played_remaining | small |
| 1 city (2p) | placement + future greenery adjacency | often 3–8 VP |
| Milestone | 5 VP for 8 M€ ≈ steal if qualified | still strong |
| Award (if you win) | 5 VP; **0 if you don't** | fund only when projected win |
| CEO OPG | one-shot; value = peak use, not gen-1 filler | force if G≤2 and still +EV |

**Rule of thumb:** income and discounts compound; flat VP and one-shot stock don't.
When Moon/Venus completion stretches `G`, compounders win. When 5p + WGT rushes
Mars tracks, take TR and milestones instead.

## CEOs (fan expansion)

Selection: pick the CEO whose *peak* OPG (or passive) matches our corp and the
enabled expansions. Passives (Van Allen, Faraday, Gordon, Naomi ongoing) need no
timing. OPG timing is already in `tmbot/ceo.py`:

- **Board scalers** (Jansson, Gaia, Yvonne, Ulrich, Apollo): wait until tiles /
  oceans / colonies / moon rates exist. Never gen-1 on empty board (live bug).
- **This-gen activators** (Greta, Ingrid, Rogers, Xavier): fire at the start of a
  generation where we will raise TR / place tiles / play Venus / need wild tags.
- **Early preference** (Asimov free award, Duncan VP side): gens 1–4.
- **Cash/late** (Floyd discount scales with gen, Stefan sell-hand): mid–late.
- **Politics** (Oscar, Petra, Zan): when Turmoil is on and a swing matters.
- **Colonies** (Naomi, Maria, Huan, Yvonne): with Colonies enabled.
- **Venus** (Quill, Rogers, Will, Xu): with Venus + floater/tag lines.
- **Moon** (Apollo, Neil): only with Moon; Apollo scales with moon tiles/rates.

Self-play signal to watch: OPG used in gen ≤2 with value <6 M€ correlates with
losses; Van Allen / Clarke / Greta (on TR turns) correlate with wins.

## Merger (twoCorpsVariant)

Pay 42 M€ for a second corp after Merger prelude.

1. Prefer **high starting MC** so post-fee cash ≥ ~20 (else you stall gen 1).
2. Pair **orthogonal engines**: income corp + tag/draw corp (e.g. CrediCor-style
   cash + Point Luna / Aridor / Saturn), or steel/Ti corp + building/space line.
3. Avoid two low-start corps, or two that both need the same scarce tag.
4. Community high-start traps: **Midas** (120 MC, no ability) is pure cash — fine
   as merger #2 for solvency, weak as primary plan. **Athena** (62) similar.

Bot hook: `corp_value` already biases start MC under Merger; add pairing bonus
when second corp's tags/production don't overlap the first.

## Prelude 2

No published tier list we trust. Value from effects:

**Strong defaults (income / flexibility):**
- Space Lanes (space discount — compounds)
- Colony Trade Hub / Early Colonization / Old Mining Colony (colonies pace)
- Industrial Complex, Suitable Infrastructure (prod)
- Nobel Prize, Focused Organization (cards/science)
- Venus Contract / Venus L1 Shade / Atmospheric Enhancers (Venus lines)
- Corridors of Power / High Circles / Rise To Power (Turmoil)
- World Government Advisor (WGT interaction)
- Board of Directors, Applied Science

**Caution:**
- Recession (hurts table income — only if we rush and opponents engine)
- Preservation Program / Terraforming Deal (tempo vs engine depends on `G`)
- Project Eden (narrow)

Treat like Prelude 1: engine players avoid free global raises; rushers take them.

## The Moon (esp. requiresMoonTrackCompletion)

Mars-track pace **does not** predict Moon end. Habitat / Mining / Logistics must
all finish. Our live bug: counting moon steps at Mars pace → `gens_left≈3` →
zero card buys. Floor `gens_left` by a slow moon pace (~0.9–1.5 rates/gen).

Strategy:
- Advance the **lagging** moon rate (like WGT on Mars).
- Moon tiles that raise a rate + give production are dual-purpose engine.
- Standard projects on Moon when steel/Ti allow and a rate is stuck.
- Corps: Luna Trade Federation / Luna First / Crescent Research / Nanotech /
  Darkside Syndicate — prefer when Moon is required; else soft priority only.
- CEO Apollo/Neil only with Moon on.

## Community corporations (first principles)

| Corp | Start | Read |
|---|---|---|
| Midas | 120 | Pure cash; merger buddy or open-buy monster; no engine |
| Athena | 62 | High cash; need a plan from cards |
| Aerotech | 48 | Space-leaning |
| Agricola Inc | 40 | Plant/food line |
| Curiosity II | 40 | Draw/science curiosity — needs card flow |
| Eris | 46 | Situational |
| Incite | 32 | Low cash; politics/Turmoil |
| Junk Ventures | 43 | Discard/synergy |
| Playwrights | 38 | Events replay — needs events |
| Project Workshop | 39 | Active-card workshop |
| United Nations Mission One | 40 | TR/UNMI-adjacent |

Bias: high start MC is flexible; low start needs an immediate engine prelude.
Incite/Playwrights/Workshop only when their niche is on the table.

## World Government Terramoil / WGT (solarPhaseOption)

Each solar phase raises one global parameter for free.

- **Rushers:** put WGT on the **lagging Mars** track (temp/O₂/oceans). Never Venus
  if Venus isn't required for the end.
- **Engine / long Moon games:** WGT on a track we don't need yet can be OK; prefer
  not ending Mars while Moon/Venus still incomplete if we need more gens.
- Bot: when choosing a WGT parameter, score by (our end_bias + TR value if we
  benefit + whether that track is the bottleneck for game end).

## Colonies (community tiles too)

Same as core: Luna/Ceres first for economy; trade most gens; energy for free
trades. Community colonies: value by trade bonus M€-equivalent using the same
stock/production table — no special script.

## What we measure in self-play (local server only)

1. New evaluator vs pre-meta v2 (`6` vs `6p`) in 2p and 4p — primary capability gate.
2. Spot checks: CEO OPG gen of first use; award funds while trailing (should be ~0);
   card buys in gens 1–4 when Moon completion on; city count in 2p by end.
3. Optional ablations via `TMBOT_ABL` (already supported).

Results live in tournament JSON under `/tmp/tm-tourney-*.json` and DEVLOG.md updates.

## Implementation map

- `META.md` — published core meta
- `FAN_STRATEGY.md` — this file
- `tmbot/meta_priors.py` — soft CORP/PRELUDE/CEO/Moon biases
- `tmbot/ceo.py` — OPG timing (unchanged contract; priors feed selection)
- `tmbot/evaluator.py` — rollout + priors + placement + buy curve + WGT choice
