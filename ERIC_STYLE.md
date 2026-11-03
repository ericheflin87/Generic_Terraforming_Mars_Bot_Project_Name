# Eric style model

Data-driven prior from Eric's real games (and Katya as secondary counts).
Not a hard-coded script — frequencies by generation phase, blended into the evaluator.

## Sources

- `s19c3fecc4d5a`: max gen 12, Eric=blue, Katya=red, players=[{'name': 'Katya', 'color': 'red', 'vp': 88, 'tr': 36}, {'name': 'botGrok', 'color': 'yellow', 'vp': 70, 'tr': 25}, {'name': 'Eric', 'color': 'blue', 'vp': 131, 'tr': 39}, {'name': 'Grokbot', 'color': 'pink', 'vp': 65, 'tr': 20}]
- `s3d9265a19401`: max gen 12, Eric=red, Katya=None, players=[{'name': 'Eric', 'color': 'red', 'vp': 220, 'tr': 59, 'id': 'p465a6acfeb58', 'tableau': 93, 'mcprod': 85, 'victoryPointsByGeneration': [23, 25, 25, 27, 30, 42, 60, 73, 85, 110, 152, 220]}, {'name': 'botGrok', 'color': 'yellow', 'vp': 47, 'tr': 28, 'id': 'pffac222424fe', 'tableau': 22, 'mcprod': 4, 'victoryPointsByGeneration': [24, 23, 22, 24, 28, 27, 27, 31, 31, 30, 42, 47]}, {'name': 'Grok', 'color': 'black', 'vp': 51, 'tr': 22, 'id': 'pde03f4387ba5', 'tableau': 25, 'mcprod': 19, 'victoryPointsByGeneration': [19, 19, 18, 18, 18, 17, 21, 21, 26, 31, 41, 51]}]
- `sb5ad3327aee2`: max gen 11, Eric=red, Katya=yellow, players=[{'name': 'Katya', 'color': 'yellow', 'vp': 31, 'tr': 26}, {'name': 'Eric ', 'color': 'red', 'vp': 0, 'tr': 34}]
- `sd3dd9112597f`: max gen 15, Eric=blue, Katya=None, players=[{'name': 'Eric', 'color': 'blue', 'vp': 263, 'tr': 63}, {'name': 'botgrok', 'color': 'yellow', 'vp': 62, 'tr': 24}, {'name': 'grokbot', 'color': 'red', 'vp': 62, 'tr': 19}]
- `sd89c7e4f9b50`: max gen 11, Eric=blue, Katya=red, players=[{'name': 'Katya', 'color': 'red', 'vp': 148, 'tr': 45}, {'name': 'botGrok', 'color': 'yellow', 'vp': 43, 'tr': 21}, {'name': 'Grok', 'color': 'black', 'vp': 56, 'tr': 20}, {'name': 'Grokbot', 'color': 'green', 'vp': 38, 'tr': 22}, {'name': 'Eric', 'color': 'blue', 'vp': 95, 'tr': 40}]
- `sf06ce2e3ba93`: max gen 14, Eric=blue, Katya=None, players=[{'name': 'Eric', 'color': 'blue', 'vp': 154, 'tr': 37}, {'name': 'botGrok', 'color': 'yellow', 'vp': 80, 'tr': 35}]
- `g175cf89da229`: max gen 13, Eric=green, Katya=red, players=[{'name': 'Schlit', 'color': 'yellow', 'vp': 75, 'tr': 26}, {'name': 'Katya', 'color': 'red', 'vp': 111, 'tr': 34}, {'name': 'Fred', 'color': 'blue', 'vp': 63, 'tr': 23}, {'name': 'Eric', 'color': 'green', 'vp': 154, 'tr': 46}]
- `g3b5c7b95b9f0`: max gen 14, Eric=green, Katya=None, players=[{'name': 'Schlit', 'color': 'yellow', 'vp': 67, 'tr': 49}, {'name': 'Katya', 'color': 'red', 'vp': 114, 'tr': 40}, {'name': 'Eric', 'color': 'green', 'vp': 218, 'tr': 41}]
- `g67d473c10747`: max gen 11, Eric=green, Katya=None, players=[{'name': 'Blue', 'color': 'blue', 'vp': 70, 'tr': 34}, {'name': 'Eric', 'color': 'green', 'vp': 114, 'tr': 35}, {'name': 'Schlit', 'color': 'yellow', 'vp': 70, 'tr': 32}, {'name': 'Katya', 'color': 'red', 'vp': 56, 'tr': 30}]
- `ga16539d8f440`: max gen 12, Eric=green, Katya=red, players=[{'name': 'Fred', 'color': 'blue', 'vp': 72, 'tr': 37}, {'name': 'Katya', 'color': 'red', 'vp': 87, 'tr': 29}, {'name': 'Eric', 'color': 'green', 'vp': 129, 'tr': 46}, {'name': 'Schlit', 'color': 'yellow', 'vp': 64, 'tr': 30}]
- `ga53f06603645`: max gen 13, Eric=blue, Katya=red, players=[{'name': 'Eric', 'color': 'blue', 'vp': 149, 'tr': 47}, {'name': 'Katya', 'color': 'red', 'vp': 107, 'tr': 50}, {'name': 'Schlit', 'color': 'yellow', 'vp': 72, 'tr': 27}, {'name': 'Dumas', 'color': 'green', 'vp': 80, 'tr': 23}]
- `gf8ae1e2154de`: max gen 16, Eric=blue, Katya=None, players=[{'name': 'Eric', 'color': 'blue', 'vp': 247, 'tr': 51}, {'name': 'Gary', 'color': 'red', 'vp': 118, 'tr': 23}, {'name': 'Schlit', 'color': 'yellow', 'vp': 82, 'tr': 31}]

