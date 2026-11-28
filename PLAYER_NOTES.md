# What Eric and Katya could have done better

Built from the game archives (logs, final boards, cards played by generation) and checked against the community tier list for this format (3p/WGT/all expansions, `STRATEGY_RESEARCH.md`). Tier scores are in brackets; under ~55 is a card experienced players usually avoid.

The archives show what was played and when, but not your hands, cash or the exact board each generation. So these are patterns, not a move-by-move review.

---

## Game geff82f618b4e (baiz.org rematch): 4 players, 11 gens. 2 [AI+] 84, 3 [AI+] 80, Girth 78, 1 [AI+] 71

The rematch, with actdn and colsp on. Girth (Philares, Dome Farming, Merger) came third, 6 VP behind the winner. The first game it lost by 50, in last place.

### M€ production and TR by generation

| Gen | Girth | 1 [AI+] | 2 [AI+] | 3 [AI+] |
|---|---|---|---|---|
| 2 | 2 / 21 | 5 / 19 | 8 / 19 | 2 / 23 |
| 4 | 7 / 21 | 5 / 17 | 10 / 17 | 9 / 23 |
| 6 | 10 / 20 | 7 / 16 | 10 / 16 | 10 / 22 |
| 8 | 11 / 26 | 10 / 23 | 15 / 29 | 15 / 23 |
| 9 | 13 / 28 | 13 / 22 | 29 / 28 | 23 / 23 |
| 11 | 13 / 31 | 19 / 28 | 46 / 34 | 36 / 22 |

Through gen 8 Girth matched their income: 10 M€ at gen 6, against 3 last game. No slow action engines this time; actdn worked.

### VP sources

| | TR | Milestones | Awards | Greenery | Cities | Cards | Total |
|---|---|---|---|---|---|---|---|
| Girth | 31 | 0 | 2 | 7 | 3 | 35 | 78 |
| 2 [AI+] | 34 | 5 | 5 | 6 | 10 | 24 | 84 |
| 3 [AI+] | 24 | 5 | 2 | 6 | 20 | 23 | 80 |
| 1 [AI+] | 28 | 5 | 5 | 8 | 10 | 15 | 71 |

### Where the last 6 VP went

- **Milestones: 0 to their 5 each.** Mayor, Builder and Terraformer were all claimed by the AIs. Girth had the most card VP, so a milestone alone would have tied the game.
- **Cities: 3 VP to their 10–20.** The AIs built cities early and surrounded them with greenery. Girth placed few cities.
- **Income stalled after gen 8.** Girth stayed at 13 M€ while two AIs went to 36 and 46. Its gen 8–11 cards were mostly VP and terraforming (Deimos Down, Towing A Comet, City Parks, SF Memorial, Outdoor Sports). Fine for points, but it had no late income.
- **Colonies were still slow.** Girth built 2 (Ganymede, Pluto) and 1 [AI+] built 5. In gen 1 Girth used the Power Plant standard project twice. It never used the Build Colony project, while the AIs used it five times.
  - Cause: colsp raised the standard-projects menu's value, but the step that picks which project inside that menu didn't get the same bonus, so it took Power Plant.
  - Fix: the shared helper `sp_early_adjust`, behind knob spick (off until benched).
- **Trades: 8, about even** with their 5–10.

### Lessons for the bot

1. Bench spick: the standard-project pick should agree with the menu that chose it.
2. Milestones are worth 5 VP each, and the AIs took every one. Check how the bot values racing for them in 4-player games.
3. Keep some income going after gen 8 in 11-generation games. The winner more than tripled its income from gen 8 (15 to 46 M€).

---

## Game gee17645ef792 (baiz.org): 4 players, 12 gens. 1 [AI+] 111, 3 [AI+] 108, 2 [AI+] 89, Girth 61

No humans. Our bot Girth (Point Luna, Double Down, UNMI Contractor) played three of baiz.org's self-play-trained Rust bots on Tharsis, with Corporate Era, Promo, Venus, Colonies, Prelude, Prelude 2, Turmoil and draft. It was our first loss to another engine, and it lost by 50.

### VP and M€ production by generation

| Gen | Girth VP / prod | 1 [AI+] | 2 [AI+] | 3 [AI+] |
|---|---|---|---|---|
| 1 | 30 / 0 | 19 / 0 | 19 / 0 | 22 / 0 |
| 4 | 28 / 1 | 17 / 6 | 19 / 7 | 26 / 5 |
| 6 | 32 / 3 | 34 / 13 | 19 / 12 | 29 / 7 |
| 7 | 40 / 3 | 40 / 19 | 28 / 15 | 39 / 7 |
| 9 | 43 / 16 | 66 / 29 | 41 / 25 | 58 / 13 |
| 11 | 56 / 22 | 95 / 40 | 63 / 35 | 79 / 14 |
| 12 | 61 / 23 | 111 / 46 | 89 / 43 | 108 / 29 |

Girth led for five generations: it took Terraformer in gen 1, which accounts for the early 30 VP. Its TR then fell from 25 to 19 by gen 7, and its income stayed at 1–3 M€ until gen 8.

### Where Girth lost it

- **Weak action cards instead of income, gens 1–5.** It played Cloud Tourism, Psychrophiles, Regolith Eaters, Physics Complex, Security Fleet, Space Station, Bio Printing Facility and Phobos Space Haven. Then it spent most of each generation adding one floater or microbe at a time. These are the actions the actdn knob reprices (they were valued at a flat 3 M€ a use). In the same gens the AIs played cards that pay back: Space Elevator, Development Center, Medical Lab, Meat Industry, Corporate Stronghold, Supermarkets, AI Central.
- **Colonies.**

  | | Girth | 1 [AI+] | 2 [AI+] | 3 [AI+] |
  |---|---|---|---|---|
  | Colonies built | 1 | 5 | 3 | 4 |
  | Trades | 4 | 9 | 9 | 13 |

  - The AIs' highest-valued move in gen 1 was often the Build Colony standard project (+6 to +13 in their rollouts), ahead of Power Plant and every card.
  - Our bot scored the standard-project menu between -5 and +3 in gens 1–2 and never built one.
  - Trades were offered from gen 3, but with no energy each would have cost 9 M€, so the bot priced them at about +1. The AIs had energy and titanium to trade with from gen 2.
- **Delegates were about even** (17 vs 16–22). Turmoil wasn't where the game was lost.
- **Card buying was even too** (20 vs 15–20). The difference was what got played, not how many were bought.

### What their AI showed (aiDecision values in the public log)

- 739 logged decisions: 493 actions, 99 drafts, 81 other, 33 research, 30 space, 3 opening.
  - Only actions, openings and colony choices carry values; drafts and research are logged with no values.
  - Each value comes from 40–64 rollouts for actions and about 3 for openings, so treat them as noisy.
- Openings: they weighed whole corp + prelude + card packages. Their picks were Septem Tribus + Dome Farming + Orbital Construction Yard, and Recyclon + Old Mining Colony + Experimental Forest: income plus a colony.
- Of 178 trade offers, they took 31. They traded in nearly every generation they had a fleet free and a cheap fee, and almost never paid 9 M€ to trade.
- Endgame: they sold 10–16 cards in the last generation and kept building income into gen 12.

### Lessons for the bot

1. Turn on actdn if the third bench holds. This game is its exact failure case.
2. Price the Build Colony standard project higher early in Colonies games. Their AI ranks it first in gen 1, and ours never builds one. This is a candidate knob for the next bench.
3. Value energy production early when trade fleets are free: it turns a 9 M€ trade into a 3-energy one.

---

## Game s8b15e9776bbb: 3 players, 16 gens. Eric 247, Gary 118, Schlit 82

### Eric
You won by 129, and it was the right game plan: Merger + Double Down for four corps (Valley Trust, Tharsis, Aridor, plus Huan), 169 M€ production, 121 cards played, all 3 awards won.

The few leaks:
1. **Weak cards in the generations where money matters most.** Space Mirrors [42] in gen 1, Power Grid [42] in gen 2 and Adaptation Technology [48] in gen 3: about 33 M€ when 1 M€ is worth ~5× what it's worth late. A production card or a colony there compounds for 13 more generations.
2. **The first milestone went to a bot.** Gary claimed Lobbyist in gen 5. You took Merchant (gen 6) and Sponsor (gen 9), but that third 5 VP was available earlier. Free lobby delegates every generation would likely have gotten you there first.
3. **Late-game trap cards**, mostly harmless with your economy: Titan Air-scrapping [42], Jet Stream Microscrappers [36], Security Fleet [42], Parliament Hall [42]. That cash had better uses (another city or greenery), but it's a few VP at most.

---

## Game ga53f06603645: 4 players, 13 gens. Eric 149, Katya 107, Dumas 80, Schlit 72

### Eric
1. **Slow middle game.** VP went 23 → 40 from gen 2 to 8, with 1–6 cards per generation, before the engine kicked in at gen 9 (8, 13, 11, 9, 8 cards). Mid-game plays included Asteroid Hollowing [30] (gen 7), Fusion Power [52] and Thermophiles [52] (gen 6), and Solar Power [52] (gen 3). In a 4-player game that ends around gen 13, a faster gens 3–7 is where the extra points come from.
2. **Milestones: the bots took 2 of the 3 slots.** Dumas got Sponsor in gen 6 and Schlit got Landshaper in gen 8, so you only got Merchant (gen 9). In 4p the tier-list guide says to target **two** milestones by about gen 3–4. You ended with 6 Earth tags, so **Terran** (5 Earth tags) was in reach. The 3rd slot was gone by gen 9.
3. **Few greeneries.** Greeneries gave you 3 VP against 14 from cities. Your 9 cities scored mostly off other players' greeneries. A few greeneries of your own next to your cities would add 2 VP each (1 for the tile, 1 for the city).

### Katya
Strong terraforming: you had the highest TR at the table (50), a good colony engine (Poseidon + Naomi, 5 colonies) and Venus/Moon TR. The gap to Eric is mostly economy and race points:

1. **Trap cards early.** Rotator Impacts [42] in gen 1 and Micro-Mills [30] in gen 3 are both named as classic traps in the community guide. Regolith Eaters [46] (gen 5) is the "weak combo" one. Floater cards finished nearly empty: Titan Floating Launch-pad (0 floaters) and Atmo Collectors (1). Those cards make you pay up front and pay back slowly.
2. **Engine stall in gens 2–6:** 1, 2, 0, 3, 2 cards per generation. You ended with 40 M€ production against Eric's 84. Colonies are great, but their trades need to turn into card plays.
3. **10 cards left in hand at the end:** 30 M€ of purchases that never scored. From about gen 9 on, only buy what you can play this generation or the next.
4. **No milestones.** All three slots were gone by gen 9. You'd sent 7 delegates by gen 4, and with Incite's cheaper lobbying, **Lobbyist** (all 7 delegates in parties) was likely in reach around gens 4–6. Nobody claimed it all game. (Delegates go back to the reserve when their party takes power, so check the board, but it was close.) That's 5 VP for 8 M€.
5. **Awards:** you never funded one. You tied for 1st on Space Baron only because Dumas funded it in gen 1. With 13 space tags you could have looked for an early, cheap award of your own.

---

## Game s7d3e348c5454: 4 players, 13 gens. Eric 154, Katya 111, Schlit 75, Fred 63

### Eric
Your best economy yet: Poseidon + Merger (Lakefront Resorts), 6 colonies, 14 cities (35 VP), 91 M€ production, 68 cards, and you funded and won all three awards (15 VP).

1. **No milestones again.** All three slots were gone by gen 7 (Fred Merchant3 in gen 6; Katya Landshaper and Schlit Lobbyist in gen 7). You reached **Terran** (5 Earth tags) in gen 8, one generation late, and had 2 of the 3 cards **Sponsor** needs (cost 20+) by gen 6. In 4p, plan one milestone by gen 5–6 and count which tags or cards get you there.
2. **Slow gens 2–4 again:** 1, 1, 2 cards. You spent 33 M€ on three Power Plant standard projects in gens 1–2. If they were for colony trades, fine, but each is 11 M€ for 1 energy production, in the generations where M€ matters most.
3. **A few weak cards:** Aquifer Pumping [35] (gen 7), Black Polar Dust [42] (gen 5), Insulation [40] (gen 10), Air Raid [38] (gen 11), Underground City [42] (gen 13). Minor next to the rest of the game.

### Katya
You claimed Landshaper (gen 7) and played 48 cards on a three-corp start (Philares + Robinson Industries + Manutech through Merger and Double Down). The gap to Eric is economy and awards:

1. **The Manufacturer award was yours and nobody funded it.** It goes to the highest steel + heat production: you had 13, Eric 6, the bots 3–5. Two of the three award slots were open until gen 10. That's 5 VP for 8 M€, and it also takes a slot Eric would otherwise use for his own award. Instead you got 4 VP as runner-up on the awards Eric funded.
2. **Slow middle game:** 1, 2, 3, 3, 2 cards in gens 2–6, and 27 M€ production at the end against Eric's 91. Your production went into steel, titanium and energy (7/7/8); more of it in M€ early would have funded more cards in gens 2–6.
3. **An expensive early card:** Venus Soils [44] cost you 20 M€ in gen 3. Immigration Shuttles [40] in gen 10 had little time to pay off.
4. **Sponsor came a generation too late:** your 3rd card costing 20+ landed in gen 8, after the slots closed.

### The bots this game
They started the game on the new engine. Both sold their hand at the end of gen 1 (fixed mid-game, no more early sells after the restart). They also believed about 20 generations were left at gens 6–7, so they built colonies and kept M€ production at 0 to −2 until gen 8. Both are fixed for next game.

---

## Game s8afb08a16ee3: 4 players, 12 gens. Eric 129, Katya 87, Fred 72, Schlit 64

Amazonis Planitia, draft, two corps, Moon + Venus required, Turmoil, Colonies, CEOs. The game ended in gen 12, so every "payback" number below counts the production phases at the end of gens 1–11 (the gen-12 production phase pays money nobody can spend).

How the score built up (VP at the end of each generation):

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Eric | 20 | 19 | 20 | 19 | 25 | 26 | 39 | 41 | 48 | 73 | 93 | 129 |
| Katya | 22 | 21 | 22 | 22 | 23 | 25 | 26 | 29 | 32 | 41 | 57 | 87 |
| M€ prod Eric | 0 | 5 | 10 | 10 | 11 | 11 | 14 | 14 | 22 | 27 | 52 | 58 |
| M€ prod Katya | 7 | 5 | 7 | 7 | 9 | 10 | 13 | 14 | 15 | 19 | 22 | 26 |

(M€ production is rebuilt from the game log, so treat it as ±1.) Both of you scored 70–80% of your points in gens 9–12. The whole game was decided by how early each engine started.

### Eric

You won by 42 and did several things exactly right:
- **Terran milestone in gen 7.** Last game you were one generation late; this time you got it.
- **Funded 3 awards and won all 3** (Innovator 60 vs 36, Physicist 24 vs 14, Full Moon tied). That's 15 VP.
- **Bjorn in gen 11** stole 13 M€ (X+2 grows every generation, so late is right).
- **50 cards bought at 1 M€ (TerraLabs)**, saving ~100 M€ over the game, and 64 cards played.

Where the remaining points were:

1. **M€ production flat at 10–14 from gen 3 to gen 8 (six generations).**
   - Your VP sat at 19–26 through gen 6, and in gen 4 you played one card (Neptunian Power Consultants).
   - TerraLabs + Merger → Factorum leaves about 9 M€ after the 42 M€ Merger payment, so gen 1 had no plays. That's the price of the cheap-cards engine.
   - Then Corrosive Rain took 10 M€ at the end of gen 3. It was announced as the "coming" event two generations earlier.
   - The engine only started with Quantum Communications (+5, gen 7) and Cartel (+9, gen 9).
   - **What to do:** in gens 2–6, when you choose between a TR/VP card and a production card at similar cost, take the production card. Each step of M€ production bought in gen 4 pays 8 times in a 12-gen game. The same step bought in gen 9 pays 3 times.
2. **+25 M€ production in gen 11, which paid out once.**
   - Gen 11 plays: Toll Station (+9 for 12 M€), HE3 Lobbyists (+4 for 7), Casinos (+4 for 5), Callisto Penal Mines (+3), Protected Valley (+2). Your production went 27 → 52.
   - Each of those paid out exactly once: the gen-11 production phase. Toll Station + HE3 Lobbyists + Casinos cost 22 M€ and three actions and returned 17 M€.
   - Callisto (2 VP) and Protected Valley (a greenery on an ocean space) were fine because they also score.
   - **Rule:** with N production phases left, a pure production card is worth buying only if production × N > cost. In a 4-player Amazonis game that ends around gen 12–13, from gen 10 on, pick VP and TR cards over production.
   - If Toll Station was already in your hand earlier, it belonged in gen 6–8. +9 for 12 M€ is one of the best production cards in a 4-player game.
3. **Sponsor was one card away when the last milestone slot closed.**
   - By gen 7 you had 2 of the 3 cards costing 20+ M€: Asteroid Mining (gen 6) and Ice Moon Colony (gen 7).
   - Your third, Strip Mine (25), came in gen 9. Schlit took the last slot (Landshaper) in gen 8.
   - In gen 8 you spent about 50 M€ on eight small cards: Inventors' Guild, Diversity Support, Micro-Mills, New Colony Planning Initiatives, Mare Nubium Mine, Luna Political Institute, Technology Demonstration, Nuclear Zone.
   - **What to do:** when a milestone is one card short and slots are running out, play the card that completes it first, then the small ones. Here that was 5 VP, plus 8 M€ to claim.
4. **No city or greenery until gen 10.**
   - Your first city was Immigrant City and your first greenery came from converting plants, both in gen 10. That ruled you out of Landshaper (1 city + 1 greenery + 1 special tile, which Schlit claimed in gen 8).
   - You did get Nuclear Zone (gen 8) as a special tile. A city standard project and one greenery around gen 6–7 would have qualified you before Schlit.
   - Your 4 late cities still scored 10 VP, so the tiles were worth having anyway. Building them earlier would have added the milestone.
5. **Full Moon in gen 12 cost 20 M€ and gave Katya the same 5 VP.**
   - You and Katya tied on Moon tags (4 each), and a tie for 1st pays both players 5 VP.
   - Against the bots it was +5 for you. Against Katya, your real rival for the win, it was +0.
   - **Rule:** before funding, count the leader's lead. If you only tie the player you're racing, the money is often better spent elsewhere. In the last generation 20 M€ is close to a greenery (23 M€ = 1 TR + 1 VP + adjacency). Or play one more Moon-tag card first, then fund.
6. **Weak cards, smaller cost:**
   - Micro-Mills [30], gen 8: 3 M€ for 1 heat production.
   - Hackers [42], gen 2: −1 VP, but it took 2 M€ production from Katya, so it's fine if she's the one to beat.
   - Venus Magnetizer [35] and Equatorial Magnetizer [45] turned energy production into 6 TR over gens 9–12. Given Neptunian Power Consultants' energy, that was a decent late conversion. The tier score undersells it here.
7. **Delegates in gen 12.** You sent 2. By your own rule nothing comes after the last generation, so they score nothing unless one completes Lobbyist. That action is better spent on a final greenery or simply passing.

### Katya

