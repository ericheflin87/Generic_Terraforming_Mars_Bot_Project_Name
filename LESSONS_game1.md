# Lessons from game 1 (sd3dd9112597f, Oct 26 2026)

Final: Eric 263, botgrok (yellow) 62, grokbot (red) 62. 15 gens, Amazonis, 3p, CorpEra+Venus+Colonies+Turmoil+Prelude/P2+CEOs+Community, WGT, 2-corp, Venus required.
Raw data: ~/.local/share/tmbot/gamelog/ (players_genN.json, logs_final.json, log_final.txt).

## What Eric did that the bots should learn
- Built the economy first. TR stayed at ~20 for gens 1-10, while titanium prod went 0→10, steel prod to 4, and colonies to 5. Then from gen 11 he cashed it in (TR 21→63, cities 1→14).
- Colonies early and every gen. He started with 3 colonies (Poseidon), traded about 3 times a gen from gen 11, and ended with 6. The bots ended with 0 colonies.
- Milestones as soon as eligible: Sponsor gen 8, Hoverlord gen 9.
- Built tag density for awards: 34 building, 18 Venus, 18 science. He won all 3 funded awards for 15 VP.
- Volume: 129 tableau cards. He bought 2-5 cards every gen and almost never passed early.
- Mass standard projects at the end: in gen 12, 4 Air Scrapping + 2 Asteroid; gen 14, 5 cities; gen 15, 10 greeneries. Greenery 25 VP and city 50 VP.

## Prioritized bot rewrites (not implemented yet)
1. **Game-length model.** Count every required track, including Venus when requiresVenusTrackCompletion, and use observed raise rates per gen instead of a fixed constant. The bots thought the game ended next gen for ~8 gens, so they bought nothing and hoarded 150 M€. (Partly patched at 18:09.)
2. **Engine phase vs cash-out phase planning.** Use explicit phases: invest in production, card draw and colonies while gens_left > 3, then convert everything to TR, VP and tiles. Project an MC-per-VP rate per phase.
3. **Spend-it-all rule.** Every gen, a seat should end near 0 M€ (keeping only next gen's buy budget). Rank sinks: playable cards > card actions > trades > milestones > SP (greenery/city/aquifer/asteroid/air scrapping) > delegates. Passing is never preferred while a positive-value sink exists.
4. **Colonies.** Build colonies early (SP 17 M€), get a fleet, and trade every gen while the trade value is above cost. Value colony tracks properly.
5. **Draft and buy valuation.** Card value should include production × gens left, tags toward milestones and awards, and synergy with the tableau. Hate-draft cards that feed an opponent's leading award or engine.
6. **Milestones.** Track progress toward each unclaimed milestone and race for them. Landshaper, Merchant and Lobbyist were reachable and never targeted.
7. **Awards.** Only fund when leading by a safe margin, and project the leader at game end, not now. Yellow paid for 3 awards that Eric won (fixed at 18:09).
8. **Endgame.** In the last 2 gens, convert plants and heat, do greenery/city SPs, place tiles for adjacency, and stall or rush based on score.
9. **Turmoil.** Value delegates by party control and ruling policy, not flat. Avoid letting an opponent hold chairman for free. Use lobby delegates.
10. **Search.** Look ahead one or two actions within a gen (bundle plays), under the 4 s cap.

## Known bot bugs or ops issues found this game
- `/api/waitingfor` doesn't signal some prompts (WGT/solar after pass, the next draft pick). Fixed: full `/api/player` read every ≤5 s while idle, every 2 s during the draft.
- Draft "change your selection" re-submits. Fixed.
- Seat thread died on RemoteDisconnected. Fixed: retries with backoff plus self-restart.
- A pass penalty drove selling patents in a loop. Fixed: mild nudge, sell only when <20 M€.
- Idle backoff up to 10 s felt like stalls. Now 2.5 s.
- Second corporation in the twoCorpsVariant: only one corp showed in each seat's tableau. Verify the selection handling.
- Unknown "Pay 10 M€ …" option (index 0) is never evaluated. Identify it.
- The per-move "answered in" log measures from detection, not from prompt appearance. Add the server timestamp.
- Red sometimes passes as its first action with cash on hand. Investigate.
