# Post-game notes — s3d9265a19401 (ended 2026-10-29)

3p Amazonis + Venus + Colonies + Prelude 1/2 + Turmoil + Community + CEOs + Merger + WGT + draft. Venus required. Katya not in this game.

## Final scores

| Seat | Color | VP | TR | Tableau | Final M€ prod | Cards played (log) | Buys (cards) | Patent sells |
|------|-------|----|----|---------|---------------|--------------------|--------------|--------------|
| **Eric** | red | **220** | 59 | 93 | **85** | **93** | 34 | **0** |
| Grok | black | 51 | 22 | 25 | 19 | 25 | 31 | 26+ cards |
| botGrok | yellow | 47 | 28 | 22 | 4 | 22 | 27 | many |

VP by generation:
- Eric:   23 → 25 → 25 → 27 → 30 → 42 → 60 → 73 → 85 → 110 → 152 → **220**
- Grok:   19 → 19 → 18 → 18 → 18 → 17 → 21 → 21 → 26 → 31 → 41 → **51**
- botGrok: 24 → 23 → 22 → 24 → 28 → 27 → 27 → 31 → 31 → 30 → 42 → **47**

Eric milestones: Terran, Landshaper (gen 7). Awards funded (all 1st): Innovator (g7), Physicist (g11), Venuphile (g11).
botGrok: Lobbyist milestone. Grok: none.

Corps/CEOs (tableau head):
- Eric: Junk Ventures + Research Network (Merger) / Aerotech / Oscar
- Grok: Polyphemos / Dome Farming / Naomi
- botGrok: ThorGate / UNMI Contractor / Greta

## Where the bots fell behind (biggest gaps)

1. **Card play rate (93 vs 25/22).** Bots bought almost as many cards as Eric (~27–34) but played ~1/4 of them. Eric’s play:buy ratio in aggregate data is ~2.3; bots sold or sat. Root of the VP crater.
2. **M€ production engine (85 vs 19 / 4).** botGrok finished at **4** M€/gen — no engine. Grok’s Polyphemos gave +5 MCp start but the bot still never scaled tags/income (Interplanetary Trade / Miranda / Immigration-class). Without income, late board is unreachable.
3. **Patent dumping (Eric 0 sells; bots dumped constantly).** Grok sold 6+8+5+2+5 across mid/late; botGrok sold almost every generation from gen 4. Eric never sold a patent this game — he played or held.
4. **Colonies (Eric built 6; bots built 0).** Eric: Triton×2, Pallas, Ganymede, Venus, Titan + 20 trades. Grok: 2 trades, 0 colonies. botGrok: 11 trades, 0 colonies. Missing colony income and trade volume.
5. **Late cash-out SPs.** Eric gen 11–12: City×5 + Greenery×9 + Air Scrapping. Bots mostly Sell Patents / a couple Asteroids. No greenery/city flood → no board VP (Eric city 33 + greenery 22 vs bots’ single digits).

## Eric’s pattern this game (to clone)

- Early: play cards + colony builds; buy ~2–3/gen; lobby some; **no patent sells**.
- Mid: keep playing, trade every gen, claim milestones, fund awards he leads.
- Late (~g10+): explode plays (18 cards in gen 10 alone) then City/Greenery/Air Scrapping spam.
- Engine→VP switch visible in VP curve around gen 6–7 (30→42→60), matching ~76% model switch.

## Fixes applied after this game

- Full gen 1–12 logs + finals saved under `data/eric_replays/live/` and `data/eric_replays/s3d9265a19401/`.
- Rebuilt `eric_style` from 6 games → **1636** Eric actions; **blend 0.35 → 0.65**.
- Stronger phase cloning: play_card / colony / trade boosts; sell_patents heavily penalized when solvent; late SP greenery/city bias; pass penalized when affordable cards or blue actions remain.
- Evaluator: production-first play value raised; don’t mass-sell when a near-term playable card exists; SP menu uses Eric SP rates.
- Tests: 31/31 pass (4 new cloning tests).

