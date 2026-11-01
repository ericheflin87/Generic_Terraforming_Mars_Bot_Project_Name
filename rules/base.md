# Base game (always applies)
**Applies when:** always. Corporate Era (`corpera`) only adds cards/corps (see corpera.md).
**Source:** fryxgames rulebook; server constants (src/common/constants.ts).

## Setup
- Deal 2 corps (option `startingCorporations` can change it) + 10 project cards. Buy cards at 3 MC each. Beginner Corp = 42 MC and 10 free cards.
- TR starts at 20 (14 in solo). `handicap`/TR Boost adds up to +10 TR per player.

## Generation
1. Player order: the first player passes left (skipped in gen 1).
2. Research: draw 4, buy any for 3 MC each (draft if `draftVariant`). No research in gen 1.
3. Actions: on your turn take 1 or 2 actions (in Fast Mode you must take 2 or pass). Once you pass, you are out until next gen.
4. Production: energy→heat, then MC = TR + MC-prod (which can be as low as -5), then the other production.
5. With WGT (`solarPhaseOption`), the Solar phase runs before production. See solarPhaseOption.md.

## Actions
- Play a card: pay its cost; requirements are checked only at play time. Steel=2 MC on building tags, Ti=3 MC on space tags (some effects change these). Heat can pay only with Helion.
- Blue card action: once per gen each.
- Standard projects: Sell patents (1 MC/card), Power Plant 11, Asteroid 14 (+1 temp), Aquifer 18 (ocean), Greenery 23, City 25 (+1 MC prod). Venus: Air Scrapping 15 (Venus+1). Colonies: Build Colony 17. Turmoil: Lobby 5 MC (delegate from reserve). Moon: see moon.md. Pathfinders/Underworld add more.
- 8 plants → greenery (+O2). 8 heat → +1 temp.
- Milestone: 8 MC, 5 VP; at most 3 claimed per game, and you must meet the requirement now.
- Award: 8/14/20 MC; at most 3 funded. 1st = 5 VP, 2nd = 2 VP, scored at game end. Ties: all tied players get 1st; 2nd is not given if 1st is tied (in 2p games, 2nd is not awarded).
- Trade/colony actions: see colonies.md.

## Global parameters (Tharsis/Hellas/Elysium)
- Temp: -30→+8 in 2° steps (19 steps). Bonuses: -24 and -20 give +1 heat prod; 0 places an ocean.
- O2: 0→14% (14 steps). At 8% temp +1 step (TR too).
- Oceans: 9. Each step = +1 TR. Maxed parameters can still be "raised" as stall actions, with no TR.
- Amazonis Planitia board: temp max 14, O2 18, oceans 11, Venus 33; its bonuses differ (O2 11→temp, O2 7→card).

## Tiles
- Placement bonuses go to the placer. Each adjacent ocean gives +2 MC (works for any tile, oceans included).
- Ocean: only on reserved spaces, no owner. Greenery: must be next to your own tile if possible; +1 O2. City: not next to another city; not on ocean spaces. Special tiles follow the card text.
- Noctis City and the volcanic spaces (Tharsis) are reserved for specific cards.
- Removing plants and production: "any player" may target yourself; you can't target a player who has none (except where the card says "up to"). Protected Habitats, Asteroid Deflection System etc. protect.

## End
- Trigger: after the gen in which temp, O2 and oceans are all maxed (plus Venus/Moon if `requiresVenus/MoonTrackCompletion`). The rest of the gen finishes. Then production, then a final greenery conversion round (in turn order), then scoring.
- Scoring: TR + milestones + awards + 1 per greenery + 1 per greenery adjacent to each of your cities + card VP (and also Moon tiles, Pathfinders tracks, Underworld corruption, Escape Velocity penalty, Delta Project). Tiebreak is most MC.

## Event cards
- Their tags count only at play time (discounts and triggers). After that they count for nothing: no milestones, awards, or VP-per-tag; only their printed VP. Wild tags don't count for "per tag" VP.
