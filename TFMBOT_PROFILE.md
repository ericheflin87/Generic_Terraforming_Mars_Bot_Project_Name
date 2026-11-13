# tfmbot profile: 12 games, 1v1, Corporate Era + Prelude, draft

Source: 12 games our level-6 bot played against tfmbot on classic.tfmbot.com, Nov 13 2026
(Tharsis x3, Elysium x3, Hellas x3, Vastitas x3). We lost all 12, by 24 to 92 VP.
Data: `archives/tfmbot/` and the four `archives/s*` games; scripts in `tools/tfm_*.py`.
Its cards are traced through the draft: 202 of its 583 played project cards were ones we passed it.

## Final score, average per game

| | tfmbot | ours |
|---|---|---|
| Total | 135 | 73 |
| TR | 51 | 40 |
| Greenery | 14.8 | 2.5 |
| City | 13.4 | 3.8 |
| Card VP | 34.8 | 19.2 |
| Awards | 11.7 | 2.5 |
| Milestones | 9.6 | 5.4 |
| Project cards played | 49 | 32 |

Games lasted 10 to 14 generations (average 11.7).

## Its game in three phases

| Start of gen | TR t/us | M€ prod t/us | Plant prod t/us | Hand t/us | Cards played that gen t/us |
|---|---|---|---|---|---|
| 3 | 22.6 / 22.8 | 4.2 / 5.4 | 0.7 / 0.3 | 7.5 / 2.1 | 2.2 / 2.4 |
| 5 | 24.2 / 23.8 | 5.3 / 5.7 | 1.8 / 0.5 | 10.0 / 3.3 | 3.0 / 2.8 |
| 7 | 28.8 / 26.3 | 8.1 / 6.4 | 3.0 / 1.0 | 12.0 / 3.1 | 4.4 / 2.5 |
| 9 | 35.8 / 31.0 | 10.8 / 9.1 | 6.1 / 1.2 | 12.2 / 3.6 | 6.8 / 3.2 |
| 11 | 43.8 / 35.3 | 18.1 / 14.9 | 9.0 / 1.4 | 9.6 / 3.4 | 7.9 / 3.3 |

1. **Gens 1-5, stock up.** It is not ahead on the board: same TR as us, slightly less M€ production.
   What it builds is a hand. It keeps 6 of its 10 starting cards (we keep 3) and buys 3 of the 4
   drafted cards every generation (we buy 2.2). It plays only 2-3 a generation, so the hand grows to
   10-12 cards. Cheap early plays: Sponsors, Building Industries, Robotic Workforce, Arctic Algae,
   Viral Enhancers, and Sabotage (5 of its 8 Sabotages landed in gens 1-4).
2. **Gens 5-8, milestones and first terraforming.** 21 of its 23 milestones were claimed in gens 4-8,
   about 2 a game. TR starts to move at gen 6 (+2 to +2.6 a generation). Draw engines go down here
   (AI Central in 7 of 12 games, Research Outpost, Lagrange Observatory, Mass Converter).
3. **Gen 9 to the end, dump the hand.** It plays 7-8 cards a generation, half of all its cards
   (24.5 of 49). TR climbs 4-5 a generation. Plant production cards go down now, not early: Kelp
   Farming 8 of 9 plays, Algae 6 of 8, Plantation 6 of 9, Heather 5 of 5. 21 of its 23 awards were
   funded from gen 8 on, when the winner is already known. In the last generation it sells every
   dead card, one at a time.

## Where the points come from

- **Greeneries late and together.** 14.8 a game; 67% of them land in the last three generations
  (4.7 in the last one). 10.3 plant conversions a game against our 1.4.
- **Cities are built for the greeneries.** It places 3.6 cities a game for 13.4 VP (3.7 VP a city).
  We place 4.3 cities for 3.8 VP (0.9 a city). Our bot bought the City standard project 32 times in
  12 games, 67 M€ a game for about 2.5 VP. tfmbot bought it 7 times.
- **Standard projects only at the end.** Almost none before the last 2 generations, then Greenery
  (16), Asteroid (9), City (7), Aquifer (5). Power Plant twice; we bought it 12 times.
- **Cards held until they pay.** Of the cards we passed it, 46% were played the same generation and
  the rest were held 1 to 9 generations (2.3 on average for cards with a requirement).
- **Attack in every phase.** About 12% of its plays remove or steal something: Sabotage 8, Hired
  Raiders 6, Virus 5, plus Predators, Birds, Fish and Herbivores for animal VP.
- **It takes what we pass.** It played 31% of every card we passed (202 of 648).

## What it does not do

- It does not out-produce us early. M€ production is level until gen 6.
- It does not fund awards early or claim milestones before gen 4.
- It does not sell cards before the last generations.
