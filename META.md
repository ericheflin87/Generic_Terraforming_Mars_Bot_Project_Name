# Terraforming Mars competitive meta notes

Researched Oct 27, 2026 for tm-bot. Free public sources only. These are *situational*
guidelines for a fluid evaluator, not rigid scripts.

## Sources
- [ssimeonoff TM Stats](https://ssimeonoff.github.io/stats) + [Reddit corp winrates compile (May 2023)](https://www.reddit.com/r/TerraformingMarsGame/comments/13dg1w8/updated_corporations_winrates_from/)
- [40k-game corp performance analysis (Sep 2025)](https://www.reddit.com/r/TerraformingMarsGame/comments/1nglsy8/data_on_base_game_and_prelude_corp_performance/)
- [BGA Best/Worst Corps (Prelude era)](https://forum.boardgamearena.com/viewtopic.php?t=36264)
- [Turmoil-era corp tier list (Jun 2025)](https://note.com/bodoge_research/n/naa8768fbde60)
- [Dutch Open strategy data](https://terraformingmars.nl/improve-your-strategy/)
- [1,500 Arena 3p analysis](https://www.reddit.com/r/TerraformingMarsGame/comments/1frbj1b/analysis_of_1500_3p_arena_games_base/)
- Engine vs rush threads: [engine how-to](https://www.reddit.com/r/TerraformingMarsGame/comments/1lashta/how_does_building_an_engine_win_you_games/), [no-terraform meta](https://www.reddit.com/r/TerraformingMarsGame/comments/1143xfo/how_to_fix_no_terraforming_meta/), [player-count diffs](https://www.reddit.com/r/TerraformingMarsGame/comments/12tfw72/strategy_differences_depending_on_number_of/)
- [Cards tier list 2p Base+Preludes](https://www.reddit.com/r/TerraformingMarsGame/comments/10l5jp4/cards_tier_list_2p_base_preludes/)
- [Preludes tier lists](https://www.reddit.com/r/TerraformingMarsGame/comments/17a7v9e/i_also_decided_to_make_a_preludes_tier_list_as/), Empirical Prelude Tier List (YouTube)
- [Advanced strategy concepts](https://www.reddit.com/r/TerraformingMarsGame/comments/1n0y1vo/some_advanced_strategy_concepts/)
- [Sleeve Kings strategy guide](https://sleevekings.com/blogs/news/terraforming-mars-strategy-the-ultimate-guide-to-winning-the-game)
- [WSBG How to Win (Levi Marino tip)](https://www.youtube.com/watch?v=9ITuhsXgzuw)
- [CEOs wiki](https://github.com/terraforming-mars/terraforming-mars/wiki/CEOs)
- Lessons from our own games: `LESSONS_game2.md`, `LESSONS_game3.md`

## Big picture: read the table, then choose a tempo

Strong play starts by answering "how long will this game last?" then picking a beat:
- **2 players**: average ~10–14 generations. Engine (income → discounts → card draw → VP cards/cities) usually wins if you can stall the end.
- **3 players**: both engine and TR rush are viable; whoever is the odd one out suffers.
- **4–5 players**: games end faster (~7–9 gens). TR / heat / plant rush and early milestones dominate. Pure late engines rarely catch up.
- **Colonies** lengthen games and buff engines. **Turmoil** (Reds tax) and **Moon track completion** change pacing a lot — Moon especially can stretch games far past Mars-track estimates.
- Dutch Open: winners score ~9.5 VP/gen vs ~8.3 average. Track your own VP/gen against that.

Fluid rule for the bot: estimate generations left from *observed* table pace (plus Moon/Venus completion floors). Weight engine cards higher when G is large; weight immediate TR/VP when G is short or when we lead a slow table.

## Opening: corps, preludes, CEOs, merger

### Corporations (data-backed priors)
Strong across formats (S/A-ish): **Credicor**, **Vitor**, **Point Luna**, **Manutech**, **Poseidon**, **Teractor**, **Saturn Systems**, **Cheung Shing**, **Valley Trust**, **Philares** (Turmoil board control), **Splice**.
Situational but high when they fire: **Aridor** (needs Miranda/Meat Industry), **Tharsis** (stronger with more players; weak early cities), **Ecoline** (stronger in 2p), **MSI** (Venus + Prelude 2).
Weak / avoid without a specific line: **Helion**, **UNMI**, **Thorgate**, **Polyphemos**, **Inventrix** (improved with Preludes but still mid), **Robinson**, **Aphrodite** (better with Prelude 2 Venus), **IPC**.
ssimeonoff 2p snapshot (Corp Era + draft): Manutech ~68%, Poseidon ~61%, Point Luna ~58%, Vitor ~57%, Aridor ~56%; Helion/Aphrodite/Thorgate ~40%.
BGA Prelude era: Credicor still top; Helion dropped hard; UNMI/Inventrix rose with Preludes.

### Preludes
Generally strong: **Business Empire**, **Allied Banks**, **Metals Company**, **Great Aquifer**, **Aquifer Turbines**, **UNMI Contractor**, **Power Generation**, **Corporate Archives**, **Galilean Mining**, **Huge Asteroid** (rush).
Situational S: **Ecology Experts** (with a big plant card), **Excentric Sponsor**, **Acquired Space Agency** (RNG), **Double Down**.
Weak: **Biofuels**, **Donation**, **Biosphere Support**, **Early Settlement** (tempo cost of early city), **Head Start**.
Engine players: prefer preludes that do **not** raise globals (don't end the game for free). Rushers: take heat/plant/ocean preludes.

### CEOs
Pick for synergy with corp + expansions. OPG actions are once-per-game — **never burn them as filler** (Jansson on an empty board is a classic blunder). Peak when the board has tiles / colonies / TR turns. Passives (Van Allen, Naomi ongoing) need no action.

### Merger (twoCorpsVariant)
Pay 42 M€ for a second corp. Prefer high starting-MC corps so you stay solvent. Pair engine + income (e.g. Point Luna + Credicor-style cash) or tag synergy.

## Draft

1. Take cards that advance *your* plan this game (corp tags, income, draw, or race pieces).
2. **Hate-draft** cornerstones even if you can't play them yet, especially in 2p:
   - Engine: AI Central, Mars University, Earth Catapult, Research Outpost, Anti-Gravity Technology, Olympus Conference, Inventor's Guild.
   - Rush: Deimos Down, Giant Ice Asteroid, Nitrogen-Rich Asteroid, Soletta, large heat/plant producers.
   - VP engines: Pets, Ecological Zone, Ants, Predators, Security Fleet, Physics Complex, Refugee Camps, Jovian multipliers.
3. In 4–5p hate-draft is weaker (cards circle less tightly) — prefer selfish value, still cut AI Central / EC when obvious.
4. Don't tunnel-vision on a high-requirement science line if the board is racing.

## Card buy discipline

| Phase | Typical buy | Why |
|---|---|---|
| Gen 1–3 (or while G ≳ 6) | Buy most playable engine/income/draw | Build a fat hand like strong humans (12–15 cards midgame) |
| Mid (G ~ 3–6) | Buy only positive-EV relative to remaining income | Don't strand dead expensive cards |
| Late (G ≲ 2.5) | Buy almost nothing unless instant VP | Opportunity cost of 3 M€ + play cost |

Never buy zero for several gens while the game is clearly long (Moon/Venus unfinished). Fix **negative MC production** by gen 3 — it kills engines (game 2 lesson).

## Engine vs TR pacing

**Engine pillars** (need all three eventually):
1. Production (MC, steel, titanium; plants if scoring greeneries)
2. Discounts (global −2/−3, or stacked space/Earth)
3. Card draw (AI Central, Mars U, dual Business Network / Inventor's Guild / Restricted Area)

Then convert: Anti-Gravity + Olympus/Mars U snowball, animal/microbe VP, Jovians, cities next to greenery.

**Rush**: early heat prod, terraform events, greeneries for O2, WGT on lagging Mars parameter (not Venus), fund Landlord if leading tiles, cut engine cornerstones. Don't build early cities when rushing.

**Pivot**: when projected G drops or you lead a slower table, stop buying engine and convert cash → cities / greeneries / awards / TR. When behind a fast table, either stall the lagging parameter or abandon engine and join the race.

## Milestones and awards

- **Milestones**: claim when you qualify and can afford 8 M€. 5 VP for 8 is excellent. Race when an opponent is one tag away. Arena data: Terraformer / Gardener strong; Mayor weak.
- **Awards**: **never fund an award you are not projected to win at game end**. Project opponent growth (especially tag awards for card-heavy leaders). Funding while trailing gifted Eric 10 VP in games 2 and 3.
- 2p: no 2nd-place VP — an award is a full 5–10 swing. Be even stricter.
- First award is cheapest (8); later ones cost 14/20 — need a clearer lead.

## Placement (cities / greenery / oceans)

- Cities score adjacent greeneries (yours *and* opponents'). In 2p, place **your own cities** next to greeneries; never leave 10+ greeneries for the opponent to surround (game 3: 0 cities vs 29 city VP).
- Place greenery next to **your** cities; actively avoid adjacent to **opponent** cities (−1 VP gift each).
- Ocean adjacency for placement bonuses; deny juicy ocean spots when contested.
- Rushers: cities early are often tempo traps. Engine/2p: 2–3 cities mid-late are mandatory.

## Colonies

- Strongest trade targets generally: **Luna** (MC), **Ceres** (steel), then titanium/energy colonies by need.
- Colonize early if you will trade; get energy production for free trades.
- Trading is often better than a weak card play — treat trades as mid-value actions every gen.

## Turmoil

- Spend free lobby delegates every generation.
- Swing parties when you can flip ruling/chairman (influence + TR for chairman on solar phase).
- Respect **Reds tax** on TR gains — sometimes stall TR plays while Reds rule.
- Point Luna / politics lines love early Reds control.

## Venus / Moon

- Venus: raise when you have Venuphile lead or Aphrodite/MSI/floaters; otherwise WGT should prefer Mars parameters when rushing.
- Moon (with track completion required): habitat/mining/logistics all must finish. Pace is slow — **do not** treat moon steps like Mars steps or the bot will think the game ends in 3 gens and stop buying cards (live bug, patched Oct 27).

## 2p vs 5p cheat sheet

| | 2p | 4–5p |
|---|---|---|
| Length | Long | Short |
| Default plan | Engine + cities + card VP | TR/heat/plants + milestones |
| Hate-draft | Critical | Mild |
| Awards | Very strict funding | Still project-before-fund |
| Card volume | High | Moderate |
| Attacks / plant hate | High value | Situational |

## CEO OPG timing (bot-specific)

Value the OPG *now* vs *peak later*. Fire when close to peak or G ≤ 2. Never use Jansson / tile-scaling CEOs on an empty board in gen 1.

## Implementation hooks (what the bot should internalize)

1. Corp/prelude/card priors from tier data as soft biases on top of behavior rollout.
2. Hate-draft weight scales with player count and card archetype.
3. Buy curve scales with `gens_left` and current income (buy more early in long games).
4. Award fund only if P(win at end) ≥ ~0.60 and projected margin is comfortable; never when trailing.
5. Placement: city↔greenery own-adjacency up, opp-city greenery down hard in ≤3p.
6. Negative MC prod after gen 3 → prioritize income cards.
7. Moon/Venus completion floors on gens_left (already patched).
8. Keep play situational — priors are bonuses, not hard scripts.
