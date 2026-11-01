# Rules index: game option → file
Start with CHEATSHEET.md (edge cases). Then open only the files whose option is ON in `gameOptions`. Card stats: CARDS_LOOKUP.tsv (grep the name; columns name/module/type/cost/tags/reqs/vp/compat/action); full effects: ../data/behavior.json, cards.json.
| Option / expansion (gameOptions key) | File |
|---|---|
| always | base.md, milestones_awards.md, boards.md |
| corpera | corpera.md |
| promo | promo.md |
| venus | venus.md (+ solarPhaseOption.md, on by default) |
| altVenusBoard | altVenusBoard.md |
| prelude / prelude2 | prelude.md / prelude2.md |
| colonies | colonies.md (community colonies in community.md) |
| turmoil | turmoil.md |
| politicalAgendasExtension ≠ standard | politicalAgendas.md |
| ares / aresExtremeVariant | ares.md |
| moon (+requiresMoonTrackCompletion, moonStandardProjectVariant[1]) | moon.md |
| pathfinders | pathfinders.md |
| ceo (+ceosDraftVariant) | ceo.md |
| starwars | starwars.md |
| underworld | underworld.md |
| community | community.md |
| deltaProject | deltaProject.md |
| solarPhaseOption (WGT) | solarPhaseOption.md |
| draftVariant / initialDraftVariant / preludeDraftVariant | draftVariant.md / initialDraftVariant.md |
| fastModeOption | fastModeOption.md |
| escapeVelocity | escapeVelocity.md |
| twoCorpsVariant (Merger) | twoCorpsVariant.md |
| 1 player / soloTR | soloTR.md |
| randomMA / modularMA / includeFanMA | milestones_awards.md |
| boardName / shuffleMapOption | boards.md |
| everything else (undo, timers, handicap, custom lists, requiresVenusTrackCompletion, removeNegativeGlobalEvents) | misc_options.md |
RULES_REFERENCE.md = this index + the cheat sheet concatenated (for a single read).

# Quick-check edge cases (read before every game)
1. **Event tags** count only when played (discounts and triggers). Afterwards they count for no milestone, award, or VP-per-tag. Wild tags don't count for VP-per-tag.
2. **Requirements** are checked only at play time. Adaptation Technology / Scientists agenda give ±2 on global requirements. Moon alloy costs are requirements.
3. **Reds ruling**: 3 MC per TR step, and the app needs that MC BEFORE the action (later income doesn't count). A card raising TR is unplayable if you can't pay.
4. **Turmoil**: everyone -1 TR every generation. Terraformer = 26 TR. Placing N delegates needs N available.
5. **Maxed parameters** can still be "raised" as a stall action (no TR or bonus).
6. **Stall/pass**: the game end triggers after the gen when temp, O2, and oceans are maxed (plus Venus/Moon if mandatory). Then the final greenery round in turn order.
7. **Solo**: 14 gens (12 with Prelude, +2 Moon-mandatory unless TR63, +1 Amazonis). Final greeneries only if you already won, and they don't raise O2. TR63 has Buffer Gas (16 MC → 1 TR).
8. **WGT**: after production, the first player raises a non-maxed parameter with no TR or bonuses. Skipped once Mars is terraformed. With Moon it can place Moon tiles.
9. **Awards**: 8/14/20. Ties share 1st and then there's no 2nd. In 2p, 2nd place gets nothing. **Milestones**: 8 MC, max 3.
10. **Ares**: your OWNED tile next to a hazard costs 1-2 production. Covering a hazard costs +8/+16 MC for +1/+2 TR and gives no space bonus. Ocean upgrades are tiles, not oceans. The owner of a tile with an adjacency bonus gets +1 MC whenever someone builds next to it.
11. **Colonies**: a trade gives income to the trader and colony bonuses to everyone with a colony there. 1 trade per tile per gen. Max 3 colonies per tile. Some tiles are inactive until a matching-resource card enters play.
12. **Prelude**: a prelude that can't be played → discard it for 15 MC. Preludes' tags count; they are not "project cards played".
13. **CEOs** enter play at the start of your first action turn.
14. **Pathfinders**: the planetary tag player raises the tracks. Clone tags pick a planet AFTER payment (no tag discount). Track VP are locked in when reached.
15. **Moon**: Philares and Mining Guild don't trigger. Rates count as global parameters (Reds tax and TR). Roads score 1 VP; mines and habitats score 1 VP per adjacent road.
16. **Underworld**: -1 VP per corruption at the end. Corruption can block attacks.
17. **Robotic Workforce**: copies one of your building cards' bottom production box only (preludes and corps OK).
18. **Air Raid** needs an opponent with ≥5 MC. Botanical Experience halves the damage. Price Wars can't be replayed by Odyssey/Playwrights. Established Methods: if you can't afford the 2nd SP, pay 10 MC (or all you have).
19. **Fast mode**: 2 actions or pass. **Escape Velocity**: slow play costs VP.
20. **Merger/Double Down**: multiple corps; both effects stack; 3-corp interactions are best-effort.
21. Ocean adjacency: +2 MC per adjacent ocean (special oceans included) for any tile you place.
22. Steel=2 and Ti=3 by default (Phobolog, Advanced Alloys, Unity/MF policies change this). Heat pays only with Helion. Floaters pay for Venus cards only with specific cards (e.g. Dirigibles).
