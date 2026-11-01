# Game 2 lessons (s19c3fecc4d5a, 12 gens, 4p, level 6)
Final: Eric 131 | Katya 88 | botGrok 70 | Grokbot 65
Eric: TR39, awards 12, greenery 8, cities 16, cards 56 (83-card tableau, MC prod 81 by gen12, 7 cities)
Katya: TR36, awards 7, greenery 5, cities 4, cards 36 (Helion heat engine, heat prod 39)
botGrok: TR25, milestones 15 (all 3 it claimed), greenery 6, cities 8, cards 16; MC prod -5 most of game
Grokbot: TR20 (net -0 over game), awards 4, greenery 5, cities 8, cards 28

## Ranked fixes
1. Award funding still feeds the leader. Grokbot funded Constructor and botGrok funded Venuphile; Eric won BOTH (10 VP to Eric, 4 to bots). Fund only if seat's projected margin over every opponent >=2 tag/units at end, projected not current. Eric's tag counts grow fastest -> project at his rate.
2. Engine is too small. Eric's MC prod went -2 -> 4 (g5) -> 15 (g7) -> 32 (g9) -> 81 (g12); bots peaked 17. Copy Eric: buy many cards gens 1-6 (12-15 in hand), prioritise discount/MC-prod/card-draw (Space Lanes, Earth/Venus/Jovian discounts, Mars University), keep playing 6-10 cards/gen. Bots kept 5-8 cards and played ~2/gen.
3. botGrok ran negative MC production all game (Musk/Philares line) and never fixed it - 23-card tableau. Hard rule: if MC prod <0 after gen 3, top priority is income.
4. TR stagnation: Grokbot ended at TR20 (started 20). Must raise TR every gen (parameters, Venus, standard projects late).
5. Late-game pass bug (passing with 49 MC + 7 cards in gen 11) - PATCHED mid-game: late gens convert all MC to VP, last gen spends everything.
6. Cities late are big: Eric built 7 cities gens 10-12 for 16 city VP next to greeneries. Cash-out phase should value city+adjacent greenery.
7. Milestones worked (botGrok 15 VP) - keep the lane; Eric/Katya claimed none, so race them early.
8. Box pauses cause stalls; host seats on an always-on machine.
