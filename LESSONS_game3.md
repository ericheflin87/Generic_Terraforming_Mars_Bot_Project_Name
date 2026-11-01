# Lessons from game 3 (sf06ce2e3ba93, 2p, botGrok lvl6 vs Eric), ended gen 14

Final: Eric 154, botGrok 80.
- Eric: TR 37, milestones 5 (Hoverlord), awards 10 (1st Venuphile, 1st Miner, both FUNDED BY THE BOT), greenery 6, cities 29, cards 67, neg -3. Aridor + Cheung Shing MARS + Faraday CEO. 86 cards in tableau. ~10 cities (incl. Noctis, Phobos, special tiles).
- botGrok: TR 35, milestones 10 (Terraformer, Planner), awards 5 (Thermalist 23 vs 21), greenery 12, cities 0, cards 18, neg -3. Aphrodite + Jansson. 30 cards.

## What went wrong for the bot
1. Award funding gave Eric 10 VP. Bot funded Miner (bot 2 vs Eric 11) and Venuphile (3 vs 5). Never fund an award unless projected lead at game end is safe; simulate opponent trajectory, not current snapshot, and never fund when trailing.
2. Zero cities. In 2p, city VP from adjacent greeneries is the biggest swing; bot placed 12 greeneries and let Eric surround them with cities (29 city VP). Bot must place at least 2-3 cities early and place greeneries away from opponent cities (or next to own).
3. Engine far too small: 30 cards vs 86. Bot under-bought cards / under-drew. Card VP 18 vs 67. Need card-draw and VP-card valuation that scales with expected long game (this one went 14 gens).
4. Eric's VP-per-resource cards (Pets, Ecological Zone, Tardigrades, Ants) and Refugee Camps were left uncontested. Value hate-drafting these in 2p and use attacks (predators/plant removal) when available.
5. Game length: 14 generations. Bot should re-estimate from real terraform pace; a long game rewards engine over early TR rush.

## What Eric did well
- Aridor colony/tag-diversity engine with heavy card volume; consistent city spam with greenery adjacency.
- Took Hoverlord; won both awards the bot funded.