Parsed **3348** Eric actions, **992** Katya actions.
Engine→VP switch around **75%** of game length (from production/TR snapshots).
Avg plays/gen **6.571**, play:buy ratio **2.078**.

## What he does by phase

### early (567 actions)
Top action kinds: play_card 38%, card_action 12%, delegate 10%, pass 9%, draw_cards 8%, buy_cards 8%, build_colony 4%, trade 3%
- Avg cards bought in research: **2.696** (n=46)
- Trades: 20, colonies built: 24, delegates: 62, sell-patents actions: 0, passes: 55
- Standard projects: Build Colony 50%, Power Plant:SP 43%, City 6%
- Tags on cards he played: space 21%, building 20%, earth 13%, science 12%, power 9%, venus 5%, moon 4%, microbe 4%, jovian 3%, city 2%

### mid (967 actions)
Top action kinds: play_card 29%, card_action 23%, draw_cards 10%, delegate 9%, trade 6%, buy_cards 6%, pass 5%, standard_action 2%
- Avg cards bought in research: **2.983** (n=60)
- Trades: 63, colonies built: 18, delegates: 96, sell-patents actions: 4, passes: 52
- Standard projects: Build Colony 41%, City 29%, Sell Patents 23%, Power Plant:SP 5%
- Tags on cards he played: space 22%, building 17%, earth 12%, science 10%, venus 9%, power 5%, microbe 4%, moon 4%, city 3%, jovian 3%

### late (1814 actions)
Top action kinds: card_action 31%, play_card 27%, draw_cards 12%, standard_project 7%, delegate 5%, trade 4%, buy_cards 3%, standard_action 3%
- Avg cards bought in research: **2.667** (n=69)
- Trades: 79, colonies built: 8, delegates: 91, sell-patents actions: 17, passes: 46
- Standard projects: City 37%, Greenery 33%, Sell Patents 12%, Air Scrapping 9%, Aquifer 3%, Lunar Habitat 2%
- Tags on cards he played: building 18%, space 16%, science 12%, venus 7%, plant 7%, earth 6%, city 6%, moon 5%, animal 5%, power 4%

## Plain-language summary

- **Early:** Play cards and blue actions first; buy ~2–3 cards a generation; build colonies; some lobby delegates; almost no cash-out SPs (Power Plant / Build Colony only). TR stays low while income and tags grow. **Do not sell patents.**
- **Mid:** Keep playing and using card actions; trade more; claim milestones when ready; still buying ~3 cards/gen; still rarely sells patents.
- **Late (~last quarter):** Card actions + plays continue, but **Greenery / City / Air Scrapping / Asteroid** standard projects spike; converts; more patent sells; passes less often as a share of actions because he is busy cashing out.
- **Katya** (secondary): similar card-action volume; useful for Moon/Venus volume games — stored as `katya_kind_rates` but the live prior blends **Eric**.

## How the bot uses this

- File: `data/eric_style.json` (blend=0.65).
- `tmbot/eric_style.py`: `prior_for_option` / `prior_for_card` / `prior_for_standard_project` / `buy_count_target`.
- Evaluator adds these soft M€ biases on top of rollout scores (situational by phase / production).
- Refresh after games: `python3 -m tmbot.eric_style` or `bin/refresh-eric-style.sh` (re-pulls logs gently, rebuilds JSON).