You beat both bots this time (87 vs 72 and 64).
- **Good combos:** Rust Eating Bacteria + Extreme-Cold Fungus (7 VP), Predators (7 VP, partly from Eric's Venusian Animals) and Pets (5 VP).
- **Chairman twice** through Mars First, for +2 TR.
- **Large Convoy as a finisher** (ocean, 2 cards, 4 animals onto Predators).

The gap to Eric is almost all in gens 2–8, when your VP went 21 → 29 in seven generations.

1. **Landshaper was one greenery away for five generations.**
   - You had a city from gen 1 (two cities: Strategic Base Planning and the Tharsis first action). You had a special tile from gen 3 (Natural Preserve), and another in gen 5 (Industrial Center).
   - Your first greenery came in gen 11, and Schlit claimed Landshaper in gen 8.
   - A greenery standard project (23 M€) in any of gens 3–7, plus 8 M€ to claim, adds up to 31 M€ for: 5 VP milestone + 1 TR + 1 VP greenery + 1 VP per adjacent city of yours (Tharsis cities at 39 and 44). That's 7–9 VP.
   - Greens ruled in gens 1 and 4, paying 4 M€ per greenery placed, so it was even cheaper then.
   - **This was the single biggest swing available to you.**
2. **Constructor: you led it for nine generations and nobody funded it.**
   - Constructor counts cities + colonies. You had 4 (2 cities, 2 colonies) from gen 1. Eric had 1 colony at gen 3, 2 at gen 7, and no city until gen 10.
   - No award was funded until gen 10, so the first one cost only 8 M€.
   - Even after Eric's late cities you still won it at the end, 7 vs 6. That's 5 VP for 8 M€, and Eric would have taken 2 for 2nd instead of 5 VP from his own third award.
   - **Manufacturer** (steel + heat production) was a second option: you had about 9 vs Eric's 5 around gen 9. Sterling Vents (gen 10) then cut your heat production by 2.
   - Two games in a row you've led an unfunded award most of the game (Manufacturer last game, Constructor this game). **Make "can I fund an award I'm winning?" a gen-3+ habit.**
3. **Tharsis + Poseidon wants cities and colonies early, and you stopped after gen 1.**
   - Tharsis gives +1 M€ production for every city on Mars and 3 M€ back when you place one.
   - A city standard project in gens 2–5 costs 25 − 3 = 22 M€ for +2 M€ production (1 from the city, 1 from Tharsis). It also adds a tile for greenery VP, a Constructor point and Landshaper progress.
   - Your third city came in gen 10.
   - Poseidon gives +1 M€ production for every colony anyone builds. A Build Colony standard project (17 M€) gets you that +1, the colony bonus and better trades. You built 2 colonies, both in gen 1.
   - You played 1, 2, 2, 3 and 1 cards in gens 2–6, so cash was tight. A city or colony standard project is a production play when your corporations pay you for it.
4. **Cards bought and never played: 7 sold in gen 12.**
   - You bought 2–3 cards every generation, including 3 in the final one (9 M€), then sold 7 for 7 M€. At 3 M€ to buy and 1 back, that's about 14 M€ lost, roughly half a greenery.
   - **Rule:** from about gen 9, buy only what you'll play this generation or next. In the final generation, buy only cards you'll play that turn.
5. **The lowest TR at the table (29 vs Eric's 46).**
   - Most of your raises came late: oceans in gens 11–12, greeneries in gens 11–12, Venus through Extractor Balloons from gen 6.
   - Extractor Balloons (21 M€ in gen 6) gives about 1 Venus step per 2 actions. It's a slow way to buy TR mid-game.
   - In a 4-player game where the tracks finish around gen 12, TR you gain early also counts as income: each TR step is +1 M€ every generation.
6. **Two delegates in gen 12.** They score nothing after the last generation (Eric's own rule this time).

### The bots this game

They lost to both of you (72 and 64), and the logs show why. Fixed after this game:
- **The game-length estimate.**
  - At gens 4–5 the bots believed 18–19 generations were left in a game that ended at gen 12, so they kept building for a long game.
  - Two causes:
    - They used the standard track limits. Amazonis Planitia runs to +14 °C, 18% oxygen, 11 oceans and Venus 33%.
    - They read the slow opening as the pace for the whole game.
  - Replaying your last four games, the estimate's average error dropped from 3.5 generations to 1.4.
- **Heat and plants counted as worthless from gen 9.** Because of the wrong limits, the bots thought temperature and oxygen were maxed at +8 °C and 14% while 7 more steps remained. Fixed.
- **Cards sold to pay for cards they couldn't play.**
  - Schlit sold 11 cards in gens 4, 5 and 10, including two it had bought that same generation, to "afford" Ancient Shipyards.
  - That card also needs 3 titanium on top of its price, which Schlit didn't have. 44 cards (mostly Moon) have extra costs like that. The bot now knows about them.
- **Gen-12 leftovers:** free delegates and a Space Mirrors action that only added production. Passing now outranks both in the final round.

Not fixed yet:
- **Fred spent 55 M€ on five Power Plant standard projects in gen 1.**
  - Established Methods (twice, via Double Down) forced four standard projects. Fred picked Power Plant three times, then bought two more by choice.
  - The energy did feed Physics Complex (12 VP), but Fred's M€ production stayed at 0 until gen 5.
  - Schlit added three more Power Plants in gens 2–4.
- **M€ production.** Both bots ended with 7–8 M€ production against your 56 and 26.

---

## Game sf9935008c881: 3 players, 14 gens. Eric 218, Katya (bot, red) 114, Schlit (bot, yellow) 67

Amazonis Planitia, draft, two corps, Moon + Venus required, Turmoil, Colonies, CEOs, solar phase. Both other seats were bots this time (the red seat was named Katya). The Moon was the last track to finish: 5 Moon steps went in gen 14.

VP at the end of each generation (bot M€ production is at the start of the generation, from their journals):

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Eric | 21 | 22 | 22 | 29 | 29 | 34 | 38 | 52 | 71 | 86 | 122 | 143 | 160 | 218 |
| Katya (red) | 22 | 23 | 24 | 26 | 26 | 27 | 33 | 41 | 50 | 65 | 76 | 91 | 98 | 114 |
| Schlit (yellow) | 24 | 24 | 23 | 23 | 24 | 27 | 29 | 30 | 34 | 41 | 45 | 56 | 61 | 67 |
| M€ prod red | 0 | 4 | 4 | 5 | 8 | 13 | 13 | 13 | 14 | 13 | 17 | 22 | 21 | 22 |
| M€ prod yellow | 0 | 9 | 9 | 9 | 9 | 9 | 9 | 9 | 9 | 7 | 9 | 12 | 17 | 19 |

### Eric

Your best game against the bots so far: 104 ahead of second, with 104 cards played (red played 57, yellow 41) and 58 VP in the final generation alone.
- **Colonies done right:** 4 colonies (Pluto twice, Ceres, Io). Every bot trade on those tiles paid you a bonus, and yellow traded there 10 times.
- **Three awards funded and won by wide margins:** Innovator 93 vs 45, Physicist 26 vs 19, Constructor 16 vs 6. That's 15 VP.
- **Cities:** 37 VP from cities, plus 20 from greeneries.
- **Sponsor in gen 4**, before either bot was close.

Where the remaining points were:

1. **Idle trade fleets at the end.**
   - You had 2 fleets from gen 11 (Space Port Colony) and 3 in gen 14 (Space Port), but traded once in each of gens 12, 13 and 14. That's 3–4 unused trades.
   - With M€ production in the 60s–90s, the 9 M€ fee was nothing. Each trade on one of your own tiles also paid your own colony bonus on top. Pluto at track 2+ draws 2+ cards.
   - **What to do:** from the gen you get a second fleet, "trade with every fleet" belongs on the start-of-generation checklist, the same as blue-card actions.
2. **Milestones: you got 1 of 3.**
   - Red claimed Terran in gen 7 and Hoverlord in gen 8. By my count of the cards you played, you reached 6 Earth tags around gen 9, and your floater cards (Dirigibles, Venusian Animals) came in gens 9–11.
   - Neither was easy to reach in time. It's the same pattern as the last four games, though: all slots were gone by gen 8, and the bots claim the moment they qualify.
3. **Production bought after it could pay back.**
   - Aerobraked Ammonia Asteroid in gen 14 (6 titanium): +3 heat and +1 plant production that never paid out. Only the 2 microbes could score.
   - Snow Algae (12 M€, gen 12) and Steel Market Monopolists (11 M€, gen 13) each paid out once or twice.
   - Small leaks next to a 218-point game, but it's the same "count the production phases left" rule as last game.

### The bots this game

**Red (Katya, 114) improved a lot.**
- It claimed 2 milestones, finished second on all 3 of your awards, and reached 45 card VP.
- It sold cards three times mid-game (gens 6, 8 and 9). Each time the money paid for a card it played straight away (Symbiotic Fungus, Rust Eating Bacteria, Fish), which follows your "sell only to achieve something" rule.
- It ended with an empty hand.

**Yellow (Schlit, Helion, 67) barely improved, and the logs show why:**
- **25 colony trades and no colonies of its own.**
  - It paid 108 M€, 10 energy, 4 titanium and 5 floaters.
  - 5 trades were with Iapetus at a track position that pays nothing.
  - Every trade paid colony bonuses to you or red.
  - Cause: the bot scored *any* trade as a flat ~14 M€ and picked the colony **at random**.
- **M€ production stuck at 9 from gen 2 to gen 11.** Roughly 150 M€ went into trades and paid delegates (18 delegates, 4 chairmanships) instead of production cards.
- **The game-length estimate jumped from 8 to 16 generations left at gen 8,** after a 1-step generation 7. Late in the game it ran about 2 generations long, because it assumed the Moon would stay slow. You all rushed it in gen 14.

Fixed after this game:
- **Colonies are priced properly.** All 23 colonies the server can deal are covered, not just the five in this game, and a test fails if one is missing.
  - A trade is now valued at what the tile pays at its current track position, including Trade Envoys / L1 Trade Terminal offsets and the bot's own colony bonuses, minus bonuses handed to opponents and the cheapest fee.
  - The bot picks the best tile and pays with spare energy or titanium before M€. Helion counts heat as money.
  - Build Colony is priced from the tile: build bonus, plus colony bonuses every time anyone trades there.
  - On this game's board in gen 3, yellow's best trade was worth about −3 M€ net, so it wouldn't trade. Iapetus came out at −9.5. A Build Colony on Ceres was worth about 36 M€ against its 17 M€ cost.
- **Game length:** a slow generation no longer resets the pace, and the Moon/Venus get the whole table's pace once Mars is done. Replaying five of your games, the average miss went from 1.04 to 0.89 generations. This game now reads 1.9 generations left at gen 13 and 1.5 at gen 14 (true: 2 and 1), where it used to read 3.4 and 2.6.

Learning from your play (new, `python -m tmbot.eric_replay`):
- **Your style model now covers 11 of your games.** It had been stuck at Grok's 6 since October 31.
- **Your shape vs the bots,** averaged per generation over the 5 archived games:

  | | Cards played (early / mid / late) | M€ production | Cards bought | Late greenery SPs |
  |---|---|---|---|---|
  | You | 2.2 / 5.5 / 9.7 | 7 / 20 / 66 | 2.2 / 3.6 / 4.2 | 18 |
  | Bots | 1.3 / 2.5 / 3.8 | 3 / 6 / 14 | 1.4 / 2.2 / 2.3 | 1 |

- **Greeneries are now valued the way you use them.** The bots priced every greenery at 1 VP plus an oxygen step, so they stopped buying them once oxygen was maxed. They now count the VP a greenery earns next to their own cities at its best open spot, minus VP it would gift to opponents' cities.
- **Card timing can't be learned from old games.** I tested whether the bot prefers the cards you played now over the ones you played a little later: it agrees 51.5% of the time. But so does every simple rule (cheapest first, production first, tier score). Without knowing when you drew a card, play order mostly reflects draw order.
- **Your draft picks will be learnable from the next game.** The bots now log every pack they're offered. With you seated between two bots, that shows exactly what you were handed and what you took, and the bot's card values can be tuned to agree with you.

Local bench, 8 games, new bot vs the old model (the engine that played this game) vs Grok's engine, seats rotated:

| | Avg VP | Games won | M€ production end |
|---|---|---|---|
| New | 178 | 4 | 55 |
| Old model | 160 | 4 | 49 |
| Grok | 131 | 0 | 43 |

Head-to-head, new vs old was 4–4. Bot-only games run 16–21 generations, longer than yours, and the colony fix matters most against a player who builds colonies, as you do. Your next game is the real test.

Still open: yellow's paid delegates (3 at 5 M€ in gen 11 alone).

## Game se176fbeb9241: 4 players, 11 gens. Eric 114, Blue 70, Schlit 70, Katya 56

Same settings as before, but 4 players: you against three bots (Blue, Schlit, Katya). With four players terraforming, the game ran only 11 generations. The bots' game-length estimate was within about 1 generation from gen 6 on (2.8 at gen 9, true 3; 2.1 at gen 10, true 2).

VP at the end of each generation, and M€ production rebuilt from the log:

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Eric | 20 | 20 | 21 | 24 | 27 | 34 | 42 | 53 | 70 | 86 | 114 |
| Blue | 21 | 20 | 22 | 25 | 26 | 33 | 38 | 43 | 51 | 60 | 70 |
| Schlit | 21 | 22 | 23 | 24 | 27 | 36 | 45 | 51 | 54 | 60 | 70 |
| Katya | 24 | 23 | 22 | 21 | 21 | 25 | 27 | 34 | 36 | 44 | 56 |
| M€ prod Eric | 8 | 10 | 13 | 19 | 21 | 23 | 34 | 46 | 47 | 62 | 69 |
| M€ prod Blue | 0 | 0 | 0 | 1 | 1 | 3 | 4 | 5 | 7 | 10 | 13 |
| M€ prod Schlit | 2 | 4 | 6 | 5 | 5 | 7 | 13 | 16 | 16 | 16 | 16 |
| M€ prod Katya | 4 | 5 | 7 | 8 | 8 | 10 | 13 | 16 | 18 | 22 | 22 |

### Eric

Lakefront Resorts + Tharsis Republic (Merger), Helion, Musk. 70 cards played; the three bots played 27, 35 and 28.
- **Awards: 3 funded, 3 won, 15 VP.** Innovator 63 vs 30, Manufacturer 19 vs 4, Physicist 24 vs 13. You funded them in gens 9–10, once nobody could catch you.
- **Cities: 25 VP,** from 11 cities, 6 of them in the last two generations, with Standard Technology refunding 3 M€ on each city SP.
- **Engine:** M€ production 19 by gen 4 and 46 by gen 8. Helion turned 15 heat production into spendable money.

Where the remaining points were:

1. **Landshaper was free for the taking, and nobody claimed it.**
   - Landshaper needs 1 city, 1 greenery and 1 special tile. You had the Tharsis city from gen 1 and Mining Area (a special tile) from gen 2.
   - Your first greenery came in gen 9. One Greenery SP (23 M€) any time in gens 3–6 would have made it claimable for 8 M€: 5 VP, plus the greenery's own VP and TR.
   - Instead, all three slots went in gen 7: your Terran, Schlit's Sponsor and Blue's Lobbyist. A Landshaper claim before gen 7 would have shut out one of the bots. That's 5 VP for you and 5 fewer for them.
   - Same lesson as the last four games: the bots claim the moment they qualify, so a milestone one cheap action away is worth taking early.
2. **Idle fleet in the last two generations.**
   - Sky Docks gave you a second fleet in gen 8. You traded twice in gens 8 and 9, then only once in gens 10 and 11.
   - You paid trades with 2 energy most of the time, so the fee was almost free. Luna and Io were on your own colonies, so each trade also paid your own bonus.
3. **About 11 dead cards.**
   - You sold 7 cards in gen 10 (mid-generation, right before Galilean Waystation) and 4 at the end, after buying 4 cards in gen 10 and 2 in gen 11.
   - That's roughly 33 M€ spent buying cards that came back as 11 M€. In the last 2–3 generations, buy only what you'll play before the game ends.

### The bots this game

**All three tied or nearly tied with each other, 44 points behind you.** Their M€ production ended at 13–22, against your 74.

- **Katya (Poseidon) never traded in 11 generations.** From gen 6 on its trades were worth +2 to +13 M€, but each turn a card play scored higher, and by the time trading was the best option the money was gone. Trading is use-it-or-lose-it once per generation, and the bot treated it like a card that could wait.
- **Blue had 0–1 M€ production for the first 5 generations** (Intragen Sanctuary HQ with Power Generation and Valuable Gases: 7 energy production, no money). By gen 5 it held 17 cards with 6 M€, then sold 8 cards to play 2.
- **Mid-game sells (Blue 8 in gen 5, Schlit 8 in gen 7, Katya 6 in gen 7) all paid for a card played straight after.** That fits your "sell only to achieve something" rule. The real cause is buying more cards than a thin economy can play.
- Katya's 3 early Power Plants were on purpose: Teslaract turns energy production into plant production (0 to 3 by gen 8).

Fixed after this game:
- **A good trade now goes before ordinary card plays.** If the best trade clears 2 M€ net, it ranks just below a milestone claim. A test covers it.
- **Your draft picks are now recovered from the opening draft too.**

Local bench after the trade fix: 3 games, current bot vs the Nov 1 model vs Grok's engine, seats rotated (small sample):

| | Avg VP | Games won | M€ prod gen 10 | M€ prod end | Cards played |
|---|---|---|---|---|---|
| Current | 239 | 2 | 16 | 63 | 74 |
| Nov 1 model | 158 | 1 | 4 | 30 | 65 |
| Grok | 153 | 0 | 9 | 35 | 60 |

### Your drafting vs the bot's

The bots logged every pack. With you seated between two bots, 14 of your project-card picks are recoverable. In a 4-player game only your picks from 3-card packs show, not your first pick from each fresh pack.
- **The bot agreed with you on 2 of 14**, worse than picking at random (about 1 in 3).
- **Your picks follow a plan.** Fueled Generators, Energy Saving, Geothermal Power, Lunar Beam and Electro Catapult all feed the energy you pay trades with. Hackers and Sabotage are take-that cards. Spin-off Department and Supermarkets fit cards you already held.
- **The bot picked the generically strongest card** (AI Central, Self-replicating Robots, Red Spot Observatory, Topsoil Contract). Its draft score is "value if played right now, minus 45% of the cost, plus a bonus for a fixed list of cards to deny." It never looks at its own hand, its corporation's plan, whether it can meet the requirement soon, or what it passes on.

**Rebuilt draft (after this game).** The bots now ask your questions about each card in a pack:
1. **Can I play it, and when?** A max requirement already passed means the card only counts for denial. Every generation of waiting for a requirement discounts it.
2. **Does it fit what I have?** Card trigger effects are now read from the card art (39 cards: Saturn Systems, Point Luna, Arklight, Media Group, Optimal Aerobraking...). A Jovian card is worth more next to Saturn Systems, an Earth card next to Point Luna. A tag that brings a held card closer to its requirement counts too. This also feeds buying and playing.
3. **Can I afford it this round?** A card only adds value if it would make the cut among the cards the bot can actually buy this round.
4. **What am I passing on?** The pack is valued from the next player's seat. Taking their favorite is worth the gap to their second choice.

Against your 14 recorded picks it now matches 3 instead of 2. The misses that remain are card values: Energy Saving and Hackers are custom server code the bot can't read, so they score near zero or negative.

Local bench, 6 games, seats rotated: same engine with the new draft vs the old draft vs the Nov 1 model:

| | Avg VP | Games won | M€ prod gen 10 | Cards played | Cards sold |
|---|---|---|---|---|---|
| New draft | 186 | 4 | 18 | 60 | 4 |
| Old draft | 169 | 2 | 13 | 51 | 12 |
| Nov 1 model | 154 | 0 | 6 | 71 | 10 |

The new draft sold a third as many cards: it drafts what it can play.

---

## Game s6e6f70dc063a: 3 players, 14 gens. Eric 296, Schlit 93, Guy 82

Same settings as before, 3 players: you against two bots (Guy and Schlit). Colonies Ceres, Enceladus, Ganymede, Leavitt, Titan; One Giant Step and Lunar Magnate in place of the moon milestone and award from last time. The bots' game-length estimate ran about 1 generation long early (15 at gen 1, true 14) and was exact from gen 9.

VP at the end of each generation, and M€ production:

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Eric | 20 | 19 | 19 | 20 | 21 | 24 | 36 | 40 | 55 | 79 | 103 | 136 | 199 | 296 |
| Schlit | 19 | 20 | 16 | 16 | 27 | 29 | 38 | 44 | 50 | 55 | 64 | 75 | 85 | 93 |
| Guy | 19 | 21 | 18 | 27 | 28 | 29 | 32 | 34 | 39 | 48 | 53 | 62 | 72 | 82 |
| M€ prod Eric | 2 | 2 | 11 | 20 | 33 | 36 | 38 | 39 | 41 | 43 | 50 | 78 | 112 | 146 |
| M€ prod Schlit | 0 | 0 | 4 | 4 | 4 | 4 | 7 | 7 | 10 | 9 | 13 | 15 | 15 | 16 |
| M€ prod Guy | 0 | 0 | 3 | 3 | 3 | 3 | 3 | 7 | 9 | 15 | 16 | 18 | 18 | 20 |

### Eric

Tharsis Republic + Mining Guild (Merger, Old Mining Colony), Faraday. You played 110 cards; the bots played 43 and 38. This is your best game in the archive. The review below covers every card you played, the cash you carried, your trades, your delegates and the end game.

**What went right**
- **Engine: 2 to 33 M€ production in four generations.** Tharsis cities with Immigrant City (each city you placed gave +2 M€ production and 3 M€), Toll Station, Interplanetary Trade, Sponsors, Immigration Shuttles. Then 50 to 146 in the last four generations (Gyropolis, Cyberia Systems, the city spree).
- **Hand discipline, a big step up from last game.** You bought about 55 cards, sold 1 (gen 3) and finished with 1 in hand. Last game it was about 11 dead cards.
- **Awards: funded earlier this time** (gens 7, 9 and 10; last game 9–10), 42 M€ for 15 VP. You won them 105–39 (Innovator), 26–7 (Manufacturer) and 49–13 (Physicist).
- **Turmoil: chairman 6 times** (gens 1, 3, 7, 10, 11, 13), +6 TR.
- **Steel and titanium went into cards.** Most of your gen 12–14 building cards were paid in steel you had in surplus, so they cost almost nothing.

**Generation by generation** (start-of-generation cash and production; spent = M€ plus steel at 2 and titanium at 3)

| Gen | Start M€ | M€ prod | Bought | Played | Spent | What happened |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 7 | 6 | 9 | Merger into Mining Guild, Old Mining Colony, Faraday, Mining Rights. 2 delegates, chairman |
| 2 | 30 | 2 | 3 | 2 | 26 | Corroder Suits, Darkside Mining Syndicate |
| 3 | 29 | 4 | 3 | 3 | 35 | Immigrant City, Olympus Conference, Toll Station. 3 delegates (2 paid, 10 M€), chairman. Sold 1 |
| 4 | 36 | 11 | 2 | 2 | 38 | Darkside Incubation Plant, Interplanetary Trade. **Guy claims Landshaper** |
| 5 | 46 | 20 | 4 | 6 | 53 | Space Port, Sponsors, Conscription, Immigration Shuttles, GMO Contract, Rotator Impacts. **Schlit claims Sponsor** |
| 6 | 50 | 33 | 3 | 2 | 48 | Strip Mine, Momentum Virium Habitat |
| 7 | 62 | 36 | 3 | 4 | 34 | Manufacturer funded, Enceladus colony, Herbivores, Orbital Cleanup, first trade. **Schlit claims Hoverlord (last slot)** |
| 8 | 69 | 36 | 4 | 10 | 102 | AI Central, Luna Archives, Lunar Beam, Medical Lab... |
| 9 | 75 | 39 | 4 | 8 | 101 | Innovator funded, Io Mining Industries, Physics Complex |
| 10 | 79 | 41 | 3 | 12 | 116 | Physicist funded, Beam From A Thorium Asteroid, Titan colony |
| 11 | 70 | 42 | 3 | 12 | 105 | 3 City SPs, Venus Allies, Inventors' Guild, Business Network |
| 12 | 101 | 57 | 5 | 15 | 191 | Gyropolis, Cyberia Systems, Terraforming Ganymede (+5 TR), Venusian Animals (18 VP) |
| 13 | 194 | 109 | 4 | 20 | 248 | 5 City SPs, Copernicus Tower, Off-World City Living, 6 oceans' worth of events |
| 14 | 231 | 133 | 5 | 8 | 75 + SPs | 15 Greenery SPs and 5 plant conversions, 1 City SP |

You never carried much cash: 0–13 M€ into each of gens 2–12. You spent your money every generation.

**Where the remaining points were, biggest first**

1. **Milestones: none for you. All three went to the bots by gen 7, and you were one step from two of them.** Swing: up to 20 VP.
   - *Sponsor, gen 5, lost on play order.* It needs 3 active or automated cards costing 20 or more. Interplanetary Trade (gen 4) and Space Port (your first gen-5 play) made two. On your next turn you played Sponsors and Conscription, and Schlit claimed Sponsor right after. Immigration Shuttles (cost 31) plus the claim that turn (3 Ti, 3 + 8 M€) would have won it.
   - *Landshaper, gen 4, lost by 1 M€.* You had the Tharsis city and the Mining Rights tile from gen 1. Your first turn in gen 4 came before Guy's claim. You started gen 4 with 36 M€; after buying 2 cards (6 M€) you needed 31 for a Greenery SP plus the claim, and had 30. The 10 M€ for two paid delegates in gen 3 would have covered it.
     - Those delegates did make you chairman (+1 TR), and probably cut your War on Earth loss (you lost 2 TR).
     - Landshaper was worth 5 VP to you plus the greenery's VP and TR, and took 5 from Guy.
   - Your first greenery came in gen 11. This is the fourth game in a row a bot has taken a milestone you were one cheap action from.
2. **11 paid delegates, 55 M€.** As chairman you turned that into +6 TR, which is fair value mid-game. Two cases weren't:
   - gen 3, covered above: those 10 M€ were the Landshaper money;
   - gen 14: one paid delegate (5 M€). Nothing in Turmoil scores after the last generation.
3. **Steel overflow.** You held 6–20 steel at the start of every generation and finished with 54 (about 38 before the last production phase). You kept adding steel production late, in House Printing (gen 10) and Industrial Microbes (gen 13). Steel can't pay for city or greenery SPs, so after about gen 11 extra steel production is only worth it with building cards still to play. M€ production is better.
4. **Late cards paid in M€ that returned little:**

   | Card | Gen | M€ | VP |
   |---|---|---|---|
   | Artificial Photosynthesis | 13 | 12 | 0 (two production phases left) |
   | Ecological Zone | 14 | 12 | 1 |
   | Refugee Camps | 14 | 8 | 1 |
   | Venus Magnetizer | 12 | 7 | 0 |
   | Sub-zero Salt Fish | 14 | 5 | 0 |
   | Extremophiles | 12 | 3 | 0 |
   | Floater Leasing | 13 | 3 | 0 |

   That's about 50 M€ for 2 VP. Your Greenery SPs in the same generations scored about 2–3 VP for 23 M€, so call it 3 VP. The rule: in the last generation a card has to beat a greenery next to your cities.
5. **Trading.**
   - No trades in gens 1–6. That was probably right: your only colony tile was Ceres (steel), and you were already steel-flooded.
   - The second fleet arrived for gen 6, but you traded once in gens 6–8 (1 of 6 possible), then twice every generation from gen 9.
   - With no energy production until gen 9, each trade cost 9 M€, so those idle slots cost little. I can't value them exactly from the logs.
6. **Game length (only if margin matters).** You closed the game: 6 of the last oceans in gens 12–13 (Ice Asteroid, Large Convoy, Imported Hydrogen, Convoy From Europa, Water Import From Europa). With 146 M€ production you scored 97 VP in the last generation and the bots about 10. Holding the oceans back one more generation would have added roughly another 100. For winning, ending it was correct.

### The bots this game

**Both bots sat at 3–4 M€ production from gen 3 to gen 7, while you were at 20–38.** Everything below follows from that.

- **Guy (Nirgal Enterprises, Power Generation, Space Lanes) kept 1 of his 10 opening cards: Earth Elevator (43 M€).** It scored highest on its own and used 46 of the 50 M€ budget, so nothing else fit. He played it in gen 13. With no cards to play, the gen-1 money went to a 17 M€ colony.
  - The opening hand was also scored on an empty board. Domed Crater and Noctis City (each −1 energy, +3 M€ production) looked like they cut energy Guy didn't have. Nirgal plus Power Generation was about to give him 4.
- **Paying for cards it couldn't play.** Guy used Restricted Area (2 M€ a card) 13 times with 8–15 cards in hand and 3 M€ production, then sold 16 cards (7 in gen 10, 7 in gen 13). Schlit drew 21 times from Sub-Crust Measurements and Venus Orbital Survey and sold 18, including 13 in gen 11. The bot valued every drawn card at ~3.5 M€, whatever the hand.
- **9 paid delegates, 45 M€.** Each scored −0.2 to +2.2 after the 5 M€ fee, which was enough to beat passing. Six of them were Guy's, in gens 6–11, at 3–16 M€ production.
- Guy's milestones and awards were free (Nirgal) and he never funded an award. He wasn't second in any of them either, so there was nothing to gain.

**Fixes after this game** (switchable, so the bench compares old and new head to head):
1. **Opening buy picks the best set that fits the budget**, not the single best card first. It scores cards on the board after the corporation and preludes are in play (their production, stock, tags and tableau). On Guy's hand it now keeps Deuterium Export + Domed Crater, and Domed Crater's value goes from −0.2 to +11 once Power Generation's energy is counted.
2. **A drawn card is worth what you can afford to play.** The bot compares cards coming in (hand plus ~1.5 draft buys a generation) with the cards its income can pay for (~16 M€ each). Past 1.5× that, a draw is worth 1 M€ (its sell price), so Restricted Area at 2 M€ stops. Rich bots still value draws at full price.
3. **A paid delegate has to clear +2 M€ after the fee.**

Still open: the bots value +1 M€ production in gen 1 at only 6.8 M€ (one titanium production step at 17.7). Your engine says it's worth more in these 14-generation games. That's the next thing to test.

### Your drafting vs the bot's

17 of your picks are recoverable this game. **The rebuilt draft agrees with 8 of them (47%)**, against 3 of 14 last game. The misses were Corroder Suits, Mining Rights, GMO Contract, Improved Moon Concrete, L.T.F. Privileges, Herbivores, Molecular Printing, Diaspora Movement and Lunar Exports. Most are cards that fit your Tharsis/Mining Guild plan (Mining Rights, Corroder Suits, Improved Moon Concrete) where the bot took a generically stronger card.

**Bench verdict: the three fixes stay off.** Local server, 3 bots per game, seats rotated, each run against two copies of the engine without the fixes:

| Run | Games | Avg VP with fix / without | Seats won with fix / without | M€ prod gen 5 | M€ prod gen 10 |
|---|---|---|---|---|---|
| All three fixes | 12 | 167 / 168 | 4 of 12 / 8 of 24 | 4.6 / 4.9 | 10.9 / 13.6 |
| All three fixes | 18 | 164 / 174 | 4 of 18 / 14 of 36 | 5.9 / 5.3 | 13.6 / 12.3 |
| Opening buy only | 9 | 162 / 175 | 3 of 9 / 6 of 18 | 7.8 / 3.1 | 14.3 / 10.7 |
| Card draw only | 9 | 193 / 168 | 2 of 9 / 7 of 18 | 4.9 / 4.7 | 13.4 / 12.4 |
| Paid delegates only | 7 | 179 / 177 | 3 of 7 / 4 of 14 | 6.1 / 5.1 | 16.4 / 11.7 |

- Over 30 games the three together won 27% of their seats against 37% for the old engine, about 8 VP worse on average. The live bots keep the old behavior; the fixes stay in the code behind switches (bench tags 6u, 6w, 6x, 6z) for later work.
- The single-fix runs are too small to tell apart from noise (a 9-game run swings about ±15 VP). The opening buy does more than double gen-5 production (7.8 vs 3.1) but didn't turn that into points.

**A bug the bench found: a bot could freeze a game.** The two hung bench games were not a server problem. Luna Trade Federation may pay with titanium where titanium isn't normally allowed, at 1 M€ less than its value (2 instead of 3). The bot counted it at 3: with 2 M€ and 7 titanium it offered 2 M€ + 1 Ti for a 5 M€ delegate, the server refused, and the bot repeated the same answer every 5 seconds. Fixed: titanium now counts at the server's value, and the corrected payment was accepted in the stuck game. It never happened live, but any bot playing Luna Trade Federation could have hit it.

---

## Game sa8f9ea929164: 3 players, 13 gens. Eric 174, Guy 123, Schlit 98

Same settings, you against two bots. Colonies Europa, Ganymede, Leavitt, Mercury, Pallas. Milestones Terran, Landshaper, Merchant3, Sponsor, Lobbyist, Hoverlord, Lunarchitect; awards Collector, Innovator, Constructor, Manufacturer, Physicist, Venuphile, Full Moon.

Your closest 3-player game: 51 points, against 104–203 in the other three (the 4-player games were 42–44). Guy's 123 is the best bot score in the archive (the previous best was 118). The bots ran the same code as last game; only the Luna Trade Federation payment fix was new. So the difference is mostly this game's cards, plus your slower start.

VP at the end of each generation, and M€ production at the start of each:

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Eric | 20 | 19 | 23 | 27 | 34 | 36 | 40 | 53 | 71 | 90 | 104 | 132 | 174 |
| Guy | 19 | 21 | 23 | 28 | 29 | 40 | 41 | 49 | 61 | 75 | 90 | 109 | 123 |
| Schlit | 20 | 21 | 24 | 25 | 28 | 31 | 38 | 44 | 49 | 54 | 69 | 78 | 98 |
| M€ prod Eric | 0 | 0 | 0 | 1 | 4 | 7 | 7 | 9 | 11 | 18 | 26 | 37 | 59 |
| M€ prod Guy | 0 | 0 | 0 | 2 | 4 | 4 | 8 | 9 | 8 | 12 | 13 | 14 | 17 |
| M€ prod Schlit | 0 | 0 | 0 | 0 | 0 | 4 | 4 | 4 | 2 | 3 | 5 | 9 | 13 |

You were level with the bots through gen 7 (40 against 41 and 38) and won it in the last six generations, 40 → 174.

### Eric

Valley Trust + Point Luna (Merger), Ulrich, Mining Operations and Aquifer Turbines. 70 cards in your tableau at the end; Guy 37, Schlit 45.

**What went right**
- **Sponsor, claimed the turn you qualified (gen 5).** Earth Catapult was your third card costing 20 or more, and you claimed right after playing it. Last game Sponsor was lost on play order; this time you played the qualifying card first. The other two slots went to Guy by gen 6 and weren't within your reach. Merchant3 needs 3 of every resource and you had no plant production until gen 11; Terran needs 6 Earth tags and you had 3.
- **Awards: 15 VP again, for 8 M€.** You funded Manufacturer in gen 8 and won it 21–14. Guy funded Constructor (gen 9) and Physicist (gen 10) while trailing you in both. You won them 17–9 and 25–15. That was a bot bug, fixed below.
- **Turmoil.** Your delegates kept Kelvinists in power (they pay 1 M€ per heat production). Its rulings paid you 8, 12 and 12 M€ in gens 5, 7 and 9, against 4–7 for Guy and 1–2 for Schlit. Mars First in gen 10 paid you 13 against 7 and 4. You were chairman three times (+3 TR).
- **Trading.** You traded every generation from gen 2 except gen 5 (15 trades), twice a generation from gen 10.
- **Late game.** You placed 13 cities (32 VP from cities) and put the gen 12–13 greeneries next to them. Immigration Shuttles paid 7 VP for 29 M€. 84 VP in the last three generations.

**Generation by generation** (start-of-generation cash and production; spent = M€ plus steel at 3 and titanium at 4)

| Gen | Start M€ | M€ prod | Bought | Played | Spent | What happened |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 5 | 7 | 13 | Merger into Point Luna, Ulrich, Mining Operations, Aquifer Turbines (ocean), Mars Nomads |
| 2 | 24 | 0 | 1 | 1 | 26 | Mohole Area (+4 heat production). First trade |
| 3 | 24 | 0 | 2 | 2 | 33 + colony 17 | Comet (7 Ti), Vote Of No Confidence, colony on Europa. Sold 1 |
| 4 | 24 | 1 | 2 | 2 | 51 | Electro Catapult, Callisto Penal Mines (+3 M€ production, your first). **Guy claims Merchant3** |
| 5 | 50 | 4 | 3 | 2 | 31 | Earth Catapult, **Sponsor claimed**, Satellites. 1 paid delegate |
| 6 | 44 | 7 | 3 | 5 | 53 | Lunar Industry Complex, Robotic Workforce, Convoy From Europa, Decomposers. **Guy claims Lobbyist (last slot)** |
| 7 | 42 | 7 | 2 | 6 | 76 | Strip Mine, Research Colony, Homeostasis Bureau, Extreme-Cold Fungus, Lunar Trade Fleet. 1 paid delegate |
| 8 | 52 | 9 | 2 | 4 | 63 + colony 17 | Earth Elevator, Cryo-Sleep, Rover Construction, Hackers. Manufacturer funded |
| 9 | 57 | 11 | 4 | 10 | 119 | Field-Capped City (first city), Magnetic Shield, L1 Trade Terminal, Venus Orbital Survey, Orbital Cleanup. 2 paid delegates. Guy funds Constructor |
| 10 | 70 | 18 | 3 | 9 | 114 + SPs 67 | 2 City SPs, colony, Space Port, Comet, Giant Solar Shade, Frontier Town. Temperature and oceans finished. Guy funds Physicist |
| 11 | 96 | 26 | 3 | 9 | 111 + City SP | Pride of the Earth Arkship, Jovian Lanterns, Luna Metropolis, New Holland, Birds. Sold 2 |
| 12 | 115 | 37 | 3 | 12 | 158 + 2 City SPs | Immigration Shuttles, Nitrogen-Rich Asteroid, Commercial District, Cartel, Titan Shuttles. First greenery (plant conversion) |
| 13 | 150 | 59 | 2 | 3 | 40 + SPs 188 | 2 City SPs, 6 Greenery SPs, Luna Train Station, Cultural Metropolis. Sold 2 |

Most of your hand came from draws (Point Luna, Venus Orbital Survey, Research Colony), not purchases. You held 8–14 cards at the start of gens 2–10 but bought only 35 all game, so the big hand cost little. Cash was the limit.

**Where the points went, biggest first**

1. **No M€ production for four generations.** Valley Trust and Point Luna give none, and your gens 1–3 money went into Mars Nomads, Mohole Area, Comet, Vote Of No Confidence and a colony: about 90 M€ of plays that raise TR or heat, not income. Your first M€ production was Callisto Penal Mines in gen 4. You reached 9 by gen 8; last game you were at 36 by gen 6. That's why the bots kept pace until gen 7.
   - In a 13-generation game, 1 M€ of production bought in gen 2 pays about 12 times. TR in gen 2 is worth about 1 VP plus 1 M€ a generation, so a +2 M€ production card usually beats a TR card that early.
   - I can't see your hand or your draft picks (the server hides them), so I can't say which production cards you passed over. The pattern to check next time: if your corporations give no M€ production, look for it first in gens 1–3.
2. **Titanium left over: about 9 at the end (36 M€).** Your titanium production reached 8 in gen 10. You spent 8, 5 and 8 titanium in gens 10–12 and none in gen 13, and finished with 17 after the last production. Like the steel last game: past about gen 10, more titanium production only pays if space cards are still coming.
3. **Heat after the temperature maxed (gen 10).** You started gen 11 with 19 heat and finished with 54, from 14 heat production. Kelvinists made heat production pay until gen 9, so most of it earned its keep. The production you added after gen 8 (12 → 14) didn't.
4. **Paid delegates in gen 12 (Unity).** Unity's ruling paid you 15 M€ and Schlit 16, so it didn't gain you anything on him. Small.

**Who closed the game.** Mars and Venus were finished during gen 11, so the Moon set the length: 9 Moon steps were left at the start of gen 12. Schlit took the last 4 in gen 13 while about 55 points behind you. At 59 M€ production you would have scored about 40 more in a 14th generation. That's not your decision, but it's why this margin is smaller than the 97-point final generation last game.

### The bots this game

- **Best bot scores so far, mostly from milestones and the board.** Guy took Merchant3 (gen 4) and Lobbyist (gen 6, 5 delegates that generation) for 10 VP, plus 12 greenery and 18 city VP.
- **Income is still the weak spot.** Guy had 0 M€ production until gen 4 and 17 by gen 13; Schlit had 0 until gen 6 and 13 at gen 13. They sold 10 and 12 cards.
- **Guy funded two awards he was losing: 34 M€ for 4 VP, which handed you 10.** A bug, fixed after this game:
  - The bot valued "Fund an award" by its best award, then picked the award inside the menu with a generic text score that ignored standings. Both times it took one it was trailing: Constructor 3–4 in gen 9, Physicist 12–15 in gen 10.
  - It also read Constructor ("Colonies and Cities") as colonies only.
  - Now each award inside the menu gets its own value (standings, projection, cost), and "cities" counts. Two new unit tests fail on the old code and pass on the new.
  - Check run on the local server, 6 bot-only games on the fixed code: no errors, and the bots funded 18 awards and won or tied all 18.
- **Gen 7: Guy put 6 delegates into Unity just before passing** (5 paid, 25 M€), after Lobbyist was already claimed. He was chairman in gen 8 (+1 TR), and Unity's ruling paid Guy and Schlit 8 M€ each and you 5. This is what the paid-delegate margin fix targeted; the bench couldn't separate it from noise, so it stays off.
- **Guy sat on titanium:** 15–17 in gens 11–13, and 16 at the end (64 M€ at his titanium value of 4).

---

## Game sb50a869c1965: 4 players, 13 gens. Eric 122, Katya 93, Schlit 69, hostface 62

You and Katya against two bots (Schlit and hostface). No opening-card draft this time, otherwise the usual settings. Colonies Callisto, Enceladus, Leavitt, Luna, Mercury, Miranda (Ceres added by Aridor). Milestones Terran, Landshaper, Merchant3, Sponsor, Lobbyist, Hoverlord, Lunarchitect. Awards Collector, Innovator, Constructor, Manufacturer, Physicist, Venuphile, Full Moon.

VP at the end of each generation, and M€ production at the start of each:

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Eric | 20 | 21 | 20 | 27 | 29 | 35 | 38 | 38 | 41 | 52 | 67 | 90 | 122 |
| Katya | 20 | 20 | 19 | 19 | 18 | 17 | 20 | 26 | 30 | 37 | 50 | 71 | 93 |
| Schlit | 21 | 21 | 20 | 22 | 28 | 29 | 33 | 30 | 32 | 36 | 48 | 58 | 69 |
| hostface | 21 | 21 | 20 | 21 | 22 | 22 | 25 | 21 | 28 | 39 | 47 | 59 | 62 |
| M€ prod Eric | 0 | 4 | 4 | 4 | 9 | 20 | 32 | 33 | 38 | 49 | 66 | 84 | 88 |
| M€ prod Katya | 0 | 5 | 5 | 5 | 7 | 10 | 10 | 15 | 17 | 19 | 22 | 25 | 25 |
| M€ prod Schlit | 0 | 8 | 8 | 8 | 8 | 9 | 10 | 13 | 17 | 20 | 21 | 21 | 21 |
| M€ prod hostface | 0 | 2 | 2 | 2 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

You led by only 5–9 points from gen 4 to gen 9, then pulled away in the last four generations (41 → 122).

### Eric

Aerotech + Aridor (Merger), Established Methods, Ulrich. 61 plays; Katya 54, Schlit 39, hostface 22.

**What went right**
- **Two of the three milestones, each claimed the turn you qualified.**
  - *Terran, gen 4:* Heavy Taxation and Luna Governor made 5 Earth tags, and you claimed straight after.
  - *Sponsor, gen 6:* Interplanetary Trade was your third card costing 20 or more, and you claimed straight after it.
  - That's the habit from the last two reviews working. The third slot went to Schlit (Lobbyist, gen 5).
- **Awards: 15 VP again.** You funded Innovator (gen 10), Constructor and Full Moon (gen 12), and won all three. Katya was second in each.
- **No cards wasted.** You bought 37, sold none, and finished with 1 card in hand.
- **The late city plan worked.** 6 City SPs in gens 11–12, plus Underground City and Noctis City, gave 26 VP from cities, and the gen 12–13 greeneries went next to them.
- **Income from gen 5 on:** 9 → 20 → 32 M€ production in three generations (Heavy Taxation, Luna Governor, Interplanetary Trade, Cartel, and Aridor's new-tag bonus), then 49 by gen 10.

**Generation by generation** (start-of-generation cash and production; "cards" is what you paid for project cards, with steel and titanium at face value)

| Gen | Start M€ | M€ prod | Bought | Played | Cards | What happened |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 4 | 7 | 10 | Merger into Aridor, Established Methods (Build Colony SPs on Luna and Mercury), Ulrich, Sponsors, Business Network. Aridor added Ceres |
| 2 | 44 | 4 | 4 | 0 | 0 | **No cards played.** 2 Power Plant SPs (22 M€). 2 delegates in Reds (1 paid). Chairman |
| 3 | 29 | 4 | 1 | 0 | 0 | **No cards played.** Power Plant SP (11 M€), 1 delegate |
| 4 | 42 | 4 | 3 | 4 | 55 | First trade (Luna). Ice Moon Colony, Heavy Taxation, Luna Governor, **Terran claimed**, Strip Mine. 3 delegates (2 paid), chairman. Corrosive Rain cost you 10 M€ |
| 5 | 27 | 9 | 1 | 3 | 30 | Rego Plastics, Miranda Resort, Microgravity Nutrition, Power Plant SP. You passed, then **Schlit claimed Lobbyist** |
| 6 | 43 | 20 | 3 | 3 | 47 | Cartel, Interplanetary Trade, **Sponsor claimed**, Electro Catapult |
| 7 | 61 | 32 | 3 | 4 | 58 | Research Coordination, Carbon Nanosystems, L.T.F. Headquarters (second trade fleet), Spin-Inducing Asteroid. Traded with Leavitt |
| 8 | 61 | 33 | 3 | 8 | 72 | Underground City (your first city), Lunar Beam, Casinos, Moon Tether, Luna Political Institute and three more. Aquifer SP. The global event took 2 TR |
| 9 | 76 | 38 | 3 | 7 | 82 | Immigration Shuttles, Aerobraked Ammonia Asteroid, Darkside Incubation Plant, Dirigibles, Tropical Resort. Colony on Enceladus |
| 10 | 81 | 49 | 3 | 8 | 86 | Titanium Market Monopolists, Titan Shuttles, Rover Drivers Union, Gene Repair, Ants. **Innovator funded**. 2 trades |
| 11 | 99 | 66 | 5 | 11 | 77 | Terraforming Ganymede, Galilean Waystation, Grass, Food Factory, City Parks. 4 City SPs, Aquifer SP, first greenery. Mud Slides cost you 8 M€ |
| 12 | 122 | 84 | 2 | 4 | 26 | 2 City SPs, 3 Greenery SPs. **Constructor and Full Moon funded.** Riots cost you 12 M€ |
| 13 | 127 | 88 | 2 | 2 | 17 | Noctis City, Aerosport Tournament, 7 Greenery SPs and a plant greenery |

**Where the points went, biggest first**

1. **A slow first four generations.** You played no project cards in gens 2 and 3, with 44 and 29 M€ to start them. The money went into 4 Power Plant SPs (44 M€ in gens 2–5), cards bought for later, and delegates. M€ production stayed at 4 until gen 5. Your hand grew from 2 to 10 cards over the same stretch, so you had cards, just none you could or wanted to play yet.
   - The energy wasn't wasted. It paid for the first trade and fed Strip Mine, Electro Catapult and Underground City. But a Power Plant SP is 11 M€ for 1 energy a generation, and an M€-production card in gen 2 pays about 12 times.
   - I can't see your hand (the server hides it), so I can't tell whether anything better was playable. If it was mostly Earth- and Moon-tag cards waiting on requirements, the gen 2–3 money could have gone into a third colony or an earlier trade fleet instead.
   - The effect: your lead stayed under 10 points until gen 9.
2. **Steel piled up again.** You started gens 10–13 with 10, 16, 24 and 28 steel and ended with about 29 (about 58 M€ of value, since steel pays 2 M€ on building cards). You still added steel production in gen 12 (Mare Nectaris Mine). Same leak as s6e6f70dc063a: from about gen 10, steel only pays if building cards are still coming, and City SPs can't use it.
3. **Lobbyist went to Schlit right after you passed in gen 5.** You had sent 8 delegates by then, the same as Schlit, but some went back to your reserve when chairmen changed and parties took power. I can't rebuild your exact count at that moment from the logs. If you were one delegate short, that delegate plus the claim (13 M€) beat Microgravity Nutrition (11 M€, 1 VP), and it would have taken 5 VP off Schlit.
4. **Turmoil events cost you about 30 M€ and 2 TR:** Corrosive Rain (gen 4, 10 M€), the gen 8 event (2 TR), Mud Slides (gen 11, 8 M€), Riots (gen 12, 12 M€). Each hit everyone, so the cost was relative. The upcoming event is shown a generation ahead, and some of them depend on party influence.
5. **Small ones:**
   - About 4 paid delegates (20 M€), which made you chairman twice (+2 TR). Fair.
   - With one fleet, you didn't trade in gens 2, 3, 5 and 6. That's 4 idle trades, each worth about 9 M€.

**Who closed the game.** The Moon set the length. In gen 13, Katya, hostface (as World Government) and you each raised Moon rates, so nobody in particular closed it. With 88 M€ production, a 14th generation would have been worth about 30 more points of margin.

### Katya

Cheung Shing MARS + Luna First Incorporated (Merger), Martian Industries, Zan. Second place, 29 behind.

**What went right**
- **Zan plus Reds is a real plan.** Zan makes you immune to Reds' ruling policy, so putting your delegates in Reds (all 9 you sent, then Zan's 6) slowed everyone's terraforming but yours.
- **Second in all three awards** (6 VP), ahead of both bots.
- **A strong finish:** 30 → 93 VP in the last four generations, with 54 plays and 1 card left in hand.

**Where the points went, biggest first**

1. **Zan's one-time action, used in gen 8, could have won Lobbyist in gen 1 or 2.** Zan places *all* your remaining delegates in Reds at once. Lobbyist counts delegates out of your reserve, so after Zan you have all 7 in play, and the claim is just 8 M€.
   - Schlit claimed Lobbyist in gen 5, when you had sent 5 delegates. Used before then, Zan was 5 VP for you, 5 fewer for Schlit, and Reds in charge from gen 2.
   - When you used it in gen 8, it paid you 6 M€.
2. **Luna First Incorporated wasn't used until gen 10.** It gives +1 M€ production for every Moon rate step *you* raise, plus 1 M€ whenever *anyone* raises one.
   - The game had 22 Moon steps; you raised 5, all in gens 10–12.
   - One step in gen 3 is worth about 10 M€ of production over the game, plus the TR. Your M€ production was 5 until gen 5 and 10 at gen 7. Two or three early Moon raises would have doubled it.
3. **A big hand you couldn't afford.** You held 9–13 cards from gen 4 to gen 11 and played 1–3 a generation through gen 7. You bought 36 cards and sold 11 of them in gens 11–13. That's 33 M€ spent for 11 M€ back. Buy for this generation and next until income catches up.

### The bots this game

- **hostface had no M€ production from gen 7 to the end** (2 before that). Crescent Research Association + Arklight with World Government Advisor. It played 22 cards and finished with 34 steel and 13 titanium unused. That's the worst bot economy in the archive, and the same root cause as before: the bots don't build income.
- **Schlit hoarded steel:** 21 by gen 7, 44 by gen 12, 43 at the end, from Moon mining tiles and Lunar Steel. I checked the log: it does pay with steel on building cards (Cultural Metropolis, Research Outpost and others). It just didn't hold enough building cards for that much steel. It also sold 10 cards in gen 5.
- These two games ran on the code from Nov 3, which lacked the award fix (below).

---

## Game s633e9db25908: 3 players, 13 gens. Eric 197, Guy 101, Schlit 89

You against two bots. Your colonies were on Triton, Pluto, Luna (added by Maria) and Europa; you also traded with Io. Milestones Terran, Landshaper, Merchant3, Sponsor, Lobbyist, Hoverlord, Lunarchitect.

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Eric | 20 | 19 | 26 | 32 | 28 | 35 | 43 | 52 | 70 | 99 | 115 | 142 | 197 |
| Guy | 27 | 26 | 34 | 42 | 41 | 42 | 48 | 52 | 62 | 62 | 83 | 92 | 101 |
| Schlit | 24 | 23 | 25 | 24 | 33 | 32 | 38 | 40 | 41 | 56 | 58 | 73 | 89 |
| M€ prod Eric | 0 | 3 | 3 | 5 | 7 | 12 | 14 | 18 | 23 | 28 | 41 | 82 | 108 |
| M€ prod Guy | 0 | 2 | 2 | 3 | 5 | 4 | 6 | 8 | 15 | 16 | 18 | 19 | 25 |
| M€ prod Schlit | 0 | 0 | 0 | 1 | 3 | 3 | 3 | 10 | 14 | 13 | 14 | 17 | 25 |

Guy led until gen 8 (42 to your 32 at gen 4), and your TR sat at 18–22 through gen 9 while the bots were at 27–29. Then you scored 145 in the last five generations.

### Eric

Sagitta Frontier Services + Septem Tribus (Merger), New Partner, Strategic Base Planning, Maria. 89 plays; Guy 42, Schlit 45.

**What went right**
- **Lobbyist, gen 7.** Your two delegates that generation finished it, and you claimed before Guy took the last slot (Terran) the same generation. The other two were out of reach: Sponsor went in gen 3, when you had one qualifying card, and Terran needed Earth tags you didn't have (2).
- **Awards: 15 VP.** You funded Manufacturer (gen 8) and Innovator (gen 10), and won Collector, which Schlit had funded in gen 3.
- **Heat into temperature every generation from gen 6**, and plants into greenery from gen 9.
- **The finish:** M€ production 28 → 41 → 82 → 108 in gens 10–13 (Gyropolis, Cyberia Systems, Luna Train Station, Acquired Company and the rest). 55 VP in the last generation alone: 4 City SPs, 6 Greenery SPs and 10 cards.

**Generation by generation**

| Gen | Start M€ | M€ prod | Bought | Played | Cards | What happened |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 4 | 8 | 40 | Merger into Septem Tribus, New Partner, Strategic Base Planning (Triton colony and a city), Maria, Space Port Colony (Pluto), Regolith Eaters |
| 2 | 26 | 3 | 3 | 2 | 17 | Neptunian Power Consultants, Extremophiles. 2 delegates (1 paid) |
| 3 | 25 | 3 | 3 | 2 | 12 | Building Industries, Standard Technology, Maria added Luna and you colonized it. **Schlit funds Collector; Guy claims Sponsor** |
| 4 | 41 | 5 | 1 | 2 | 32 | Colony on Europa, Electro Catapult, Lava Tube Settlement. Pandemic cost you 9 M€ |
| 5 | 21 | 7 | 3 | 3 | 36 | Medical Lab, Lunar Beam, Space Hotels. Couldn't pay for Neptunian Power Consultants' effect. Riots cost you 8 M€ |
| 6 | 26 | 12 | 2 | 6 | 56 | Dusk Laser Mining, Cloud Tourism, Martian Rails, Solarnet, GHG Factories, Urban Decomposers. 2 trades (your first), 2 heat conversions. 2 delegates (1 paid) |
| 7 | 41 | 14 | 3 | 3 | 47 | **Lobbyist claimed.** Arctic Algae, AI Central, Titanium Extraction Center. **Guy claims Terran (last slot)**. 2 delegates (1 paid) |
| 8 | 40 | 18 | 3 | 5 | 46 | **Manufacturer funded.** Research Coordination, Miranda Resort, Grass, Venus Shuttles, Olympus Conference |
| 9 | 54 | 23 | 4 | 8 | 76 | First greenery. Magnetic Shield, Kelp Farming, Livestock, Lunar Trade Fleet, Advanced Alloys, Processor Factory |
| 10 | 80 | 28 | 4 | 14 | 104 | **Innovator funded.** Anti-Gravity Technology, Lake Marineris, Sulphur Exports, Venus Orbital Survey, Acquired Company, Urbanized Area. Air Scrapping SP |
| 11 | 96 | 41 | 4 | 15 | 141 | Gyropolis, Interplanetary Trade, Io Sulphur Research, Protected Valley, Hi-Tech Lab, Ganymede Colony. Asteroid SP. Sold 3 |
| 12 | 147 | 82 | 4 | 11 | 103 | Luna Train Station, Cyberia Systems, Research Outpost, Red Spot Observatory. Lunar Mine SP, 2 Lunar Habitat SPs, City SP. Sold 4 |
| 13 | 175 | 108 | 2 | 10 | 104 | Io Mining Industries, Immigration Shuttles, Titan Air-scrapping, Maxwell Base. 4 City SPs, 6 Greenery SPs. Sold 6 |

**Where the points went, biggest first**

1. **A slow first seven generations, for the third game running.** M€ production was 3, 3, 5, 7, 12 and 14 at the start of gens 2–7, and your TR fell from 20 to 18. Your gens 1–5 money went into action cards and engines (Regolith Eaters, Extremophiles, Neptunian Power Consultants, Electro Catapult) and two colonies, which pay back slowly. Neptunian Power Consultants needed 5 M€ every time someone placed an ocean, and in gen 5 you couldn't pay it. By contrast, in s6e6f70dc063a you were at 33 by gen 6. The same pattern is below for all three recent games.
2. **13 cards sold in gens 11–13** (3, 4 and 6). You held about 8 cards most of the game. Some came free from draws (Olympus Conference, Research Coordination), but at 3 M€ a card, the bought ones cost you roughly 30 M€ for 13 back. In the gen 13 sell that's your rule working (dump dead cards at the end). The 7 sold in gens 11–12 were cards bought in gens 8–10 that never got played.
3. **Your second trade fleet sat idle for most of gens 2–9.** You had 2 fleets from the start but made your first trades in gen 6, and none in gens 7–9. That's 14 trades skipped out of 16 possible in gens 2–9. Cash was tight (21–41 M€ at the start of gens 2–8) and each trade costs 9 M€ without energy, so this was partly forced. But with colonies on Luna, Pluto, Triton and Europa, each trade also paid your own colony bonuses.
4. **Delegates: 5 paid (25 M€).** Two in gen 7 won Lobbyist, which was well spent. The paid one in gen 13 earned nothing, because nothing in Turmoil scores after the last generation.
5. **Late cards that returned little** (about 20 M€ for 0–1 VP): Venus Magnetizer, Thermophiles, Worms, Soil Enrichment, Magnetic Field Dome. Small next to a 96-point margin.

**Who closed the game.** Mostly you: 2 Lunar Habitat SPs and a Lunar Mine SP in gen 12, then several Moon raises in gen 13. With 108 M€ production, one more generation would have added roughly 80 to the margin. Ending it was right for the win.

### The bots this game

- **Schlit funded Collector in gen 3 and lost it to you.** This is the award bug fixed in d10a791 after game sa8f9ea929164. These games still ran the old code. The fix went live when the service restarted on Nov 5 at 22:41, after both games ended.
- **Guy led until gen 8 on TR and milestones** (Sponsor gen 3, Terran gen 7), but its M€ production was 25 at the end against your 108.

---

## Game saaef7b876e15: 3 players, 14 gens. Eric 212, Hoebag 136, Schlit 86

You against two bots, on the version with the award fix. Colonies Callisto, Europa, Ganymede, Pluto and Triton. Milestones Terran, Landshaper, Merchant3, Sponsor, Lobbyist, Hoverlord, One Giant Step. Hoebag played Tharsis Republic; Schlit played Philares.

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Eric | 20 | 20 | 21 | 22 | 26 | 25 | 34 | 49 | 57 | 75 | 101 | 128 | 154 | 212 |
| Hoebag | 26 | 24 | 23 | 34 | 36 | 43 | 54 | 63 | 67 | 79 | 90 | 104 | 113 | 136 |
| Schlit | 24 | 24 | 26 | 26 | 27 | 28 | 31 | 32 | 38 | 50 | 60 | 70 | 75 | 86 |
| M€ prod Eric | 0 | 0 | 0 | 4 | 3 | 4 | 8 | 8 | 21 | 44 | 47 | 51 | 61 | 85 |
| M€ prod Hoebag | 0 | 1 | 3 | 5 | 6 | 7 | 12 | 14 | 19 | 22 | 23 | 27 | 43 | 55 |
| M€ prod Schlit | 0 | 0 | 0 | 4 | 4 | 4 | 4 | 4 | 4 | 3 | 3 | 3 | 3 | 3 |

(VP at the end of each generation; M€ production at the start of it. Final M€ production: Eric 100, Hoebag 64, Schlit 4.)

Hoebag led on points through gen 9 (79 to your 75 at the end of gen 9). This is the strongest bot result in the 11 recorded games: Guy's 123 in sa8f9ea929164 was the previous best.

### Eric

Point Luna + Aerotech + Recyclon (Merger, and Double Down copying Merger), Karen, Galilean Mining from Karen in gen 3. 93 plays; Hoebag 47, Schlit 46.

**What went right**
- **Three corporations.** Merger twice through Double Down is a strong opening. Point Luna's draws kept 10–18 cards in your hand from gen 4 to gen 9, and Aerotech paid titanium for the cards you passed on.
- **Awards: 15 VP again.** You funded Innovator (gen 9) and Physicist (gen 10), and won Manufacturer, which Hoebag funded in gen 7 while leading it 8 to 1. Your steel and heat production went 1 → 13 by the end; Hoebag's went down to 9.
- **0 cards sold all game**, 1 left in hand. Bought 43, played all but one.
- **The middle game.** M€ production 8 → 21 → 44 in gens 8–10 (16 Psyche, Venus Governor, Sulphur Exports, Momentum Virium Habitat, Satellites, Livestock). 10 cards in gen 8, then 10, 10, 15 and 9 in gens 11–14.
- **Cities: 50 VP.** 11 City standard projects in gens 11–14, with greeneries around them (26 greenery VP). 58 VP in the last generation.

**Generation by generation**

| Gen | Start M€ | M€ prod | Hand | Bought | Played | What happened |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 4 | 8 | Merger, Double Down (Merger again): Point Luna, Aerotech, Recyclon. Karen. Static Harvesting. Colony on Europa (SP) |
| 2 | 30 | 0 | 6 | 3 | 2 | Darkside Smugglers' Union, Geothermal Power. Traded with Pluto |
| 3 | 31 | 0 | 9 | 3 | 3 | Galilean Mining (Karen), Solar Wind Power, Commercial District. Global Dust Storm |
| 4 | 27 | 4 | 10 | 2 | 5 | Ceres Tech Market, Luna Project Office, Convoy From Europa, Jet Stream Microscrappers, Business Network. **Hoebag claims Landshaper** |
| 5 | 36 | 3 | 10 | 4 | 4 | Sub-Crust Measurements, Colonial Representation, Trade Envoys, Galilean Waystation |
| 6 | 29 | 4 | 13 | 5 | 2 | Mining Rights, Cartel. **Hoebag claims Terran** (you had 3 Earth tags) |
| 7 | 48 | 8 | 18 | 3 | 4 | Giant Solar Shade, Arctic Algae, Stratospheric Birds, Underground Detonators. Colony on Ganymede. 2 delegates. **Hoebag claims Lobbyist (last slot) and funds Manufacturer** |
| 8 | 55 | 8 | 18 | 2 | 10 | 16 Psyche, Sky Docks, Sulphur Exports, Venus Governor, Underground City, Industrial Microbes, Quantum Communications, Mooncrate Block Factory, Ishtar Expedition, Virus. First city and greenery. Second fleet |
| 9 | 55 | 21 | 15 | 2 | 7 | **Innovator funded.** Momentum Virium Habitat, Satellites, Livestock, Cloud Tourism, Mining Quota |
| 10 | 78 | 44 | 16 | 3 | 4 | **Physicist funded.** Tundra Farming, Maxwell Base, Asteroid Hollowing, Standard Technology. Asteroid SP. 3 delegates |
| 11 | 88 | 47 | 12 | 3 | 10 | Homeostasis Bureau, Protected Valley, Comet Aiming, Venus Orbital Survey, Imported Nitrogen, Titanium Market Monopolists. 2 City SPs |
| 12 | 103 | 51 | 6 | 3 | 10 | Space Elevator, Molecular Printing, Aqueduct Systems, Jupiter Floating Station and 6 more. Asteroid SP, 5 City SPs. 2 delegates |
| 13 | 103 | 61 | 7 | 3 | 15 | Earth Elevator, L1 Trade Terminal, Capital, Lunar Exports, Advanced Ecosystems and 10 more. City SP |
| 14 | 138 | 85 | 3 | 3 | 9 | Luna Senate, Trees, Plantation, Shipment to Earth and 5 more. 3 City SPs, 3 Greenery SPs, 6 plant conversions. 3 delegates |

**Where the points went, biggest first**

1. **No milestones: Hoebag took all three by gen 7 (a 15 VP gain for it, 0 for you).**
   - Landshaper (gen 4): you had the special tile from gen 3 (Commercial District) but no city or greenery until gen 8.
   - Terran (gen 6): you were at 3 Earth tags, then 4 at gen 7 and 5 at gen 9. One generation earlier would have tied the race.
   - Lobbyist (gen 7): Hoebag sent 5 delegates that generation to finish it.
   - Merchant3, Sponsor, Hoverlord and One Giant Step were never claimed, because only three milestones can be claimed per game.
2. **A slow start, for the fourth game running.** M€ production was 0 at the start of gens 2 and 3, and 4, 3, 4, 8, 8 in gens 4–8. Your gens 2–6 money went mostly into energy (Static Harvesting, Geothermal Power, Solar Wind Power: 5 energy production) and into buying cards: 17 cards in gens 2–6, while you played 16. Energy built up (10 at the end of gen 5) and paid for one trade, in gen 8. Commercial District (+4, gen 3) and Cartel (gen 6) were the only income cards before gen 8. The engine arrived in gens 8–10, and from gen 9 on you scored 155 to Hoebag's 69.
3. **Delegates in the last generation (corrected).** You sent 3 delegates to Reds in gen 14, two of them paid. They weren't wasted: you placed them to meet a card's requirement (your note after the review). The log shows them after your last card play of the generation, so if the card was the one left in your hand, it didn't get played.
4. **The second trade fleet was idle in gens 9–13.** Darkside Smugglers' Union gave you a free trade every generation, which is good. But it uses a fleet, so the fleet you added in gen 8 traded only in gen 14. That's 5 trades skipped, worth roughly 25 M€ net. You had 6–8 titanium most of those generations, and a trade costs 3.
5. **Your cities also paid Hoebag.** Tharsis Republic gains 1 M€ production for every city placed on Mars. Your 11 City SPs in gens 11–14 are most of why Hoebag's M€ production went 27 → 43 → 55 in the last three generations. That cost you nothing on your margin; it's just something to know when a Tharsis player is at the table.

**Who closed the game.** Mars and Venus were finished by gen 13, but the Moon wasn't: it went 5/7/5 at the start of gen 12 and 8/7/8 at the start of gen 14. In gen 13 only two Moon steps were raised (Schlit's habitat raise, and yours as World Government). Schlit's Lunar Mine SP finished it in gen 14. Without the Moon the game ends after gen 12 at 128 to 104. The two extra generations gave you 84 more points to Hoebag's 32.

### The bots this game

Better than any game so far: Hoebag scored 136 with all 3 milestones and second place on all 3 awards. Schlit scored 86. What's still costing them points, biggest first:

1. **Their game-length estimate broke at gen 11.** It was within one generation through gen 10. Then it read 1.9 generations left at gen 11 (there were 4), 1.4 at gen 12 (3) and 1.0 at gen 13 (2).
   - **Two causes:**
     - Gen 10 raised 18 global steps, which made the table look twice as fast as it was.
     - The model assumes everyone rushes the Moon once Mars is done. Here the last 3 Moon steps took two generations, because nobody wanted to pay for them.
   - **The effect:** both bots switched to end-of-game play three generations early. Schlit sold 11 cards in gens 11–14. In gen 12, Hoebag bought 1 of 4 cards while holding 79 M€.
2. **Hoebag didn't buy enough cards.** It started every generation from gen 5 with 45–94 M€ and 0–3 cards in hand.
   - In gens 6, 7 and 12 it bought 1 of the 4 cards on offer. For example, gen 7: 50 M€ and 2 cards in hand, and it passed on Vesta Shipyard, Black Polar Dust and Rego Plastics.
   - Spare cash went into standard projects, which is fine, but spare steel can't go there. Hoebag finished with 33 unspent steel (about 66 M€) and no cards to spend it on.
3. **Schlit never built income.** Its M€ production was 0–4 all game.
   - Space Port (+4, gen 3) was its only income card, and Habitat 14 later cut it by 1.
   - It sold 18 of the 33 cards it bought.
   - In the last generation it paid 39 M€ for Io Mining Industries: production it would never collect, plus about 2 VP.
4. **Hoebag funded Manufacturer while leading, then weakened its own lead.** It funded at 8 to your 1, which was a reasonable bet. Then in gen 9 it played Sterling Vents, which cuts 2 heat production. You won the award 13 to 9.

**Fixed after this game (Nov 6):** the game-length estimate now caps how fast the table finishes the Moon/Venus once Mars is done (1.5 steps per player per generation, fitted on 10 archived games), and drafting and buying count steel/titanium on hand against building/space card prices. Local bench, 64 games of new vs old code in Eric's settings: 38 wins to 26, +7 VP a seat, 40 cards bought vs 37.

---

## Game s6cb15d9bec99: 4 players, 13 gens. Eric 218, Schlit 160, Katya 88, Guy 76

You and Katya against two bots, on the Nov 5 code (before the Nov 6 fixes). Colonies Callisto, Leavitt, Luna, Miranda, Pallas, Venus. Milestones Terran, Landshaper, Merchant3, Sponsor, Lobbyist, Hoverlord, One Giant Step. Awards Collector, Innovator, Constructor, Manufacturer, Physicist, Venuphile, Lunar Magnate. Schlit played Philares; Guy played Teractor. The bots' service crashed at 19:56 in gen 11, because my bench games had filled the disk. It was restarted 13 minutes later on the same code; that's why Guy stalled.

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Eric | 22 | 20 | 26 | 27 | 31 | 34 | 47 | 54 | 68 | 100 | 127 | 165 | 218 |
| Schlit | 27 | 29 | 31 | 30 | 32 | 40 | 42 | 51 | 65 | 80 | 104 | 121 | 160 |
| Katya | 19 | 18 | 19 | 22 | 23 | 25 | 31 | 39 | 46 | 53 | 61 | 76 | 88 |
| Guy | 24 | 24 | 28 | 29 | 30 | 29 | 34 | 36 | 39 | 46 | 53 | 62 | 76 |
| M€ prod Eric | 0 | 6 | 9 | 19 | 22 | 27 | 27 | 44 | 51 | 51 | 62 | 67 | 75 |
| M€ prod Schlit | 0 | 0 | 0 | 1 | 5 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 6 |
| M€ prod Katya | 0 | 4 | 4 | 6 | 7 | 13 | 13 | 16 | 20 | 21 | 28 | 30 | 34 |
| M€ prod Guy | 0 | 6 | 7 | 8 | 8 | 8 | 8 | 10 | 10 | 10 | 12 | 12 | 12 |

(VP at the end of each generation; M€ production at the start of it. Final M€ production: Eric 83, Katya 40, Schlit 27, Guy 13.)

Schlit led through gen 6 and stayed within 15 points of you until gen 9. Its 160 is the highest bot score in the archive (Hoebag's 136 in saaef7b876e15 was the previous best).

### Eric

Valley Trust + Sagitta Frontier Services (Merger), Business Empire, Nobel Prize, Faraday. 82 plays; Schlit 59, Katya 54, Guy 34.

**What went right**
- **Your fastest start in five games.** M€ production was 6 at gen 2, 19 at gen 4 and 27 at gen 6. In the four games before this one it was 3–9 at gen 5.
  - Business Empire gave +6. Then plain income cards in gens 2–4: Sponsors, Acquired Company, Corroder Suits, Rad-Suits and Luna Governor.
  - That's exactly what the last review suggested.
- **Terran in gen 3**, claimed as soon as you qualified. Guy took Hoverlord the same generation and Schlit took Sponsor in gen 6, so the slots were gone by gen 6. One of three is your usual share; this time you were first.
- **Awards: 15 VP again**, 12 games in a row. You funded Innovator (gen 7), Constructor and Physicist (gen 10) and won all three.
- **Trades every generation from gen 2**, 20 in all. Your 3 energy production paid for most of them.
- **No idle steel.** You started every generation with 0–3 steel.
- **The middle game.** You played 5, 8, 11 and 14 cards in gens 8–11.
  - Io Mining Industries, Immigration Shuttles, Space Elevator and 16 Psyche were all in by gen 11.
  - Venusian Animals (gen 10) scored 19 VP and Predators 9.
- **Cities: 34 VP** from 5 City SPs, Capital and Immigrant City, with 15 greenery VP around them.

**Generation by generation**

| Gen | Start M€ | M€ prod | Hand | Bought | Played | What happened |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 4 | 9 | Merger: Valley Trust + Sagitta. Business Empire, Nobel Prize, Faraday. Minority Refuge, Lunar Beam, Trade Envoys. Chairman |
| 2 | 31 | 6 | 4 | 2 | 3 | Mars Nomads, Rad-Suits, Corroder Suits. First trade. Revolution took 2 TR |
| 3 | 48 | 9 | 4 | 2 | 3 | Luna Metropolis, Sponsors, Acquired Company. **Terran claimed** |
| 4 | 42 | 19 | 4 | 3 | 4 | Designed Microorganisms, Stratospheric Expedition, Luna Governor, Venus Waystation |
| 5 | 53 | 22 | 6 | 4 | 3 | Cloud Tourism, Darkside Incubation Plant, Topsoil Contract. City SP, first greenery |
| 6 | 49 | 27 | 7 | 2 | 2 | Ecological Zone, Lunar Mining. Colony SP. **Schlit claims Sponsor (last slot)** |
| 7 | 58 | 27 | 10 | 2 | 3 | Mare Serenitatis Mine, Lunar Exports, Miranda Resort. **Innovator funded** |
| 8 | 68 | 44 | 11 | 2 | 5 | Space Elevator, Immigration Shuttles, Io Mining Industries, Technology Demonstration |
| 9 | 77 | 51 | 14 | 3 | 8 | L1 Trade Terminal, Titan Floating Launch-pad, Tectonic Stress Power, Staging Station "Behemoth" and 4 more. 2 trades |
| 10 | 96 | 51 | 14 | 4 | 11 | Capital, Venusian Animals, Ice Moon Colony, Darkside Meteor Bombardment and 7 more. **Constructor and Physicist funded.** 6 delegates, 3 trades |
| 11 | 117 | 62 | 17 | 4 | 14 | 16 Psyche, Methane From Titan, Kelp Farming, Predators and 10 more. 1 card sold |
| 12 | 109 | 67 | 8 | 2 | 6 | Copernicus Tower, Nitrogen from Titan, Imported Nitrogen, Immigrant City. 4 City SPs, 5 delegates, 3 trades |
| 13 | 130 | 75 | 9 | 1 | 11 | Beam From A Thorium Asteroid, Magnetic Field Generators, Farming, Luxury Foods and 7 more. 4 Greenery SPs, City SP. 6 cards sold |

**Where the points went, biggest first**

This is your cleanest game in the archive, so the list is short.

1. **Gens 6–7 stalled at 27 M€ production.**
   - You started gen 7 with 58 M€ and 10 cards and played three: Mare Serenitatis Mine, Lunar Exports and Miranda Resort. None of them were M€ income.
   - The jump to 44 came a generation later, from Immigration Shuttles and Io Mining.
   - With 10 cards in hand, playing an income card one generation earlier would have paid about 6 more times.
2. **7 cards sold**, 6 of them in gen 13. That's about 21 M€ spent on cards you didn't play, with 7 M€ back. Small, but your hand was 14–17 cards in gens 9–11, and buying 3–4 a generation then was more than you could play.
3. **Schlit finished ahead of you on TR, 46 to 41.** Mostly Turmoil:
   - Everyone loses 1 TR a generation under Turmoil.
   - Schlit was chairman 4 times.
   - Revolution took 2 TR from you in gen 2.
   - Your delegates did earn their keep: you were chairman in gens 7, 9 and 10.

**Who closed the game.** Mars, Venus and the Moon all finished in gen 13. With 75 M€ production, a 14th generation would have been worth about 35 more points to you, but you didn't control the timing.

### Katya

The Darkside of The Moon Syndicate + Arklight + Junk Ventures (Merger, and Double Down copying Merger), Naomi. Third with 88, ahead of Guy.

**What went right**
- **Three corporations**, from a Merger plus Double Down opening.
- **You beat a bot** (Guy, 76), and your engine kept growing to the end. M€ production was 13 at gen 6, 21 at gen 10 and 34 at gen 13. Space Hotels (+4), Callisto Penal Mines (+3) and Field-Capped City paid off.
- **A strong last two generations:** you played 16 cards in gens 12–13, and your VP went from 61 to 88.
- **Second in Constructor** (2 VP).

**Generation by generation**

| Gen | Start M€ | M€ prod | Hand | Bought | Played | What happened |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | — | 8 | Merger ×2: Darkside Syndicate, Arklight, Junk Ventures. Naomi. Solar Reflectors (23 M€, +5 heat). Colony SP |
| 2 | 24 | 4 | 5 | 2 | 2 | Jet Stream Microscrappers, Lunar Steel |
| 3 | 26 | 4 | 6 | 2 | 3 | Artificial Photosynthesis, Recruitment, Robot Pollinators. 3 delegates, chairman |
| 4 | 21 | 6 | 6 | 2 | 1 | Wildlife Dome |
| 5 | 32 | 7 | 8 | 3 | 2 | Industrial Microbes, Community Services |
| 6 | 35 | 13 | 10 | 4 | 3 | Import of Advanced GHG, Local Shading, Windmills. First trade |
| 7 | 55 | 13 | 13 | 3 | 3 | Titan Air-scrapping, Callisto Penal Mines, Grass |
| 8 | 41 | 16 | 14 | 2 | 3 | House Printing, Mooncrate Block Factory, Red Appeasement. City SP. Chairman |
| 9 | 51 | 20 | 17 | 2 | 4 | Earth Elevator (43 M€), Fuel Factory, WG Project |
| 10 | 46 | 21 | 17 | 3 | 5 | Field-Capped City, Space Hotels, Ice Asteroid, Heather, Sabotage |
| 11 | 68 | 28 | 16 | 3 | 4 | Terraforming Ganymede, Mining Colony, Release of Inert Gases, Robotic Workforce |
| 12 | 73 | 30 | 16 | 1 | 9 | Luna Ecumenopolis, Maxwell Base, Tropical Resort, Atmo Collectors and 5 more |
| 13 | 71 | 34 | 16 | 2 | 7 | Cultural Metropolis, Artificial Lake, Airliners, Atmoscoop and 3 more. 4 delegates. **12 cards sold** |

**Where the points went, biggest first**

1. **A slow first five generations.** M€ production was 4–7 through gen 5, and you played 1–3 cards a generation.
   - Solar Reflectors in gen 1 took 23 of your first M€ for 5 heat production.
   - Heat is worth about half an M€ production while the temperature can still rise, so that was roughly +2.5 M€ production for 23 M€.
   - A +3 or +4 M€ card in its place would have doubled your gen 2–5 income.
   - Your VP stayed at 18–25 through gen 6 while Schlit went to 40.
2. **A hand you couldn't play: 12 cards sold at the end.**
   - You held 13–17 cards from gen 7 on and kept buying 1–4 a generation: 34 bought, 12 sold in gen 13. That's 36 M€ spent for 12 M€ back.
   - Same pattern as sb50a869c1965 (11 sold).
   - From about gen 8, if your hand is already 10+, buy only cards you'll play this generation or next. The 24 M€ saved is about one more Greenery SP.
3. **No milestones.**
   - All three were gone by gen 6: Terran to Eric and Hoverlord to Guy in gen 3, Sponsor to Schlit in gen 6.
   - Arklight's animals and Junk Ventures' card flow don't line up with any of them, so this one was hard.
   - It's worth a look in gen 2 each game: which milestone is two cards away?
4. **4 delegates in gen 13**, all sent after Cultural Metropolis. Turmoil doesn't score after the last generation. If none of them completed a card requirement, that was up to 15 M€ that could have gone toward a greenery.

### The bots this game

- **Schlit scored 160 on 6 M€ production.** Philares, with Project Eden, Established Methods and Gordon.
  - Its M€ production sat at 6 from gen 6 to gen 13.
  - Instead it terraformed (TR 46, the table's highest) and took Sponsor.
  - It scored 84 VP from cards: Venusian Insects 11, Pets 9, Luna Senate 9, Fish 7, Physics Complex 6.
  - TR is income too: with TR 29–45, Schlit started each of gens 9–13 with 41–65 M€.
- **Guy had the weakest game.** Teractor, UNMI Contractor, Allied Bank, Rogers.
  - TR 25 at the end, M€ production 6–12, 34 cards played.
  - It bought 34 cards and sold 19: the same sell leak as before.
  - Its best card was Stratospheric Birds (17 VP).
- **This game ran on the Nov 5 code.** The Nov 6 fixes (game-length estimate, steel and titanium counted in card prices) go live from the next game.

---

## Game sb2f46badfc1f: 4 players, 15 gens. Eric 176, Katya 148, Host McHostface 146, Girth the Girthy 140

You and Katya against two bots, the first game on the Nov 6 code (8a1e5f2). Amazonis. Colonies Leavitt, Luna, Pallas, Titan, Triton, Venus. Milestones T. Collector, Polar Explorer, Rim Settler, Tropicalist, Gambler, Lobbyist. Awards Space Baron, Venuphile, A. Manufacturer, Thermalist, Industrialist, Botanist.

The bots stopped at 23:45 in gen 9. Their service had been started from my working session, and it closed with that session. It was restarted at 08:29 on the same code, and now runs on its own, so a session ending can't stop it again.

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Eric | 20 | 21 | 24 | 26 | 27 | 30 | 33 | 40 | 47 | 53 | 71 | 88 | 124 | 160 | 176 |
| Katya | 19 | 20 | 24 | 26 | 31 | 39 | 44 | 51 | 55 | 63 | 76 | 93 | 114 | 130 | 148 |
| Host | 23 | 23 | 23 | 23 | 24 | 24 | 34 | 40 | 45 | 63 | 77 | 95 | 105 | 123 | 146 |
| Girth | 21 | 20 | 20 | 20 | 26 | 30 | 36 | 40 | 48 | 57 | 81 | 94 | 105 | 121 | 140 |
| M€ prod Eric | 0 | −1 | 1 | 1 | 1 | 7 | 10 | 10 | 10 | 20 | 36 | 54 | 62 | 65 | 76 |
| M€ prod Katya | 0 | 5 | 7 | 8 | 9 | 10 | 12 | 17 | 22 | 22 | 23 | 28 | 33 | 49 | 54 |
| M€ prod Host | 0 | 0 | 0 | 0 | 0 | 4 | 4 | 6 | 6 | 6 | 7 | 15 | 16 | 30 | 32 |
| M€ prod Girth | 0 | 1 | 3 | 3 | 5 | 3 | 10 | 11 | 12 | 17 | 18 | 28 | 36 | 45 | 49 |

(VP at the end of each generation; M€ production at the start of it. Final M€ production: Eric 79, Katya 59, Girth 57, Host 36.)

This was the closest game in the archive: a 28-point margin, beating the 29 in sb50a869c1965. You were last or tied for last at the end of gens 7, 8, 10, 11 and 12. Katya led from gen 5 until Host tied her in gen 10. The four of you were within 7 points at the end of gen 12. You took the lead in gen 13 and kept it.

| VP from | Eric | Katya | Host | Girth |
|---|---|---|---|---|
| TR | 37 | 42 | 47 | 38 |
| Milestones | 0 | 0 | 5 | 10 |
| Awards | 7 | 2 | 7 | 5 |
| Greenery | 14 | 5 | 9 | 19 |
| City | 39 | 18 | 13 | 14 |
| Moon tiles | 3 | 10 | 19 | 10 |
| Cards | 76 | 71 | 46 | 44 |
| Played / bought / sold | 77 / 34 / 11 | 59 / 30 / 6 | 46 / 27 / 5 | 66 / 28 / 22 |
| Trades | 27 | 11 | 12 | 12 |

### Eric

TerraLabs Research + Nanotech Industries (Merger), Supplier, Floyd. 77 plays, the most at the table.

**What went right**
- **The engine, once it started.** M€ production went 10 → 20 → 36 → 54 in gens 9–12. You played 27 cards in those three generations, including Cartel, Rover Drivers Union, Acquired Company, Community Services, Farming and Martian Media Center.
- **The board in gens 11–14.** You built 9 cities on Mars in three generations: 8 City standard projects plus Cultural Metropolis. Then you surrounded them with 13 greeneries in gens 13–14.
  - That gave 39 VP from cities, your second-best (50 in saaef7b876e15).
  - Your VP went 88 → 124 → 160, from last place to a 30-point lead in two generations.
- **27 trades, the first in gen 2.** The most at the table by more than double.
- **7 award VP without funding an award.** You won Industrialist, which Host funded, and came second in Space Baron.
- **76 VP from cards**, the most at the table.

**What cost you points**
1. **Your slowest start in 13 recorded games.**
   - M€ production was −1 at gen 2 and 1 for gens 3–5. Your previous low at gen 5 was 3.
   - Peroxide Power in gen 1 cost the first step. In gen 3 you put about 32 M€ into Lava Flows and an Asteroid standard project (3 TR) while production sat at 1.
   - At gen 5 Katya had 9 M€ production and Girth 5. Your first income cards came in gen 5 (Sponsors, Natural Preserve, Sister Planet Support).
   - The game ran 15 generations, two more than your usual 4-player game. At the end of gen 13 you led Katya by only 10 (124–114). The last two generations gave you 52 VP, and without them it would have been close.
2. **TerraLabs makes every card a free look, and you bought 34.**
   - With TerraLabs a card costs 1 M€ to buy and sells back for 1 M€, so a card you don't need costs nothing.
   - You were offered about 65 over the game and kept fewer than half. In gens 2–5, with production at 1, more options would have been free.
   - The 10 cards left in your hand at the end cost you only 10 M€. TerraLabs is the one corporation where buying wide is right.
3. **No milestones, for the first time since saaef7b876e15.**
   - Girth took Lobbyist in gen 5 and T. Collector in gen 6. Host took Rim Settler in gen 7, with its third Jovian tag; you had one.
   - You weren't close to any of the three, and all three slots were gone by gen 7.
4. **The awards went without you.** The bots funded all three by gen 11: Industrialist in gen 8, Venuphile in gen 10, Space Baron in gen 11.
   - This is the first game below 15 award VP in 13 games.
   - Botanist would have been yours: you finished with 11 plant production against 1–2 for everyone else. But that production came in gens 12–14, after the last slot was gone.

**Generation by generation**

| Gen | Start M€ | M€ prod | Hand | Bought | Played | What happened |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 5 | 6 | TerraLabs Research + Nanotech Industries (Merger), Supplier, Floyd. Peroxide Power (−1 M€ prod) |
| 2 | 21 | −1 | 6 | 1 | 0 | Colony SP (Luna). First trade |
| 3 | 32 | 1 | 7 | 3 | 2 | Lava Flows (18 M€), Power Plant, Asteroid SP. Sold 3 |
| 4 | 25 | 1 | 6 | 2 | 2 | Staging Station "Behemoth", Hi-Tech Lab (17 M€) |
| 5 | 39 | 1 | 8 | 2 | 5 | Jupiter Floating Station, Natural Preserve, Dirigibles, Sister Planet Support, Sponsors. Girth claims Lobbyist |
| 6 | 41 | 7 | 7 | 4 | 4 | Ice Moon Colony (23 M€), Lightning Harvest, Supermarkets, Industrial Center. Girth claims T. Collector |
| 7 | 35 | 10 | 10 | 2 | 3 | Saturn Surfing, Orbital Reflectors, Syndicate Pirate Raids. Host claims Rim Settler; no milestone slots left |
| 8 | 40 | 10 | 12 | 3 | 4 | Lagrange Observatory, AI Controlled Mine Network, Cryo-Sleep, SF Memorial. Colony SP (Pallas). Host funds Industrialist |
| 9 | 46 | 10 | 14 | 2 | 9 | Cartel, Sub-Crust Measurements, Mercurian Alloys, Sub-zero Salt Fish, Mass Converter, Fuel Factory, Callisto Penal Mines, GHG Import From Venus, Underground Detonators |
| 10 | 61 | 20 | 9 | 2 | 8 | Rover Drivers Union, Acquired Company, Martian Rails, HE3 Refinery, Luna Political Institute, Martian Media Center, Parliament Hall, Convoy From Europa. Air Scrapping SP |
| 11 | 78 | 36 | 7 | 4 | 10 | Community Services, Farming, Livestock, Predators, Casinos, Stanford Torus, Nuclear Zone and 3 more. First city and first greenery. Sold 2 |
| 12 | 107 | 54 | 4 | 3 | 5 | Five City SPs plus Cultural Metropolis. Space Port Colony, Aerial Mappers |
| 13 | 106 | 62 | 6 | 2 | 7 | Two more cities and 8 greeneries (4 SP, 4 from plants). Ecology Research, Noctis Farming, Nitrogen-Rich Asteroid. Sold 6 |
| 14 | 112 | 65 | 3 | 3 | 7 | 5 greeneries. Luna Senate (32 M€), Lake Marineris, Imported Hydrogen, Imported Nutrients, Large Convoy |
| 15 | 125 | 76 | 8 | 1 | 5 | AI Central, Phobos Space Haven, L.T.F. Headquarters, Eos Chasma National Park. 2× Air Scrapping, Lunar Habitat. 10 cards left in hand |

### Katya

Curiosity II + Poseidon (Merger), Early Colonization, Lowell (then Tate). **Your best game: 148 and second place, ahead of both bots.** Your previous best was 114 in sf9935008c881.

**What went right**
- **The steadiest engine at the table.** M€ production 5 at gen 2, 12 at gen 7, 22 at gen 9 and 54 at the end. You started gens 2–5 with more production than anyone.
- **You led the table from gen 5 to gen 9** and were tied for first at gen 10.
- **71 VP from cards**, almost as many as Eric. Stratopolis, Atmo Collectors, Security Fleet and Stratospheric Birds kept adding resources from gen 1 on.
- **You worked the Moon early:** Improved Moon Concrete, a Lunar Mine SP in gen 4, then Mare Nectaris and Mare Serenitatis Mines. That gave 10 VP from Moon tiles.
- **You played what you bought:** 59 plays, nothing sold until the final generation.

**What cost you points**
1. **Gens 10–12, while the bots and Eric sped up.**
   - Your M€ production went 22 → 23 → 28 while Eric went 20 → 54.
   - Your big cards in those generations were Soletta (35 M€, heat production), 16 Psyche (27 M€) and Copernicus Tower (36 M€), which pay slowly. Plain income cards would have done more there.
   - Your hand grew to 15 cards at gen 12.
2. **Cities came late.** Four of your cities came in gens 13–14, and a city in gen 14 has one generation for greeneries to land next to it. You scored 18 VP from cities against Eric's 39. Your greenery VP was 5, the lowest at the table.
3. **No milestones and only 2 award VP.** All three milestone slots went to bots by gen 7. You never funded an award; the third slot was gone in gen 11.
4. **Six cards sold in the final generation**: about 18 M€ of buys that never played.

**Generation by generation**

| Gen | Start M€ | M€ prod | Hand | Bought | Played | What happened |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 6 | 7 | Curiosity II + Poseidon (Merger), Early Colonization, Lowell. Colonies on Luna and Triton. Stratopolis (22 M€), Micro-Mills |
| 2 | 25 | 5 | 4 | 2 | 2 | Tate, Geothermal Power |
| 3 | 33 | 7 | 5 | 2 | 3 | Atmo Collectors, Improved Moon Concrete, Urban Decomposers |
| 4 | 29 | 8 | 4 | 2 | 1 | Lunar Dust Processing Plant. Lunar Mine SP |
| 5 | 40 | 9 | 7 | 3 | 2 | Luna Staging Station, Project Inspection. Colony SP (Titan) |
| 6 | 47 | 10 | 9 | 2 | 5 | Big Asteroid, Mars University, Research, Security Fleet, Dust Seals. Road SP |
| 7 | 43 | 12 | 8 | 1 | 3 | HE3 Production Quotas, Soil Factory, Lunar Exports. Power Plant SP |
| 8 | 53 | 17 | 6 | 3 | 3 | Mare Nectaris Mine, Commercial District, Lunar Steel. First greenery |
| 9 | 56 | 22 | 11 | 2 | 5 | Giant Ice Asteroid (33 M€), Luna Project Office, Ore Processor, Import of Advanced GHG, Technology Demonstration |
| 10 | 60 | 22 | 12 | 2 | 3 | Soletta (35 M€), Mare Serenitatis Mine, House Printing |
| 11 | 73 | 23 | 12 | 4 | 4 | 16 Psyche, Luna Mining Hub, Outdoor Sports, Sulphur-Eating Bacteria. City SP, greenery |
| 12 | 71 | 28 | 15 | 1 | 4 | Copernicus Tower (36 M€), Protected Valley, Urbanized Area, Stratospheric Birds. Aquifer SP |
| 13 | 82 | 33 | 12 | 4 | 7 | Maxwell Base, New Holland, Interplanetary Trade, Atalanta Planitia Lab, Gene Repair, Wave Power, Minority Refuge. City SP |
| 14 | 97 | 49 | 13 | 1 | 6 | Plantation, Refugee Camps, Equatorial Magnetizer, Space Hotels, Industrial Microbes, Solar Power. Two City SPs, Greenery SP |
| 15 | 81 | 54 | 8 | 1 | 4 | Mars Nomads, Freyja Biodomes, Mohole Lake, Corroder Suits. Lunar Habitat, Air Scrapping. Sold 6 |

### The bots this game

- **Both bots beat their previous typical scores.** Host scored 146 and Girth 140; before this game the bots averaged 88 against you. Only Schlit's 160 in s6cb15d9bec99 is higher. This was the first game on the Nov 6 code.
- **Host McHostface** (Nirgal Enterprises, Planetary Alliance, Double Down, Gordon):
  - TR 47, the table's highest. 19 VP from the Moon, with 8 Road standard projects.
  - It claimed Rim Settler and funded two awards, winning Venuphile.
  - **It funded Industrialist in gen 8 while leading, and you won it 11 to 10.** Host's 8 M€ gave you 5 VP and itself 2. The bots fund an award as soon as they lead it, without asking whether the lead will hold.
  - Its M€ production was 0 until gen 6 and 6–7 until gen 11, the same weak engine as before.
- **Girth the Girthy** (Philares, Metals Company, Terraforming Deal, Naomi):
  - It claimed two milestones, Lobbyist and T. Collector, and won Space Baron.
  - 14 Greenery standard projects gave it 19 VP from greeneries, the most at the table.
  - **It sold 22 cards, 7 of them in gen 8.** The sell leak is still there.

---

## Game s147332b27dc: 3 players, 16 gens. Eric 305, Host McHostface 192, CuM Whore 143

You against two bots on the Nov 6 code (8a1e5f2). Amazonis. Colonies Ceres, Io, Pallas, Pluto, Titan. Milestones Capitalist, Smith, V. Electrician, T. Collector, Generalist, Ecologist. Awards Visionary, Industrialist, Contractor, Desert Settler, Benefactor, T. Politician.

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Eric | 26 | 27 | 32 | 33 | 36 | 39 | 49 | 59 | 68 | 82 | 111 | 146 | 157 | 193 | 243 | 305 |
| Host | 29 | 29 | 26 | 27 | 26 | 31 | 33 | 32 | 38 | 40 | 51 | 67 | 97 | 128 | 167 | 192 |
| CuM | 26 | 25 | 26 | 25 | 24 | 25 | 29 | 34 | 37 | 41 | 49 | 66 | 81 | 97 | 123 | 143 |
| M€ prod Eric | 0 | 2 | 4 | 4 | 4 | 12 | 15 | 18 | 18 | 23 | 26 | 34 | 51 | 55 | 66 | 73 |
| M€ prod Host | 0 | −1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 4 | 5 | 5 | 13 | 26 | 27 |
| M€ prod CuM | 0 | −2 | −2 | −2 | −2 | −2 | −2 | 2 | 6 | 8 | 8 | 8 | 12 | 13 | 13 | 16 |

(VP at the end of each generation; M€ production at the start of it. Final M€ production: Eric 86, Host 30, CuM 28.)

**305 is the highest score in the archive**, past 296 in s6e6f70dc063a. You led from gen 3 to the end. The bots had their best game against you so far (192 and 143), but almost all of it came after gen 10.

| VP from | Eric | Host | CuM |
|---|---|---|---|
| TR | 62 | 53 | 44 |
| Milestones | 10 | 5 | 0 |
| Awards | 15 | 4 | 2 |
| Greenery | 29 | 5 | 6 |
| City | 55 | 20 | 15 |
| Moon tiles | 6 | 13 | 14 |
| Cards | 128 | 92 | 62 |
| Played / bought / sold | 122 / 47 / 15 | 65 / 30 / 2 | 61 / 28 / 6 |
| Trades | 23 | 11 | 15 |

### Eric

Factorum + Junk Ventures (Merger), Nobel Prize, Rogers. 122 plays, twice as many as either bot.

**What went right**
- **Your best city game.** 17 cities and 55 city VP, past the 50 in saaef7b876e15.
  - Nine were City standard projects in gens 11–15. The others included Cupola City, Frontier Town, New Holland and Immigrant City.
  - Then you filled in around them: 29 greenery VP, with 13 greeneries from standard projects in gens 14–15 alone.
- **128 VP from cards.** Pets 15, Decomposers 10, Neptunian Power Consultants 10, Luna Train Station 8, Ecological Zone 7, Venusian Animals 7. The microbe and animal cards came down in gens 8–10 and had 6–8 generations to grow.
- **The engine turned in gen 5.**
  - WG Project, Heavy Taxation, Sister Planet Support, Research Colony and Tropical Resort took M€ production from 4 to 12. After that it rose every generation, to 73.
  - You played 10 cards in gen 8 and 10 in gen 10, then 13, 13 and 21 in the last three generations.
- **Two milestones:** V. Electrician in gen 3 and Ecologist in gen 7. That's 10 VP, which ties your best. Host took the third slot (Smith) in gen 6.
- **15 award VP, for the 13th time in 14 games.** You won all three funded awards.
  - CuM paid for one of them. Vitor's free first action funded Contractor in gen 1, and you won it 34 to 20.
- **23 trades**, starting in gen 2, and two per generation from gen 8.

**What cost you points**
1. **Another slow start.** M€ production was 4 from gen 3 through gen 5.
   - In gens 1–4 you mostly played engines that cost money before they paid: Fusion Power (14 M€) and Hackers in gen 1, then Power Supply Consortium, Dusk Laser Mining, GHG Factories, Static Harvesting and Underground Detonators. Your first income cards came in gen 5.
   - This time it cost nothing, because the bots were slower still: Host had 1 M€ production until gen 10.
   - Against a faster table, those three generations are the ones you'd want back. (See "Your early game, recent games" below.)
2. **Gen 13 was a pause.**
   - You started it with 146 M€, played 3 cards, two City SPs and an Asteroid SP, and carried about 79 M€ into gen 14.
   - You'd bought only 2 cards that generation, so the hand was the limit, not the money.
   - In gen 14 you spent it on 3 Greenery SPs, 2 cities, an Aquifer and 13 cards, so little was lost. In a game that ended a generation earlier, that money would have gone unspent.
3. **Small leaks:** Aerial Lenses (tier 20), Hackers and Heavy Taxation are −1 VP each, 3 points between them. Hackers knocked CuM to −2 M€ production for six generations, so it paid for itself.

**Generation by generation**

| Gen | Start M€ | M€ prod | Hand | Bought | Played | What happened |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 3 | 7 | Factorum + Junk Ventures (Merger), Nobel Prize, Rogers. Fusion Power (14 M€), Hackers (CuM −2 M€ prod). Colony SP (Ceres) |
| 2 | 22 | 2 | 4 | 2 | 1 | Protected Valley (first greenery). First trade |
| 3 | 31 | 4 | 6 | 3 | 4 | Power Supply Consortium, Sponsored Mohole, Dusk Laser Mining, GHG Factories. Claimed V. Electrician |
| 4 | 29 | 4 | 7 | 2 | 2 | Static Harvesting, Underground Detonators |
| 5 | 41 | 4 | 7 | 2 | 6 | WG Project, Smelting Plant, Heavy Taxation, Sister Planet Support, Research Colony, Tropical Resort. Colony SP (Pallas) |
| 6 | 40 | 12 | 7 | 4 | 5 | L1 Trade Terminal, Kaguya Tech, Self-replicating Robots, Noctis Farming, Hospitals. Power Plant SP. Host claims Smith |
| 7 | 42 | 15 | 12 | 3 | 5 | Space Elevator, Nuclear Power, Space Port, Arctic Algae, Rad-Suits. Claimed Ecologist |
| 8 | 58 | 18 | 13 | 3 | 10 | Decomposers, Neptunian Power Consultants, Ecological Zone, Frontier Town, Permafrost Extraction, Comet for Venus, Adaptation Technology and 3 more |
| 9 | 60 | 18 | 11 | 3 | 6 | Viral Enhancers, Eos Chasma National Park, Nitrite Reducing Bacteria, Nitrophilic Moss, Cupola City, Vesta Shipyard. Colony SP (Io) |
| 10 | 65 | 23 | 15 | 4 | 10 | Extremophiles, Worms, Soil Studies, Cloud Tourism, Archimedes Hydroponics Station, Titanium Extraction Center and 4 more. 3 greeneries |
| 11 | 72 | 26 | 9 | 4 | 8 | Pets, Luna Mining Hub, Colonial Representation, St. Joseph of Cupertino Mission, Callisto Penal Mines and 3 more. City SP, Colony SP (Titan), colony on Pluto, Air Scrapping |
| 12 | 97 | 34 | 11 | 4 | 8 | Three City SPs plus New Holland. Livestock, Satellites, Public Baths, Imported Nitrogen, Public Celebrations, Banned Delegate, Vote Of No Confidence |
| 13 | 146 | 51 | 10 | 2 | 3 | Topsoil Contract, Martian Media Center, Restricted Area. Two City SPs, Asteroid SP. About 79 M€ carried over |
| 14 | 185 | 55 | 16 | 3 | 13 | Three Greenery SPs, two City SPs, Aquifer, Air Scrapping. Magnetic Field Generators, Beam From A Thorium Asteroid, Robotic Workforce and 10 more. Sold 5 |
| 15 | 148 | 66 | 4 | 3 | 13 | Immigrant City, City SP, five Greenery SPs. Commercial District, Freyja Biodomes, Venus Trade Hub and 10 more. Funded Desert Settler |
| 16 | 137 | 73 | 7 | 2 | 21 | Funded T. Politician. Luna Train Station, Io Sulphur Research, Maxwell Base, Venusian Animals and 17 more. Two Lunar Habitats, Lunar Mine, Road. Sold 10 |

### The bots

Both bots had almost no income for half the game:
- Host's M€ production was −1 to 1 from gen 2 to gen 10.
- CuM was at −2 from gen 2 to gen 7, after your Hackers.
- Over gens 2–9 your tableau went from 7 cards to 40. Host's went from 7 to 13.
- Their VP stayed in the 20s and 30s until gen 9. Host scored 152 of its points in the last six generations, and CuM 102.

What went wrong, from their decision logs:
- **Buying one card a generation while poor.**
  - The buying code capped a bot with under 3 M€ production at one card a generation (two if one added income), and only cheap ones.
  - Host bought one card a generation for eight generations and never found the income cards it needed.
  - You do the opposite: when money is short, you look harder for cards that make it.
- **Buying cards it couldn't play.** Host bought Floating Habs in gen 2 (played gen 9), Stratospheric Birds in gen 4 (gen 12), Moon Tether in gen 6 (gen 11) and Magnetic Shield in gen 7 (never played).
- **Standard projects instead of cards.** With nothing playable, Host built three Lunar Mines and two Power Plants. CuM built four Power Plants in gens 2–5.
- **The opening buy went biggest-first.** Earth Elevator (43 M€) took Host's budget, so it didn't buy Tropical Resort. That card would have turned Polar Industries' heat production into +3 M€ income. You played Tropical Resort in gen 5 as part of your jump to 12.
- **Pharmacy Union was not one of them.** Host chose it through Merger and paid 52 M€ in cash over 16 microbe tags, mostly yours. But its science tags turned those diseases into 13 TR, which is worth more. The only cost was timing: 32 M€ of it went in gens 6–10, when Host had no income.
- **A free award for you.** CuM's Vitor action funded Contractor in gen 1, and you won it.

The bot code being tested now goes after most of these:
- no buying limit when income is low
- a much bigger penalty for cards that are far from playable
- an opening buy that picks the best set it can afford instead of the most expensive card first

---

## Game sc7cb2a2fe17e: 3 players, 17 gens. Slut bot 1 179, Katya 155, Slut bot 2 107

Katya against two bots on the Nov 6 code (8a1e5f2), without Eric. Amazonis. Colonies Callisto, Ceres, Europa, Pallas, Pluto. Milestones Terran, Landshaper, Merchant3, Sponsor, Lobbyist, Hoverlord, One Giant Step. Awards Collector, Innovator, Constructor, Manufacturer, Physicist, Venuphile, Lunar Magnate.

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Katya | 20 | 19 | 21 | 22 | 23 | 23 | 25 | 32 | 37 | 45 | 54 | 59 | 77 | 93 | 113 | 130 | 155 |
| Bot 1 | 20 | 21 | 21 | 18 | 19 | 22 | 24 | 33 | 42 | 50 | 59 | 71 | 70 | 108 | 125 | 151 | 179 |
| Bot 2 | 26 | 26 | 26 | 21 | 20 | 24 | 25 | 29 | 28 | 32 | 37 | 44 | 51 | 66 | 75 | 94 | 107 |
| M€ prod Katya | 0 | 5 | 6 | 7 | 8 | 9 | 14 | 15 | 16 | 17 | 22 | 25 | 48 | 51 | 54 | 59 | 63 |
| M€ prod Bot 1 | 0 | 7 | 7 | 8 | 8 | 8 | 10 | 10 | 10 | 11 | 11 | 18 | 18 | 18 | 43 | 56 | 59 |
| M€ prod Bot 2 | 0 | 0 | 1 | 4 | 4 | 5 | 5 | 7 | 9 | 9 | 11 | 14 | 19 | 23 | 28 | 60 | 64 |

(VP at the end of each generation; M€ production at the start of it. Final M€ production: Katya 69, Bot 1 67, Bot 2 67.)

**The first game in the archive won by a bot.** It's also **your best score**: 155, past 148 in sb2f46badfc1f. You led after gen 13 (77 to 70). Bot 1 then scored 38 in gen 14 and stayed ahead.

| VP from | Katya | Bot 1 | Bot 2 |
|---|---|---|---|
| TR | 42 | 34 | 34 |
| Milestones | 5 | 5 | 5 |
| Awards | 4 | 15 | 2 |
| Greenery | 12 | 17 | 12 |
| City | 20 | 32 | 24 |
| Moon tiles | 7 | 5 | 3 |
| Cards | 65 | 71 | 27 |
| Played / bought / sold | 80 / 43 / 6 | 81 / 41 / 18 | 52 / 33 / 31 |
| Trades | 28 | 21 | 12 |

The 24-point gap came almost entirely from two lines: **awards (−11) and cities (−12)**. You were ahead on TR (+8) and Moon tiles (+2).

### Katya

ThorGate + Playwrights (Merger), Business Empire, Musk. In gen 13, Double Down replayed Merger and added United Nations Mission One as a third corporation.

**What went right**
- **The best engine at the table.** M€ production was higher than both bots' from gen 6 to gen 16, and went 25 → 48 between gens 12 and 13.
- **The third corporation paid.** Double Down + Merger in gen 13 brought United Nations Mission One, which paid 1 M€ per TR step: 31 M€ over the last five generations.
- **28 trades**, the most at the table: from gen 1, and two a generation from gen 5.
- **Playwrights used 11 times.** You replayed Lava Flows, Release of Inert Gases, Import of Advanced GHG, Large Convoy, Convoy From Europa, Hydrogen to Venus, Thorium Rush and others for free.
- **The most TR (42) and 65 card VP.** Pets alone gave 17. Herbivores 7, Neptunian Power Consultants 6.
- **Merchant3 in gen 10.**

**What cost you points**
1. **Cities came last.**
   - You finished with 6 cities and 20 city VP. Bot 1 had 11 cities and 32 city VP.
   - Bot 1 started City standard projects in gen 14 and built 6. Yours came in gens 15–17 (4), when there was less time for greeneries to grow around them.
   - Greenery was 12 to 17 for the same reason: Bot 1's greeneries sat next to its own cities.
   - From gen 13 you had 48–63 M€ production. Two City SPs a generation from gen 13 or 14 would have covered most of the 12-point gap.
2. **The awards went to Bot 1.**
   - Bot 2 funded Physicist (gen 8) and Manufacturer (gen 9). Bot 1 funded Innovator (gen 14). Bot 1 won all three, for 15 VP.
   - **Manufacturer was lost by one point**: steel + heat production 9 against Bot 1's 10. One more step of heat or steel production would have been a 6-point swing: 5 VP for you instead of 2, and 2 for Bot 1 instead of 5.
   - Innovator was 55 to 72, too far to catch late.
   - You funded no award. Nothing you were leading came up, so the fix here is Manufacturer: watch the close ones.
3. **A big hand in the middle game.**
   - You held 12–18 cards in gens 9–13 and played 3–6 a generation, then 13 in gen 13.
   - That's about 50 M€ of cards waiting. Some of them were the plays that later ran your engine, so it's a smaller leak than the other two. But cards bought in gen 9 and played in gen 13 earn nothing for four generations.
4. **The first six generations were quiet.** You played 9 cards in gens 2–6 and your VP sat at 19–23. Income was fine (5–9, the best at the table), but the plays came from gen 7.

**Generation by generation**

| Gen | Start M€ | M€ prod | Hand | Bought | Played | What happened |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 4 | 4 | 6 | ThorGate + Playwrights (Merger), Business Empire, Musk. Neptunian Power Consultants. First trade (Europa) |
| 2 | 26 | 5 | 3 | 2 | 0 | Colony SP (Callisto). Musk action |
| 3 | 29 | 6 | 5 | 2 | 1 | Lava Flows (replayed with Playwrights) |
| 4 | 33 | 7 | 7 | 2 | 2 | ArchaeBacteria, Space Port Colony (colony on Pallas) |
| 5 | 31 | 8 | 7 | 2 | 4 | Aerial Mappers, Pets, Floater Prototypes (twice). Two trades |
| 6 | 30 | 9 | 6 | 3 | 2 | Lunar Exports, Business Network. Bot 2 claims Sponsor |
| 7 | 55 | 14 | 8 | 3 | 4 | Darkside Mining Syndicate, Release of Inert Gases, Protected Growth (twice) |
| 8 | 41 | 15 | 10 | 3 | 4 | Convoy From Europa, Imported GHG, Release of Inert Gases again, Sterling Vents. Bot 2 funds Physicist |
| 9 | 46 | 16 | 12 | 3 | 3 | 16 Psyche (29 M€), Import of Advanced GHG, Technology Demonstration. Bot 2 funds Manufacturer |
| 10 | 44 | 17 | 18 | 2 | 4 | Claimed Merchant3. Lunar Industry Complex, Miranda Resort, Fusion Power, Micro-Mills. Bot 1 claims Landshaper |
| 11 | 56 | 22 | 17 | 2 | 6 | Jet Stream Microscrappers, Bio Printing Facility, Robotic Workforce, Mercurian Alloys, Comet, Tundra Farming |
| 12 | 60 | 25 | 14 | 4 | 5 | Titanium Extraction Center, Kaguya Tech, Interplanetary Trade, Satellites, Technology Demonstration again |
| 13 | 98 | 48 | 18 | 2 | 13 | Double Down + Merger → United Nations Mission One. WG Project, Gene Repair, Herbivores, Mars Nomads, Lunar Security Stations and more. Lunar Mine. Sold 2 |
| 14 | 93 | 51 | 11 | 3 | 8 | Field-Capped City, Wildlife Dome, Sphere Habitats, Earth Elevator, Luna Archives, Luxury Foods, St. Joseph of Cupertino Mission. Bot 1 funds Innovator |
| 15 | 98 | 54 | 11 | 2 | 6 | Two City SPs. Interstellar Colony Ship, Small Animals, Great Dam, Outdoor Sports, Algae. Sold 4 |
| 16 | 112 | 59 | 4 | 3 | 8 | City SP, Air Scrapping. Martian Rails, Farming, Cyberia Systems, Rad-Chem Factory, Red Ships, Insulation, Invention Contest |
| 17 | 133 | 63 | 3 | 1 | 4 | City SP and five Greenery SPs. Parliament Hall, Rad-Suits, Lunar Mine Urbanization. Two trades |

### The bots

- **Bot 1 (Mons Insurance + Tycho Magnetics, Naomi) won with awards and cities.** It took 15 award VP, including two awards Bot 2 paid for, and built 11 cities, 6 of them City SPs in gens 14–16. Its M€ production sat at 8–11 until gen 11 and 18 for gens 12–14, then jumped to 43 and 56 in gens 15–16.
- **Bot 2 sold 31 of the 33 cards it bought**, 8 of them in gen 8, and finished with 27 card VP.
- **The bots converted heat 8 times in gens 14–17, after the temperature was maxed.** Those conversions did nothing and dragged out the end of each generation. Fixed today (c3c53ab): a bot won't convert heat once the temperature is done.

---

## Game s2c191d8ea760: 3 players, 15 gens. Eric 219, Host McHostface 153, CuM Whore 125

You against two bots, the first game on the Nov 8 code (c3c53ab): scaling cards counted, money priced by the hand, and no heat conversions at max temperature. Amazonis. Colonies Enceladus, Europa, Io, Mercury, Miranda. Milestones Economizer, Builder, Specialist, V. Electrician, Hoverlord, V. Spacefarer. Awards Full Moon, Venuphile, Collector, Landlord, Miner, Promoter.

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Eric | 18 | 18 | 19 | 20 | 33 | 42 | 47 | 52 | 57 | 67 | 76 | 92 | 124 | 151 | 219 |
| Host | 19 | 18 | 19 | 21 | 20 | 23 | 27 | 33 | 39 | 47 | 65 | 85 | 103 | 127 | 153 |
| CuM | 19 | 18 | 20 | 21 | 21 | 22 | 26 | 32 | 37 | 49 | 57 | 75 | 86 | 97 | 125 |
| M€ prod Eric | 0 | 3 | 3 | 6 | 9 | 9 | 9 | 14 | 18 | 20 | 45 | 52 | 59 | 75 | 84 |
| M€ prod Host | 0 | 3 | 3 | 5 | 6 | 7 | 9 | 9 | 11 | 16 | 16 | 17 | 22 | 33 | 42 |
| M€ prod CuM | 0 | 7 | 8 | 6 | 6 | 9 | 9 | 9 | 9 | 9 | 20 | 22 | 33 | 39 | 43 |

(VP at the end of each generation; M€ production at the start of it. Final M€ production: Eric 86, Host 45, CuM 44.)

A 66-point margin, against 113 in s147332b27dc. The bots' income at gen 10 was 16 and 9, against 1 and 8 last game. They were level with you or ahead through gen 4. You took the lead in gen 5 with two milestones and never gave it back. You scored 68 points in the last generation.

| VP from | Eric | Host | CuM |
|---|---|---|---|
| TR | 49 | 49 | 46 |
| Milestones | 15 | 0 | 0 |
| Awards | 10 | 4 | 7 |
| Greenery | 10 | 10 | 7 |
| City | 21 | 11 | 17 |
| Moon tiles | 2 | 7 | 7 |
| Cards | 112 | 72 | 41 |
| Played / bought / sold | 103 / 39 / 37 | 67 / 40 / 7 | 45 / 39 / 10 |
| Trades | 26 | 13 | 14 |

### Eric

Aerotech + Playwrights (Merger), Power Generation, Faraday. 103 plays.

**What went right**
- **All three milestones, by gen 6. The first time in 15 recorded games.** V. Electrician and V. Spacefarer in gen 5, Economizer in gen 6: 15 VP, and none left for the bots. That's the milestone habit from the notes below, working.
- **The engine turned in gen 10.** You played 14 cards that generation (Capital, Supermarkets, Galilean Waystation, Standard Technology, Space Port and more), and M€ production went 20 → 45. After that it was 52, 59, 75 and 84.
- **112 VP from cards.** Penguins 11, Rust Eating Bacteria 8, Predators 7, Ecological Zone 6, Io Mining Industries 6.
- **26 trades**, twice as many as either bot, across five colonies.
- **68 VP in the last generation**: five City SPs in gens 14–15, 13 cards, and the final greenery push.

**What cost you points**
1. **Another slow start.**
   - M€ production was 3 in gens 2–3 and 9 from gen 5 to gen 7. Your VP sat at 18–20 for four generations, and both bots were ahead of you at the end of gen 4.
   - Corporate Stronghold (gen 1, −2 VP) and Community Services (gen 3) were the income. Most of gens 2–7 went to colonies and engines: Heliostat Mirror Array, Solar Wind Power, Mining Colony, Toll Station, Ice Moon Colony, Space Port Colony.
   - The engine didn't start until gen 10. Against these bots, which now have 16 M€ production at gen 10, that's the window where a faster start would pay most.
2. **Landlord by three tiles.**
   - CuM funded it in gen 15 and won with 27 tiles. Host had 25 and you 24, so you scored nothing from it.
   - You built five City SPs in gens 14–15. Three more tiles would have tied CuM for first and scored you 5; four would have won it outright. A greenery or two from gen 12 on would have done it.
   - The bots started City SPs in gen 13 (five that generation); yours started in gen 14.
3. **A very big hand.**
   - You held 13–18 cards from gen 8 and 24 at the start of gen 15. You sold 6 in gen 13 and 31 in the last generation, 37 in all. You bought 39 cards over the game.
   - Some of those came free from Faraday and other draws, and dumping dead cards at the end is your rule. But every card bought for 3 M€ and sold for 1 lost 2 M€, and 31 is the most you've sold in one game.

**Generation by generation**

| Gen | Start M€ | M€ prod | Hand | Bought | Played | What happened |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 4 | 6 | Aerotech + Playwrights (Merger), Power Generation, Faraday. Corporate Stronghold. Colony SP (Mercury) |
| 2 | 28 | 3 | 3 | 2 | 2 | Heliostat Mirror Array, Solar Wind Power. First trade |
| 3 | 38 | 3 | 3 | 4 | 2 | Mining Colony (Europa), Community Services |
| 4 | 23 | 6 | 7 | 2 | 2 | Toll Station, Asteroid Mining Consortium |
| 5 | 38 | 9 | 7 | 3 | 1 | Claimed V. Electrician and V. Spacefarer. Ice Moon Colony (Io) |
| 6 | 37 | 9 | 9 | 3 | 2 | Claimed Economizer. Space Port Colony (Mercury), Media Group |
| 7 | 45 | 9 | 10 | 3 | 3 | Martian Survey, Lava Flows (Playwrights), Lunar Exports |
| 8 | 45 | 14 | 13 | 2 | 8 | WG Project, Lunar Industry Complex, Mineral Deposit (twice), Venus Orbital Survey, Sub-Crust Measurements, Microgravity Nutrition, By-Election |
| 9 | 59 | 18 | 14 | 2 | 6 | Rust Eating Bacteria, Urban Decomposers, Venus Governor, Ecological Zone, Interplanetary Colony Ship (Miranda), Event Analysts. First greenery (SP) |
| 10 | 75 | 20 | 13 | 2 | 14 | Capital, Supermarkets, Galilean Waystation, Standard Technology, Space Port, Venus Waystation, Stanford Torus, Conscription (twice) and 5 more. Air Scrapping |
| 11 | 84 | 45 | 11 | 3 | 8 | Predators, The Womb, Security Fleet, Spin-off Department, Lightning Harvest, Venus Trade Hub, Trade Envoys, St. Joseph of Cupertino Mission. Host funds Miner |
| 12 | 95 | 52 | 18 | 3 | 15 | Interplanetary Trade (27 M€), Luna Archives, Orbital Cleanup, Development Center, Cryo-Sleep, Penguins, Refugee Camps, Investment Loan (twice) and 6 more |
| 13 | 123 | 59 | 18 | 2 | 12 | Io Mining Industries (37 M€), Luna Senate, Methane From Titan, Warp Drive, Venus Soils, Lunar Mining and 6 more. Sold 6. Bots start City SPs |
| 14 | 113 | 75 | 13 | 4 | 9 | Four City SPs, Frontier Town. Colonial Representation, Venus Allies, Martian Media Center, Grass, Hospitals and more |
| 15 | 134 | 84 | 24 | 0 | 13 | City SP. Copernicus Tower, AI Central, Asteroid Mining, Anti-Gravity Technology, Terraforming Ganymede and 8 more. Sold 31. Funded Venuphile; CuM funds Landlord |

### The bots

The first game on the new code, and it showed where it was meant to:
- **Income.** Host had 16 M€ production at gen 10 and 45 at the end; CuM 20 at gen 11 and 44 at the end. Last game they had 1 and 8 at gen 10, and 30 and 28 at the end.
- **Score.** Both were at 47–49 VP at the end of gen 10, against 40–41 last game, and level with you through gen 4.
- **Cards.** Host played 67 cards and sold 7; CuM played 45 and sold 10. CuM's Asteroid Deflection System alone scored 21.
- **Heat.** The temperature was maxed from gen 10, and no bot converted heat after gen 8.
- **What they still miss:** no milestones (you took all three by gen 6), and only 72 and 41 card VP against your 112. They started City SPs in gen 13, a generation before you, but finished with 6 and 11 cities against your 10.

---

## Game s7abdf94583b2: 3 players, 14 gens. Eric 237, Host McHostface 115, CuM Whore 93

Bots on c3c53ab (scaling cards, money priced by the hand, no heat at max temperature; poor and dly still off). Amazonis. Colonies Ganymede, Io, Luna, Pluto, Venus. Eric asked for the bots' side only this time.

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Eric | 19 | 19 | 22 | 25 | 26 | 43 | 53 | 57 | 65 | 82 | 101 | 141 | 175 | 237 |
| Host | 19 | 19 | 21 | 23 | 26 | 33 | 33 | 39 | 41 | 55 | 71 | 82 | 93 | 115 |
| CuM | 22 | 21 | 22 | 21 | 25 | 27 | 36 | 37 | 41 | 50 | 58 | 64 | 76 | 93 |
| M€ prod Eric | 0 | 2 | 2 | 1 | 3 | 8 | 9 | 11 | 16 | 21 | 39 | 46 | 55 | 73 |
| M€ prod Host | 0 | 12 | 12 | 10 | 12 | 15 | 15 | 15 | 22 | 28 | 34 | 39 | 45 | 52 |
| M€ prod CuM | 0 | 2 | 5 | 5 | 5 | 5 | 5 | 6 | 7 | 12 | 14 | 22 | 30 | 36 |

| VP from | Eric | Host | CuM |
|---|---|---|---|
| TR | 74 | 35 | 37 |
| Milestones | 10 | 0 | 5 |
| Awards | 12 | 7 | 2 |
| Greenery | 15 | 19 | 9 |
| City | 51 | 24 | 9 |
| Moon tiles | 9 | 1 | 2 |
| Cards | 66 | 29 | 29 |

**Host had the best start at the table and still finished 122 behind.** Teractor + Business Empire + Allied Bank gave it 12 M€ production in gen 2, against 1–3 for Eric until gen 5. Host was level with Eric on VP through gen 5, then fell away.

### What went wrong for the bots

1. **Host played gen 7 at random.**
   - Its first answer in each of seven decisions was rejected by the server. Every submit waits about 5 seconds to be polite, so the runner's "4 seconds, then fall back to a random legal move" rule fired on every retry.
   - The random moves traded, converted heat, sent a delegate, funded Industrialist (which it went on to win) and then **passed with 21 M€ and 14 cards in hand**. Host started gen 8 with 77 M€ unspent.
   - The same thing hit Slut bot 2 for 12 moves in sc7cb2a2fe17e (gens 7–10).
   - **Fixed (094aa70):** retries now go through the bot with the rejected choice banned. Random play is only a last resort after 20 failures or a minute, and every rejection is logged so the cause can be found next time.
2. **Cities in the wrong places.**
   - Over the last three games, Eric's cities scored 3.2, 2.1 and 3.6 VP each. The bots' scored 1.5–2.4.
   - At game end, the bots' cities had 0.7–1.0 oceans next to them, against Eric's 0.2–0.4. In s147332b27dc, Host's cities had 1.7 other cities next to each. Neither oceans nor cities score at the end.
   - The placement code values an adjacent ocean (+2.2, a one-time 2 M€ bonus) almost as much as an adjacent greenery (+2.5–3.5), and an empty land space only +0.5. But an empty land space next to a city usually becomes a greenery worth 1 VP, and an ocean blocks that space for good.
   - Eric does the opposite: he surrounds his cities with his own greeneries, 2.5–3.0 per city in two of the last three games.
3. **TR was given away at the end.** Bot TR was 25 and 24 at gen 10, level with Eric's 27. Eric then gained 47 TR from gen 10 on (his heat production reached 22) and finished at 74, against 35 and 37. The bots don't push the global parameters themselves in the final generations.
4. **Card VP is still half of Eric's:** 29 and 29 against 66 here, 72 and 41 against 112 in s2c191d8ea760, and 92 and 62 against 128 in s147332b27dc. Eric's comes from resource cards started by mid-game (animals, microbes, Immigration Shuttles) that grow for many generations.
5. **Milestones:** in the last two games the bots took one milestone out of six slots. Eric took five.

### Changes going live after the current games
- poor + dly on (fedb115): when income is low, the bot buys more of the cards that pay back fast and avoids cards it can't play yet.
- The runner retry fix (094aa70).

---

## Game s6de8b1304e35: 3 players, 15 gens. Eric 218, CuM Whore 148, Host McHostface 125

You against two bots, the first full game on 594a673: poor + dly on, the retry fix, no delegates in the last generation, and the award-pick fix. Amazonis. Colonies Ceres, Ganymede, Luna, Mercury, Miranda. Milestones Tycoon, Rim Settler, Planner, Specialist, Diversifier, Legend. Awards Industrialist, Estate Dealer, Thermalist, Contractor, Full Moon, Excentric.

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Eric | 20 | 20 | 19 | 26 | 27 | 33 | 36 | 43 | 53 | 74 | 87 | 112 | 154 | 188 | 218 |
| CuM | 23 | 24 | 25 | 33 | 37 | 44 | 47 | 46 | 53 | 69 | 93 | 100 | 110 | 126 | 148 |
| Host | 21 | 20 | 22 | 21 | 20 | 24 | 31 | 32 | 44 | 55 | 68 | 83 | 91 | 109 | 125 |
| M€ prod Eric | 0 | 5 | 5 | 10 | 20 | 20 | 25 | 28 | 26 | 28 | 42 | 59 | 67 | 78 | 88 |
| M€ prod CuM | 0 | 4 | 4 | 7 | 9 | 13 | 16 | 15 | 17 | 23 | 26 | 26 | 29 | 35 | 35 |
| M€ prod Host | 0 | 3 | 6 | 6 | 8 | 9 | 10 | 12 | 13 | 18 | 25 | 32 | 39 | 48 | 54 |

(VP at the end of each generation; M€ production at the start of it. Final M€ production: Eric 88, Host 62, CuM 41.)

A 70-point margin. CuM led on VP from gen 1 to gen 8 and was level with you at the end of gen 9 (53 each). You pulled away from gen 10 and scored 165 points in the last six generations.

| VP from | Eric | CuM | Host |
|---|---|---|---|
| TR | 51 | 43 | 50 |
| Milestones | 5 | 10 | 0 |
| Awards | 9 | 7 | 5 |
| Greenery | 10 | 10 | 21 |
| City | 28 | 12 | 24 |
| Moon tiles | 8 | 9 | 4 |
| Cards | 107 | 57 | 21 |
| Played / bought / sold | 93 / 51 / 5 | 49 / 39 / 11 | 53 / 36 / 8 |
| Trades | 20 | 11 | 19 |

### Eric

Aridor + Helion (Merger), Van Allen, Core Mine and Mine. 93 plays.

**What went right**
- **Your best start in a while.** 5 M€ production in gen 2, 10 in gen 4 (Acquired Company, Interplanetary Trade) and 20 in gen 5, against 8–9 for the bots. That's the fastest since s6cb15d9bec99 (22 at gen 5), and what "Your early game" below asks for.
- **Specialist in gen 4,** claimed the turn you reached 10 M€ production. The other two slots weren't reachable:
  - CuM took Diversifier (8 different tags) in gen 4.
  - It took Planner (16 cards in hand) in gen 6 by buying 3 cards to reach 16, and claimed before your first turn. You had 14 after buying 2 of your 4.
- **Turmoil paid.** You were chairman 7 times (+7 TR). Kelvinists, which pays 1 M€ per heat production, ruled in gens 6, 8, 10, 12 and 14 and paid you 10–19 M€ each time.
- **107 VP from cards**, twice CuM's and five times Host's. Penguins scored 19 VP for 6 M€ (gen 10). Luna Senate and Copernicus Tower scored 8 each, Pride of the Earth Arkship and Stratospheric Birds 7 each, Luna Train Station and Venusian Animals 6 each.
- **Hand discipline.** 51 bought, 5 sold, nothing left in hand. 20 trades.

**What cost you points**
1. **The last-generation Industrialist chase: about 230 M€ for no change in the result.**
   - In gen 15 you used the Kelvinists policy (10 M€ for +1 energy and +1 heat production) **23 times**, and played Power Grid (17 M€) and Biomass Combustors (−1 VP), all for energy production. Industrialist counts steel plus energy, and the energy you hold after the last production phase equals your energy production.
   - You finished at 63, Host at 68. The 23 Kelvinists actions took you from about 40 to 63, and you were second at either number (CuM had 33). Thermalist was already safe on your heat production.
   - Host's count kept rising during gen 15: it started at 50 (42 steel, 8 energy) and gained steel from trades and production. You'd have needed 5 more actions to tie.
   - What the money could have done instead: 8 land spaces were still empty at the end. A Greenery SP (23 M€, payable in heat through Helion) was 1 VP plus 1 for each of your cities next to it, so about 8–15 VP.
   - The rule for next time: before a last-generation award chase, add the opponent's production phase to their number. Then compare the cost with Greenery and City SPs.
2. **Awards: 9 VP, against 15 in most games.**
   - The bots funded first: Host took Industrialist in gen 9, CuM Excentric in gen 10. You funded Thermalist in gen 11 at 20 M€.
   - Thermalist was yours from gen 6, with heat production of 7–10 against the bots' 2–5. Funding it first at 8 M€ would have saved you 12 M€ and made the bots pay 14 and 20 for theirs instead of 8 and 14.
   - Excentric (resources on cards) went to CuM 95 to 68.
3. **107 M€ carried from gen 14 into gen 15.** Oxygen was maxed by gen 14, so a greenery in gen 14 was worth the same as one in gen 15. It also cost nothing to keep the money, so this is only worth noting because gen 15 then went into the chase.

**Who closed the game.** Mars and the Moon were finished during gen 13, so Venus set the length: it sat at 8 from gen 9 to gen 13. You raised it 3 times in gen 13 (Air Scrapping). The bots took it the rest of the way with 9 Air Scrapping projects in gens 14–15, while 60–80 points behind.

**Generation by generation**

| Gen | Start M€ | M€ prod | Hand | Bought | Played | What happened |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 6 | 6 | Aridor + Helion (Merger), Van Allen, Core Mine, Mine. Colony SP |
| 2 | 30 | 5 | 5 | 4 | 1 | Mars Nomads. Chairman |
| 3 | 36 | 5 | 8 | 3 | 4 | Power Plant, Robotic Workforce, SF Memorial, Hackers. Colony SP |
| 4 | 26 | 10 | 8 | 2 | 3 | **Specialist claimed**, Acquired Company, Interplanetary Trade, Underground Detonators. Chairman. CuM claims Diversifier |
| 5 | 50 | 20 | 9 | 3 | 2 | Martian Survey, Atmo Collectors. First trade |
| 6 | 42 | 20 | 14 | 2 | 4 | L1 Trade Terminal, Venus Soils, Sky Docks, Sister Planet Support. Chairman. **CuM claims Planner (last slot)** |
| 7 | 57 | 25 | 12 | 2 | 4 | Water Import From Europa, Titanium Market Monopolists, Air-Scrapping Expedition, Venus Governor. Colony SP |
| 8 | 52 | 28 | 10 | 4 | 7 | Venus Allies, Mohole Area, Nuclear Power, Stratospheric Expedition, Public Plans, Bushes, Space Mirrors. Chairman |
| 9 | 93 | 26 | 13 | 4 | 9 | Public Celebrations, Mining Rights, Restricted Area, Self-replicating Robots and 5 more. First City SP. Host funds Industrialist |
| 10 | 65 | 28 | 9 | 5 | 9 | Penguins, Cloud Tourism, Fusion Power, Research, Quantum Communications and 4 more. City SP, first greenery. Chairman. CuM funds Excentric |
| 11 | 107 | 42 | 11 | 4 | 8 | Beam From A Thorium Asteroid, Venus Orbital Survey, Space Hotels, Miranda Resort, House Printing and 3 more. City SP, colony. **Thermalist funded (20 M€)**. Temperature maxed. Sold 1 |
| 12 | 126 | 59 | 9 | 4 | 7 | Large Convoy, Magnetic Field Generators, Tropical Resort, HE3 Refinery and 3 more. 4 City SPs. Chairman |
| 13 | 129 | 67 | 12 | 3 | 15 | Pride of the Earth Arkship, Interstellar Colony Ship, Maxwell Base, Stratospheric Birds, Luna Train Station, Advanced Ecosystems and 9 more. 3 Air Scrapping, 2 Road Infrastructure. Sold 2 |
| 14 | 145 | 78 | 2 | 3 | 8 | Luna Senate, Venusian Animals, Mohole Lake, Colonial Representation and 4 more. 2 Greenery SPs, 7 delegates. Chairman |
| 15 | 246 | 88 | 2 | 2 | 6 | Copernicus Tower, Power Grid, Atalanta Planitia Lab, Biomass Combustors and 2 more. 23 Kelvinists actions. Sold 2 |

### The bots

- **Income kept improving.** Host finished at 62 M€ production and CuM at 41. Host had 18 at gen 10, CuM 23. CuM led on VP for the first eight generations.
- **CuM's milestones were well played.** It claimed Diversifier in gen 4, then bought 3 cards in gen 6 to reach Planner's 16 and claimed it before you could. That's 10 VP, and you had 14 cards that turn.
- **The award fix held.** Both bot-funded awards were ones the bot was winning: Host's Industrialist (68–63) and CuM's Excentric (95–68).
- **Host sat on steel.** It had 20+ from gen 10, 42 at the start of gen 15 and 59 at the end (118 M€ at a steel value of 2), with 0–5 cards in hand from gen 9. The pile is what won it Industrialist by 5. But steel production with nothing to build is the same mismatch as Guy's titanium in sa8f9ea929164.
- **Card VP is still the gap:** 57 and 21 against your 107. Host's 21 is the lowest on the new code.
- **They ended the game while far behind:** 9 Air Scrapping projects in gens 14–15 finished Venus. Each was 1 TR for 15 M€ to the bot, but a 16th generation would have widened your lead more than it helped either of them.

---

## Game s4647908fc9f7: 3 players, 17 gens. Eric 297, Host McHostface 147, CuM Whore 130

You against two bots on 594a673. Two fixes went live during the game: the reserved-steel payment fix and the trade floor at gen 9 (15:42), and global events in delegate choices at gen 11 (16:48). Amazonis. Colonies Enceladus, Ganymede, Leavitt, Mercury, Venus. Milestones Terran, Landshaper, Merchant, Sponsor, Lobbyist, Hoverlord, Lunarchitect. Awards Collector, Innovator, Constructor, Manufacturer, Physicist, Venuphile, Full Moon.

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Eric | 21 | 26 | 26 | 28 | 28 | 31 | 43 | 54 | 61 | 69 | 84 | 110 | 136 | 158 | 194 | 252 | 297 |
| Host | 23 | 24 | 27 | 30 | 31 | 33 | 36 | 38 | 39 | 46 | 53 | 64 | 75 | 96 | 111 | 124 | 147 |
| CuM | 22 | 21 | 21 | 21 | 23 | 26 | 30 | 31 | 35 | 45 | 51 | 65 | 76 | 92 | 104 | 115 | 130 |
| M€ prod Eric | 0 | 0 | 5 | 7 | 11 | 15 | 15 | 18 | 18 | 19 | 23 | 30 | 49 | 49 | 52 | 77 | 77 |
| M€ prod Host | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 2 | 1 | 5 | 9 | 14 | 18 | 20 | 25 | 25 |
| M€ prod CuM | 0 | 3 | 3 | 3 | 3 | 4 | 3 | 4 | 5 | 7 | 9 | 11 | 18 | 18 | 19 | 20 | 31 |

(VP at the end of each generation; M€ production at the start of it. Final M€ production: Eric 80, CuM 34, Host 27.)

A 150-point margin, your second-largest after s6e6f70dc063a. Host was ahead of you on VP through gen 6 (33 to 31). You passed it in gen 7 with two milestones and never looked back: 139 of your 297 points came in the last three generations.

| VP from | Eric | Host | CuM |
|---|---|---|---|
| TR | 65 | 57 | 38 |
| Milestones | 15 | 0 | 0 |
| Awards | 15 | 6 | 0 |
| Greenery | 23 | 12 | 15 |
| City | 70 | 18 | 7 |
| Moon tiles | 8 | 3 | 1 |
| Cards | 101 | 51 | 69 |
| Played / bought / sold | 103 / 60 / 12 | 62 / 37 / 11 | 50 / 36 / 8 |
| Trades | 20 | 19 | 18 |
| Delegates sent | 44 | 27 | 26 |
| Chairman | 10 times | 3 | 1 |
| Card actions in gen 17 | 27 | 11 | 7 |

### Eric

Kuiper Cooperative + PhoboLog (Merger), Oscar, Power Generation. 103 plays.

**What went right**

- **All three milestones, 15 VP for 24 M€, by gen 8.** Terran and Hoverlord in gen 7, Sponsor in gen 8. This is the leak from the last 16 games closed: the bots never qualified for a single one. It is also the turn the game flipped. You went from 31 to 54 VP in two generations.
- **70 points from cities,** against 37 in sf9935008c881 and 28 last game. 16 city tiles on Mars at 4.4 VP each. The order is what made it work:
  - Ten cities went down in gens 9–12 (Research Outpost, Underground City, Cultural Metropolis, New Holland, Space Port and four City SPs), while land was open and each one raised M€ production.
  - Five more in gen 15 (four City SPs and Urbanized Area), into the gaps.
  - Then 20 of your 24 greeneries in gens 14–17, placed between cities so each scored for two or three of them. Gen 17 alone was four Greenery SPs plus your plant conversions.
- **Turmoil was a second income.** You sent 44 delegates (Luna Political Institute gave a free one every generation from gen 7) and were chairman in 10 of 16 turmoil phases: 10 TR. The ruling party paid you about 135 M€ over the game (Unity 13, 16 and 19; Mars First 22; Greens 16). Your influence turned every event your way:
  - War on Earth (gen 9): you lost 0 TR, each bot lost 3.
  - Corrosive Rain, Mud Slides, Microgravity: the bots paid 10, 12 and 3 M€; you paid nothing.
  - Spin-Off Products +10 M€, Homeworld Support +18, Asteroid Mining +9 titanium.
- **Kuiper Cooperative paid for six standard projects.** Four Asteroids and two Aquifers bought with asteroid resources: 6 TR for no M€.
- **101 VP from cards, most of it from actions.** Jovian Lanterns 16, Predators 8, Stratopolis 8, Birds 7, Fish 6, Space Port Colony 6, Small Animals 5, Sub-zero Salt Fish 5. You were using 8 card actions a generation by gen 8 and 27 by gen 17. Predators also ate an animal from CuM's Livestock or Ecological Zone every generation from gen 11.
- **Awards: 15 VP, funded late and safe.** Constructor in gen 12, Innovator in gen 14, Physicist in gen 15. You led each by a wide margin (Innovator 98 to 57, Constructor 24 to 9, Physicist 37 to 22). The bots funded nothing.
- **Card flow.** You bought 60 cards, 2–5 every generation, and held 6–12 in hand through gens 4–12 while the engine caught up. Inventors' Guild, Olympus Conference and Leavitt trades kept it fed.

**What cost you points**

1. **A slow first six generations.** M€ production was 5 at gen 3, 11 at gen 5 and 15 at gen 7, and your VP went 21 → 31 in six generations. Neither corporation gives income, and gens 2–3 went to Stratospheric Expedition, Orbital Reflectors [35], Satellites, Supported Research and Corroder Suits. It did not matter here because both bots were slower still (Host had no M€ production at all until gen 8). Against a table that builds income, 15 at gen 7 is the range where your margins shrink.
2. **Global Dust Storm took 10 heat in gen 6.** Eight of it would have been a temperature step and a TR before the event resolved. It is the one event all game that hit you.
3. **Income sat flat from gen 6 to gen 10** (15, 15, 18, 18, 19) and then jumped to 30, 49 and 77. The jump came from cities, Interplanetary Trade, Space Port and Miranda Resort. Two of the City SPs from gen 15 would have paid for themselves several times over in gen 9 or 10, when you were starting each generation with 50–60 M€.
4. **12 cards sold**, five of them in gen 14. Small, but more than your usual.

**Who closed the game.** Temperature, oxygen and oceans were all at maximum by the start of gen 14. Venus sat at 8 from gen 7 to gen 12. The bots pushed it with Air Scrapping in gens 14–16 while 60–130 points behind. You finished the Moon yourself in gen 17 with two Road Infrastructure projects, the right call at +150.

**Generation by generation**

| Gen | Start M€ | M€ prod | Hand | Bought | Played | What happened |
|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 3 | 5 | Kuiper Cooperative + PhoboLog (Merger), Oscar, Power Generation. 2 delegates to Reds. Chairman |
| 2 | 20 | 0 | 3 | 2 | 3 | Stratospheric Expedition, Orbital Reflectors, Satellites. First trade (Leavitt). Sold 2. Election pays 2 TR. Chairman |
| 3 | 29 | 5 | 3 | 2 | 2 | Supported Research, Corroder Suits. Asteroid SP paid in asteroids |
| 4 | 40 | 7 | 6 | 2 | 3 | Earth Embassy, Sky Docks, Cartel. Oscar's action. Chairman |
| 5 | 55 | 11 | 6 | 3 | 5 | Cutting Edge Technology, Stratopolis, Homeostasis Bureau, Potatoes, Envoys From Venus |
| 6 | 45 | 15 | 4 | 5 | 2 | Colonial Representation, Inventors' Guild. Colony on Venus. Aquifer SP in asteroids. **Dust Storm takes 10 heat**. Chairman |
| 7 | 48 | 15 | 9 | 3 | 5 | **Terran and Hoverlord claimed**. Moon Tether, Air Raid, Acquired Company, Titan Shuttles, Luna Political Institute. Chairman |
| 8 | 47 | 18 | 12 | 4 | 6 | **Sponsor claimed**. Jovian Lanterns, Small Animals, Sub-zero Salt Fish, SF Memorial, Adaptation Technology, Corona Extractor. Asteroid SP in asteroids |
| 9 | 52 | 18 | 11 | 4 | 7 | First cities: Research Outpost, Underground City. Noctis Farming, Deuterium Export, Asteroid Rights and 2 more. War on Earth costs you nothing. Chairman |
| 10 | 62 | 19 | 8 | 4 | 6 | Cultural Metropolis, City SP, Advanced Alloys, Mining Colony, Venus Trade Hub, Olympus Conference. Colony on Ganymede. Chairman |
| 11 | 69 | 23 | 7 | 4 | 4 | New Holland, 2 City SPs, Predators, Trade Envoys, Asteroid Mining Consortium. Aquifer and Asteroid SPs in asteroids. First greenery |
| 12 | 87 | 30 | 8 | 4 | 9 | Space Port Colony, Space Port, Maxwell Base, Interplanetary Trade, Kaguya Tech and 4 more. City SP, Greenery SP. **Constructor funded**. Chairman |
| 13 | 100 | 49 | 7 | 5 | 12 | 3 Colony SPs (Mercury, Enceladus, Leavitt). Fish, Terraforming Ganymede, Artificial Lake, Geodesic Tents, Bactoviral Research and 7 more. +4 TR in one turn. Chairman |
| 14 | 122 | 49 | 7 | 5 | 11 | Birds, Mohole Lake, Magnetic Field Generators, Extremophiles, Heavy Taxation and 6 more. **Innovator funded**. Sold 5 |
| 15 | 144 | 52 | 3 | 4 | 9 | **4 City SPs**. Miranda Resort, Urbanized Area, Titanium Market Monopolists, Sub-Crust Measurements and 5 more. **Physicist funded**. 7 delegates. Chairman |
| 16 | 141 | 77 | 1 | 4 | 6 | Warp Drive, Titan Air-scrapping, Wildlife Dome, Molecular Printing, Cryo-Sleep, Shipment to Earth. +58 VP |
| 17 | 159 | 77 | 0 | 2 | 8 | 4 Greenery SPs, plant conversions, 2 Road Infrastructure SPs to finish the Moon. Venusian Plants, Physics Complex, HE3 Refinery and 5 more. 27 card actions |

### The bots this game

- **No income for half the game.** Host's M€ production was 0 from gen 1 to gen 7 and 9 at gen 12. CuM's was 3–5 through gen 9. Both knew the game was long (they read 18 generations left at gen 1 and it ran 17), so this was not a pace error. They bought TR, energy and Moon tiles instead of money: Host played Big Asteroid, Great Aquifer, Nuclear Zone and Giant Space Mirror in gens 2–5, with two Lunar Mine projects, and reached TR 33 by gen 7 with nothing behind it.
- **No milestones, and never close.** The journal shows a milestone was never even offered to either bot. You took all three by gen 8. The bots claim when they qualify, but nothing makes them work toward one.
- **Global events cost them about 80 M€ and 6 TR.** Host lost 44 M€ (Dust Storm, Corrosive Rain, Mud Slides, Microgravity, Red Influence) and CuM 36, and each lost 3 TR to War on Earth in gen 9. You lost 10 heat and 15 M€ all game. The fix for this went live in gen 11; the losses after that were Microgravity (3 M€ each) and Red Influence (15 each, which influence cannot reduce).
- **Politics as income is missing.** You were chairman 10 times to their 4, and the ruling party paid you about 135 M€. The bots send one delegate most generations and do not build toward a party that pays them.
- **CuM bought what it could not play.** It kept 6 of 10 opening cards with Point Luna, sold 2 the same generation, and then held 8–12 cards from gen 2 to gen 10 on 3–5 M€ production. Its cards were good when they arrived (Ants 16 VP, Pets 14, Refugee Camps 11), but it finished with TR 38, the lowest by 19.
- **Host built energy it could not use.** Energy production was 7 by gen 6 and 14 at gen 14, with Tycho Magnetics as the only sink.
- **Cities came late and scored little.** Host placed 4 of its 5 city tiles in gens 14–15 and scored 18 city VP; CuM placed 2 and scored 7. You had ten down by gen 12.
- **The payment bug hit 33 times** before the fix (reserved steel or titanium spent on the card that reserves it). One of those led to Host's Venus trade in gen 9: 3 titanium for nothing, and a floater to your colony. After the fix at 15:42 there were no more rejections.
- **Plant removal is still thrown away.** The bots skip "remove plants" almost every time because the option is priced as their own loss. Fixed behind the `tgt` knob, benched, not yet live.

**What the bots should take from this game, in order**

1. **Work toward milestones.** Pick the one or two reachable ones in the first three generations and value cards and actions that move toward them. 15 VP for 24 M€ decided gens 7–8.
2. **Cities in the middle, greeneries at the end.** Ten cities by gen 12 with open land around them, then greeneries placed to touch two or three cities each. The earlier city experiments failed because they changed the price of one tile; this is a plan across both tile types.
3. **Money production before TR in the first five generations** of a long game. Host is the fourth bot in recent games to sit near zero M€ production past gen 6.
4. **Turmoil as an engine:** aim for chairman every generation and for the party whose bonus pays this tableau, not only for influence against the next event.
5. **Card actions that score.** Animals and floaters played by gen 8–11 are worth 5–16 VP each by the end; the bots play them late or not at all.
6. **Do not buy cards without the income to play them** (CuM's hand of 10 on 3 M€ production).

---

## Game s2ade4eb8c2d5: 4 players, 14 gens. Eric 258, Host McHostface 111, Helper 72, CuM Whore 68

You against three bots on 8e47a2d. gev, tradefloor and tgt were live, and the Collusion fix went in during gen 13 after Host got stuck. Amazonis, with Turmoil, Moon, Venus, Colonies and Underworld.

| Gen | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Eric | 19 | 20 | 20 | 26 | 27 | 37 | 42 | 49 | 67 | 81 | 124 | 143 | 194 | 258 |
| Host | 20 | 19 | 22 | 20 | 21 | 27 | 31 | 34 | 40 | 44 | 59 | 81 | 94 | 111 |
| Helper | 25 | 25 | 25 | 24 | 23 | 24 | 26 | 25 | 27 | 31 | 40 | 48 | 63 | 72 |
| CuM | 22 | 21 | 20 | 19 | 19 | 19 | 19 | 25 | 30 | 33 | 40 | 47 | 57 | 68 |
| M€ prod Eric | 0 | 2 | 4 | 6 | 11 | 10 | 10 | 13 | 23 | 35 | 57 | 65 | 78 | 101 |
| M€ prod Host | 0 | 6 | 6 | 7 | 13 | 18 | 18 | 18 | 19 | 19 | 20 | 22 | 23 | 24 |
| M€ prod Helper | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 1 | 6 | 6 | 8 | 8 | 8 | 12 |
| M€ prod CuM | 0 | 4 | 5 | 5 | 5 | 5 | 5 | 5 | 8 | 12 | 12 | 12 | 11 | 12 |

(VP at the end of each generation; M€ production at the start of it. Final M€ production: Eric 133, Host 26, Helper 13, CuM 12.)

A 147-point margin over second place. At the start of gen 6, Host had more income than you (18 against 10), and the game was even on VP until gen 5. From gen 8 your income went 13 → 23 → 35 → 57 → 101, while Host's never moved past 24. You scored 191 of your 258 points in the last six generations.

| VP from | Eric | Host | Helper | CuM |
|---|---|---|---|---|
| TR | 48 | 50 | 28 | 40 |
| Milestones | 10 | 5 | 0 | 0 |
| Awards | 10 | 7 | 2 | 2 |
| Greenery | 17 | 16 | 4 | 5 |
| City | 48 | 11 | 3 | 8 |
| Moon tiles | 15 | 8 | 3 | 0 |
| Cards | 110 | 14 | 32 | 13 |
| Played / bought / sold | 139 / 34 / 21 | 60 / 33 / 12 | 38 / 22 / 26 | 32 / 25 / 17 |
| Trades | 18 | 12 | 12 | 7 |
| Chairman | 6 times | 2 | 2 | 3 |
| Card actions in gen 14 | 39 | 18 | 9 | 7 |

### Eric

Factorum + Tycho Magnetics (Merger), Faraday, Main Belt Asteroids. 139 plays from only 34 bought cards: Factorum, Martian Media Center, Excavate rewards, Research & Development Hub, Olympus Conference and Inventors' Guild drew the rest.

**What went right**

- **Card draw instead of card buying.** You bought 34 cards (2–4 a generation) but played 139. Everything past the first eight generations came from draw engines. In gen 13 alone you played 39 cards.
- **Underworld as income.** You used Excavate from gen 3 and claimed steel, plant production, cards and TR from the tokens. The two Corruption rewards fed Racketeering, Undermoon Drug Lords and Cartel-style crime cards that the bots never touched.
- **Two milestones, by gen 6.** Lobbyist in gen 4 (with three Unity actions the same turn) and Sponsor in gen 6. Host took Terran in gen 6.
- **Awards, funded at the right time.** Physicist and Constructor in gen 11, when nobody could catch you. 10 VP.
- **Cities: 48 VP, 16 cities.** Noctis City in gen 7, Field-Capped City in gen 9, then Immigrant City, Underground City, Lava Tube Settlement and Capital. In gen 14 there were 7 City SPs and Thorium Rush, followed by greeneries in the gaps.
- **110 VP from cards**, eight times the bots' average. Penguins, Saturn Surfing, Livestock, Sub-zero Salt Fish, Regolith Eaters, Floyd Continuum and Martian Zoo all came down in gens 10–13 and were used every generation after.

**What cost you points**

1. **A slow first seven generations again.** M€ production was 4 at gen 3 and 10 at gen 7, below Host's 18. Gens 2–4 went to Martian Media Center, Tunneling Subcontractor, Labor Trafficking, Mining Rights, Medical Lab and a Pallas colony. Those were good engine pieces, but the income only arrived from gen 9 (Hospitals, Titanium Market Monopolists, Cartel, Research Colony). Against a table that keeps building, 10 at gen 7 is too low.
2. **21 cards sold, 14 of them in gen 14.** That's the cost of drawing so much. It was harmless here.
3. **Host took Terran in gen 6.** You had Earth tags from Martian Media Center, Earth Catapult and Pride of the Earth Arkship. That slot was close.

**Generation by generation**

| Gen | M€ prod | Bought | Played | What happened |
|---|---|---|---|---|
| 1 | 0 | – | 5 | Factorum + Tycho Magnetics (Merger), Faraday, Main Belt Asteroids. Colony SP on Luna |
| 2 | 2 | 1 | 4 | Martian Media Center, Tunneling Subcontractor, Labor Trafficking, Tardigrades. Corruption claimed. Collusion |
| 3 | 4 | 2 | 3 | Mining Rights, Medical Lab, Mercurian Alloys. First Excavate (steel production) |
| 4 | 6 | 2 | 1 | Colony on Pallas. **Lobbyist claimed** after three Unity actions. Immigration Shuttles |
| 5 | 11 | 2 | 3 | Carbon Nanosystems, Mining Colony (Europa), Great Escarpment Consortium |
| 6 | 10 | 3 | 4 | Lunar Mine SP, SF Memorial, Methane From Titan, Hired Raiders, GMO Contract. **Sponsor claimed** |
| 7 | 10 | 1 | 4 | Earth Catapult, WG Project, Great Aquifer (2 oceans), Noctis City |
| 8 | 13 | 3 | 7 | Sky Docks, Hypersensitive Silicon Chip Factory, Space Hotels, Orbital Cleanup, Subterranean Sea, Voltaic Metallurgy. Colony on Enceladus |
| 9 | 23 | 2 | 15 | First greenery. Cutting Edge Technology, R&D Hub, Pride of the Earth Arkship, Cartel, Research Colony, Hospitals, Field-Capped City, Stanford Torus and 7 more |
| 10 | 35 | 3 | 11 | Immigrant City, Titanium Market Monopolists, Toll Station, Penguins, Red Ships. 2 Aquifer SPs, colony on Pluto |
| 11 | 57 | 3 | 12 | Underground City, Lava Tube Settlement. **Physicist and Constructor funded**. Extractor Balloons, Neutrinograph, Mining Area. 4 greeneries |
| 12 | 65 | 4 | 15 | Lunar Industry Complex, Star Vegas, 2 Lunar Habitat SPs, colony on Ganymede. Sold 6 |
| 13 | 78 | 4 | 39 | Capital, Ecological Zone, Restricted Area, Io Sulphur Research, Saturn Surfing, Livestock, Martian Zoo, Regolith Eaters and 31 more. 31 card actions |
| 14 | 101 | 3 | 16 | **Thorium Rush plus 7 City SPs**, 3 Greenery SPs, 7 plant greeneries, Lunar Habitat, Luna Mining Hub. Sold 14. 39 card actions |

### The bots this game

- **Host built income early, then stopped.** It had 18 M€ production at gen 6, ahead of you, and took Terran in gen 6. From gen 7 it played Venus Allies (30 M€), Venus Soils, Dirigibles, Nitrophilic Moss, Vermin and other action and Venus cards. Its income went 18 → 24 over the last eight generations, and it scored 14 VP from cards. Its 17–19 card actions per generation from gen 11 were mostly resource-adding with little VP behind them.
- **Helper spent gen 1 on three Power Plant SPs** (33 M€ with Philares). Its M€ production was 0–1 for the first eight generations. Then it sold 26 cards, more than the 22 it bought, which is the clearest case yet of buying cards it could not play.
- **CuM starved.** With Luna Trade Federation, its M€ production sat at 5 from gen 3 to gen 8. It played 0–3 cards a generation through gen 11, while it kept Psychrophiles and Search for Life Underground ticking. Its VP was flat at 19 for gens 4–7.
- **Trading held up.** Host and Helper traded 12 times each and CuM 7, against your 18. With tradefloor live, no empty trades showed up.
- **Global events still cost them.** Host lost 29 resource units to events, CuM 22 and Helper 20, against your 9. Solarnet Shutdown took 12 M€ each from Host and CuM, and Dust Storm took 8 M€ and 9 heat from Helper. gev values influence, but a delegate never paid for itself in those spots.
- **Host got stuck in gen 13** on a Collusion prompt that asked for 2 delegates in a party with 1 neutral. The fix (849c091) went live, and it played out the game.
- **Cities came late again.** Host and Helper placed their only City SPs in gen 14. Host scored 11 city VP, against your 48.

**What the bots should take from this game, in order**

1. **Keep building income after gen 6.** Host had the best start at the table and threw it away on actions that don't pay. The fin/time-value code prices money in the last generation only, so it should also stop overpaying for action cards with gens 7–10 left.
2. **Draw, don't buy.** Factorum, R&D Hub, Inventors' Guild, Olympus Conference and Excavate card rewards fed 105 plays. The bots buy 2–3 cards a generation and sell a third of them.
3. **No standard-project energy in gen 1** (Helper's three Power Plants). That's 33 M€ in the generation where money is worth the most.
4. **Use Underworld.** Excavate gave you steel, plant production, cards and TR. Host claimed tokens too, but the other two bots barely used it.
5. **Cities from gens 7–10, not 14.** This is the same lesson as s4647908fc9f7.

---

## Your early game, recent games

| Game | M€ prod at gen 3 | at gen 5 | at gen 7 | Cards played gens 2–3 | Margin |
|---|---|---|---|---|---|
| s6e6f70dc063a | 4 | 20 | 36 | 5 | 203 |
| sa8f9ea929164 | 0 | 4 | 7 | 3 | 51 |
| sb50a869c1965 | 4 | 9 | 32 | 0 | 29 |
| s633e9db25908 | 3 | 7 | 14 | 4 | 96 |
| saaef7b876e15 | 0 | 3 | 8 | 5 | 76 |
| s6cb15d9bec99 | 9 | 22 | 27 | 6 | 58 |
| sb2f46badfc1f | 1 | 1 | 10 | 2 | 28 |
| s147332b27dc | 4 | 4 | 15 | 5 | 113 |
| s2c191d8ea760 | 3 | 9 | 9 | 4 | 66 |
| s6de8b1304e35 | 5 | 20 | 25 | 5 | 70 |
| s4647908fc9f7 | 5 | 11 | 15 | 5 | 150 |
| s2ade4eb8c2d5 | 4 | 11 | 10 | 7 | 147 |

In s6e6f70dc063a, Tharsis cities plus Immigrant City gave you +2 M€ production per city from gen 3. In the four games since, your corporations gave little or no income. You played what you had (slow engines, energy, colonies), and the bots kept pace until gen 8–9. You still won all four, but by 51, 29, 96 and 76 instead of 203. In s6cb15d9bec99 you went for plain income cards in gens 2–4 and had 22 M€ production at gen 5, your best start since s6e6f70dc063a. s6de8b1304e35 was close behind: 20 at gen 5 from Acquired Company and Interplanetary Trade in gen 4.

s4647908fc9f7 was a slow one again (5, 11, 15): Kuiper Cooperative and PhoboLog give no income, and it only went unpunished because both bots were slower.

**What to try:** in gens 1–3, rank cards by M€ production first, even plain ones like Acquired Company, Medical Lab or a city. A +2 M€ card in gen 2 pays 2 M€ about 11 times. Engines that need money each generation, such as Neptunian Power Consultants or paid trades, come after income, not before.

---

## How Eric plays: 18 recorded games

You won all 18, by 28 to 203 points. The same strengths and the same leak show up in every game.

| Game | Players, gens | You | 2nd | Milestone VP | Award VP | M€ prod at end | Played / bought / sold | Trades (first) | First greenery |
|---|---|---|---|---|---|---|---|---|---|
| s8b15e9776bbb | 3p, 16 | 247 | 118 | 10 (Merchant3, Sponsor) | 15 | 169 | 121 / 57 / 5 | 28 (gen 3) | gen 7 |
| ga53f06603645 | 4p, 13 | 149 | 107 | 5 (Merchant3) | 15 | 84 | 83 / 50 / 1 | 12 (gen 2) | gen 13 |
| s7d3e348c5454 | 4p, 13 | 154 | 111 | 0 | 15 | 91 | 68 / 39 / 5 | 18 (gen 2) | gen 7 |
| s8afb08a16ee3 | 4p, 12 | 129 | 87 | 5 (Terran) | 15 | 56 | 64 / 56 / 1 | 8 (gen 4) | gen 10 |
| sf9935008c881 | 3p, 14 | 218 | 114 | 5 (Sponsor) | 15 | 93 | 104 / 52 / 11 | 10 (gen 6) | gen 8 |
| se176fbeb9241 | 4p, 11 | 114 | 70 | 5 (Terran) | 15 | 74 | 70 / 42 / 11 | 10 (gen 3) | gen 9 |
| s6e6f70dc063a | 3p, 14 | 296 | 93 | 0 | 15 | 145 | 110 / 53 / 1 | 13 (gen 7) | gen 11 |
| sa8f9ea929164 | 3p, 13 | 174 | 123 | 5 (Sponsor) | 15 | 68 | 70 / 35 / 5 | 15 (gen 2) | gen 12 |
| sb50a869c1965 | 4p, 13 | 122 | 93 | 10 (Terran, Sponsor) | 15 | 91 | 61 / 37 / 0 | 12 (gen 4) | gen 11 |
| s633e9db25908 | 3p, 13 | 197 | 101 | 5 (Lobbyist) | 15 | 121 | 89 / 40 / 13 | 9 (gen 6) | gen 9 |
| saaef7b876e15 | 3p, 14 | 212 | 136 | 0 | 15 | 100 | 93 / 43 / 0 | 15 (gen 2) | gen 8 |
| s6cb15d9bec99 | 4p, 13 | 218 | 160 | 5 (Terran) | 15 | 83 | 82 / 35 / 7 | 20 (gen 2) | gen 5 |
| sb2f46badfc1f | 4p, 15 | 176 | 148 | 0 | 7 | 79 | 77 / 34 / 11 | 27 (gen 2) | gen 11 |
| s147332b27dc | 3p, 16 | 305 | 192 | 10 (V. Electrician, Ecologist) | 15 | 86 | 122 / 47 / 15 | 23 (gen 2) | gen 2 |
| s2c191d8ea760 | 3p, 15 | 219 | 153 | 15 (V. Electrician, V. Spacefarer, Economizer) | 10 | 86 | 103 / 39 / 37 | 26 (gen 2) | gen 9 |
| s6de8b1304e35 | 3p, 15 | 218 | 148 | 5 (Specialist) | 9 | 88 | 93 / 51 / 5 | 20 (gen 5) | gen 10 |
| s4647908fc9f7 | 3p, 17 | 297 | 147 | 15 (Terran, Hoverlord, Sponsor) | 15 | 80 | 103 / 60 / 12 | 20 (gen 2) | gen 11 |
| s2ade4eb8c2d5 | 4p, 14 | 258 | 111 | 10 (Lobbyist, Sponsor) | 10 | 133 | 139 / 34 / 21 | 18 (gen 1) | gen 9 |

("Played" includes corporations, preludes and CEOs.)

**Strengths, every game**
- **Awards: 15 VP in 14 of 17 games.** You fund them once nobody can catch you, and nobody has. In sa8f9ea929164 Guy funded two of them for you (a bot bug, now fixed). In sb2f46badfc1f the bots funded all three by gen 11, and you still scored 7 (first in Industrialist, second in Space Baron). In s6de8b1304e35 the bots funded first again (gens 9 and 10) and you scored 9; Thermalist was yours from gen 6 and could have gone in first at 8 M€.
- **Engine first.** In s6e6f70dc063a your VP went 20 → 24 over the first six generations while M€ production went 2 → 36, then you scored 272 points in the last eight. When the engine starts late, the margin shrinks: in sa8f9ea929164 you had no M€ production until gen 4, 9 by gen 8, and won by 51.
- **You play what you buy.** Nine of the seventeen games ended with 5 or fewer cards sold. In s6e6f70dc063a: 53 bought, 1 sold, 1 left in hand.

**The leak: milestones.**
- There were 45 milestone slots across these games. You claimed 15 (75 VP); the bots and Katya claimed the other 30. In s4647908fc9f7 you took all three by gen 8 (Terran, Hoverlord, Sponsor), the habit below working. Three games in a row went better (4 of 9 slots, each claimed the turn you qualified), then in saaef7b876e15 Hoebag took all three by gen 7. In s6cb15d9bec99 you took Terran in gen 3 and the other two were gone by gen 6. In sb2f46badfc1f the bots had all three by gen 7, and you weren't close to any.
- **Landshaper went to someone else in 5 of 12 games.** It needs a greenery, and your first greenery usually comes late: gen 9 typically, gen 13 at the latest (gen 5 in s6cb15d9bec99, after the slots were nearly gone). In s6e6f70dc063a and in se176fbeb9241 you had the city and the special tile by gen 2, and the greenery was the only missing piece.
- **Sponsor went to someone else in 3 games.** In s6e6f70dc063a it was play order: you had the third qualifying card in hand and played two other cards first. In sa8f9ea929164 you played the qualifying card first and claimed it in gen 5, which is the habit below working.
- The slots are usually gone by gen 7–8, and the bots claim the moment they qualify.

**The newer leak: slow starts.** In four games in a row your M€ production was 3–9 at gen 5, against 20 in s6e6f70dc063a, and the bots kept pace until gen 8–10. s6cb15d9bec99 broke the run (22 at gen 5), and so did s6de8b1304e35 (20). sb2f46badfc1f was the slowest yet (1 at gen 5): you were last on VP at the end of gen 12 and won only because the game ran 15 generations. See "Your early game, recent games" above.

**One habit that covers most of it:** at the start of each generation from gen 2, check each open milestone. If one cheap action finishes it (a Greenery SP, or playing the qualifying card first), do that action and claim in the same turn, ahead of engine plays. A milestone is 5 VP for 8 M€ and takes 5 from someone else. Your engine plays still win the game; this just stops giving away 10–20 points a game.

---

## Both of you
- **Count the milestone race from gen 3.** In all four games a bot took a milestone you were close to:
  - game 1: Lobbyist
  - game 2: Sponsor and Landshaper
  - game 3: Merchant3 and Lobbyist
  - game 4: Landshaper (Katya one greenery short for five gens) and the last slot while Eric was one card short of Sponsor
  
  All slots have been gone by gen 7–8 every time. The bots claim milestones the moment they qualify.
- **Fund the award you're winning early.** In game 3 (Manufacturer) and game 4 (Constructor), Katya led an award for most of the game and nobody funded it. The first award costs 8 M€. Before gen 10, nobody had funded anything.
- **Count production phases left before buying production.** In a 4-player Amazonis game that ends around gen 12–13:
  - gen 4 production pays ~8 times
  - gen 8 production pays ~4 times
  - gen 11 production pays once
- **Don't buy cards you won't play.** From about gen 9, buy only for this generation and next.
- **Nothing in Turmoil scores after the last generation.** Skip delegates in the final generation unless one completes Lobbyist.
- **Early generations are worth the most.** In this format 1 M€ production is worth ~5–6 M€ in gen 1 and ~0 at the end. A tier-40 card in gens 1–3 costs more than it looks.

### A 30-second check at the start of each generation (gen 3 onward)
1. **Milestones:** for each open one, how many steps am I from it, and how many steps is the nearest bot? If I'm one card or tile away, do that first this generation.
2. **Awards:** am I leading an unfunded award by 2 or more where others can't easily catch up? If so, fund it now while it's 8 M€.
3. **Game end:** how many production phases are left? Use that count before buying any production card.
4. **Hand:** is anything I'm buying this generation something I won't play before the end?
5. **Last generation:** rank what's left by VP per M€. A Greenery SP next to my cities is 2–3 VP for 23 M€. An award chase only counts if I pass the leader's number after *their* production phase (s6de8b1304e35: 230 M€ of Kelvinists actions, Industrialist still lost by 5).
