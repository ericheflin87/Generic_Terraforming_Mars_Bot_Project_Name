# Lessons from game 5 (5p Tharsis), ended gen 11

Final: **Katya 148**, Eric 95, Grok 56, botGrok 43, Grokbot 38.

Expansions: Corp Era, promo, Venus, Colonies, Prelude+Prelude2, Turmoil, community, CEO, Moon.
Variants: draft, Merger, WGT. **requiresVenusTrackCompletion + requiresMoonTrackCompletion**.
Milestones: Terraformer (Eric), Gardener (Grok), Planner (botGrok). Hoverlord / Mayor / Builder / One Giant Step unclaimed.
Awards funded: **Miner + Landlord by botGrok (gen 2)**, **Banker by Grokbot (gen 5)** — all three won by humans.

## Final breakdown

| Seat | TR | MS | AW | Green | City | Cards | Moon | Neg | Total | Tableau | MC prod |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Katya | 45 | 0 | 12 | 4 | 15 | 66 | 6 | -2 | **148** | 67 | **63** |
| Eric | 40 | 5 | 4 | 3 | 14 | 28 | 1 | -2 | **95** | 56 | 56 |
| Grok | 20 | 5 | 5 | 5 | 5 | 16 | 0 | 0 | 56 | 25 | 7 |
| botGrok | 21 | 5 | 0 | 3 | 4 | 10 | 0 | 0 | 43 | 22 | 2 |
| Grokbot | 22 | 0 | 0 | 2 | 2 | 12 | 0 | 0 | 38 | 29 | 9 |

Moon rates all finished at 8. Katya took essentially the whole Moon (habitat/mining/logistic steps 6/6/4).

## Openings

- **Katya:** Junk Ventures + Merger → Saturn Systems; Metals Company + Spin-off Department; CEO Duncan.
- **Eric:** Utopia Invest + Merger → Sagitta Frontier Services; Venus L1 Shade; CEO Faraday.
- **Grokbot:** Nirgal Enterprises; Loan + Giant Solar Collector; CEO Naomi.
- **Grok:** Curiosity II; Established Methods + Io Research Outpost; CEO Van Allen.
- **botGrok:** Helion; Mohole Excavation + Early Settlement; CEO Yvonne.

Bots ran **pre-meta engine until ~11:14 PM ET (gen 9–10)**; meta engine after that. Gen 8: all three bought zero cards (moon-pace bug, patched mid-game).

## What Katya did well
1. **Moon as the real game.** With Venus+Moon completion required, Mars tracks are not the clock. She put ~30+ VP into Moon cards (Luna Senate 11, Copernicus Tower 11, Pride of the Earth Arkship 10, Off-World City Living 7) and drove all three moon rates.
2. **Income monster.** 63 MC production. Merger into Saturn Systems + Metals Company + science/space engine (Anti-Gravity, Warp Drive, Interplanetary Trade) snowballed.
3. **Award gifts accepted.** Won Landlord (21 tiles) and Banker (63) that bots funded; 2nd on Miner.
4. **Card volume.** 67-card tableau, 66 card VP — in an 11-gen game that is the winning plan.

### How Katya could improve
- She took **zero milestones** while Planner/Gardener/Terraformer went to others (15 VP left on the table). With her tile/tag count she could have contested Builder or One Giant Step earlier.
- Duncan's -2 VP is fine if the OPG paid, but in a 148-point runaway it's a free reminder to cash OPGs at peak.

## What Eric did well
1. **Solid 2nd in a 5p Moon game.** Utopia Invest + Sagitta + Faraday is a coherent steel/Ti → colonies/Moon line. 5 colonies, Space Port Colony, Security Fleet (5), Fish, Refugee Camps.
2. **Terraformer milestone** claimed on time (gen 6). TR 40 kept him in contention.
3. **Kept buying cards** through mid/late game while bots whiffed gen 8. Cities 14 VP from adjacency.
4. **Didn't fund awards he was losing.** Took 2nd on Landlord and Banker for free (4 VP) because bots paid.

### How Eric could improve (candid)
- **Moon was underplayed vs Katya.** 2 moon tiles and 1 moon VP vs her 8 tiles / ~30 moon card VP. With Utopia Invest steel income he should have contested Lunar Magnate / moon rates harder once it was clear Venus+Moon were the clock.
- **Card VP 28 vs Katya's 66.** Good resource cards (Security Fleet, Fish, Refugee Camps) but not enough multipliers. Hate-draft or contest Luna Senate / Copernicus Tower / Arkship when they appear.
- **Banker was winnable longer.** 56 MC prod finished 2nd to 63 — one more income spike or denying her Advertising/Interplanetary Trade line narrows that.
- Merger into a higher-synergy second corp (or earlier Moon focus) might have flipped 2nd into a real fight for 1st.

## Bot failures (largest first)

1. **Award funding gifts (12+4 VP to humans).** botGrok funded Miner + Landlord in gen 2; Grokbot funded Banker in gen 5. Final standings: Landlord Katya 21 / botGrok 5; Miner Grok 25 / botGrok 4; Banker Katya 63 / Grokbot 9. Pre-meta projection treated early leads / empty growth as safe. **Never fund when trailing now or projected to lose after growth.**
2. **Ignored the Moon.** Zero moon tiles, zero moon rate steps from all three bots while Katya soloed the track. `logisticRate` API key was misread as `logisticsRate` (moon_left wrong). Moon card bias too soft; Moon SPs not valued.
3. **Starved card VP / card buys.** Tableau 22–29 vs 56–67. Gen 6–8 empty buys (moon pace → gens_left collapse, patched mid-game). Even after the patch, bots undervalued resource-VP and tag-multiplier cards that win long Moon games.
4. **Income gap.** MC prod 2 / 7 / 9 vs 63 / 56. Helion was a weak 5p pick; Nirgal/Curiosity never found an engine. Negative/low income not fixed hard enough.
5. **5p pacing wrong for this ruleset.** META "5p is short (~7–9)" does **not** apply when Venus+Moon completion is required — this went 11 gens. Bots needed long-game engine + Moon + card VP, not a short TR rush.
6. **Helion / Early Settlement / Loan** openings put bots behind on cash and tempo before the midgame even started.

## Fixes landed (post-game)

- `logisticRate` / `logisticsRate` accepted in `moon_left`.
- Award projection: compute scores ourselves; Banker/Miner/Landlord/Thermalist growth from real production; refuse fund unless P(1st) high **and** projected margin comfortable **and** not currently trailing. Stricter in long games / 4–5p.
- Moon card bias raised; Moon SPs boosted when rates remain; buy floor prefers moon tags; resource-VP and tag-multiplier valuation scaled with G.
- Unit tests for logisticRate, Banker/Landlord refusal, moon buy path.
- Local validation (new `6` vs pre-meta `6p`):
  - 2p Corp+Prelude ×8: **4–4** (avg VP 150.5 vs 158.6)
  - 4p Corp+Prelude ×6: wins tied; avg VP 75.8 vs 72.6
  - 2p Moon+Venus required ×4: **3–1**, avg VP **308 vs 247**
  - 5p Moon+Venus required ×3: avg rank **2.88 vs 3.14**, firsts 2 vs 1
