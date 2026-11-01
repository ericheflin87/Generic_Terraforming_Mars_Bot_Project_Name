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

Parsed **1636** Eric actions, **478** Katya actions.
Engine→VP switch around **75%** of game length (from production/TR snapshots).
Avg plays/gen **6.693**, play:buy ratio **2.303**.

## What he does by phase

### early (283 actions)
Top action kinds: play_card 38%, card_action 14%, draw_cards 10%, delegate 10%, pass 9%, buy_cards 7%, build_colony 3%, trade 2%
- Avg cards bought in research: **2.571** (n=21)
- Trades: 7, colonies built: 11, delegates: 30, sell-patents actions: 0, passes: 26
- Standard projects: Build Colony 66%, Power Plant:SP 33%
- Tags on cards he played: space 23%, building 20%, earth 13%, science 12%, venus 7%, power 7%, wild 3%, jovian 3%, moon 3%, microbe 2%

### mid (452 actions)
Top action kinds: play_card 28%, card_action 25%, delegate 10%, draw_cards 9%, buy_cards 6%, trade 5%, pass 5%, build_colony 2%
- Avg cards bought in research: **2.828** (n=29)
- Trades: 27, colonies built: 10, delegates: 47, sell-patents actions: 2, passes: 26
- Standard projects: Build Colony 50%, Sell Patents 33%, City 16%
- Tags on cards he played: space 27%, building 16%, earth 12%, science 10%, venus 9%, power 5%, microbe 5%, jovian 4%, plant 3%, city 2%

### late (901 actions)
Top action kinds: card_action 32%, play_card 29%, draw_cards 11%, standard_project 6%, trade 4%, delegate 4%, standard_action 3%, buy_cards 3%
- Avg cards bought in research: **2.929** (n=28)
- Trades: 42, colonies built: 6, delegates: 42, sell-patents actions: 7, passes: 22
- Standard projects: Greenery 42%, City 32%, Air Scrapping 11%, Sell Patents 10%, Asteroid:SP 3%
- Tags on cards he played: building 18%, space 17%, science 14%, venus 9%, earth 8%, power 6%, city 6%, plant 4%, microbe 4%, animal 4%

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
