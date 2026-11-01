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
