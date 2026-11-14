---
name: tmbot-improve
description: Read tmbot game logs and archives, find where the bots lost points, and change the Python code to raise their win rate. Use when asked to review a finished or running Terraforming Mars game the bots played, explain a bot move, tune or fix the evaluator, or bench a change. Covers the game rules, strategy sources, the log formats, how play differs by player count, when to attack the leader, and the test-and-bench loop every change must pass.
---

# Improving the Terraforming Mars bots from their logs

The goal is one number: **how often the bots win, and by how much, in the games Eric actually
plays.** Everything here serves that. A change that reads well but does not win a bench does not
go on.

Eric's normal table is 3 or 4 players on Amazonis Planitia with many expansions (Corporate Era,
Prelude 1 and 2, Venus, Colonies, Turmoil, the Moon, CEOs, community cards, Merger), with World
Government Terraforming, and with Venus and the Moon required to finish. His games run 11 to 16
generations and he usually wins by 60 or more points. That table is the target. A change tuned
on 2-player base-game data must not move 3 to 4 player behaviour unless it wins a bench there.

## 1. Hard rules

These are not style. Breaking one costs Eric a game or his trust.

- Play only on player links Eric gives. Never create a game on a public server. The bot may
  create games on the local test server only (`127.0.0.1:8765`).
- Never undo a move. The undo option is stripped in `tmbot/moves.py`; keep it that way.
- Never act on a human's seat (Eric, Katya, guests).
- Be gentle with public servers: about one request a second, and back off while waiting. Never
  use another site's AI or API as the bot's brain.
- Only one `python -m tmbot serve` window at a time. Do not restart it during a live game
  without Eric's say-so.
- Commit or push only when Eric asks, or as part of the post-game review routine.
- Bot etiquette Eric has set: sell cards only to afford something now; hold dead cards and dump
  them in the last generation; no chairman or delegate chasing in the last generation.
- Keep line endings LF. Check `git diff --stat` before committing; a whole-file diff means the
  endings changed.

## 2. Learn the game before reading a log

You cannot judge a move without the rules it was made under. Read in this order.

**Rules as this server plays them**

- `rules/*.md`: one short digest per expansion and option (turmoil, colonies, moon, venus,
  prelude, ceo, political agendas, Merger, solar phase and so on). The bot loads the same files
  for each game from `gameOptions`.
- The server's own wiki: https://github.com/terraforming-mars/terraforming-mars/wiki (variants,
  the Moon, CEOs, community colonies, Political Agendas).
- The server source, checked out at `C:\tmsrc`. When a rule matters, read the TypeScript; it is
  the only authority. Examples: `src/server/turmoil/Turmoil.ts` for the order of the turmoil
  phase and how influence is counted, `src/server/turmoil/globalEvents/` for each event.
- `data/*.json`: cards, card behaviours, colonies, global events, milestones, awards, and the
  units a card reserves. Exported from the server, so they match it.

**How a generation runs**

1. Research: each player is dealt 4 cards (drafted when the draft variant is on) and buys any of
   them for 3 M€ each. Generation 1 instead starts with corporation, preludes, CEO and 10 cards.
2. Actions: players take 1 or 2 actions a turn until everyone has passed. Actions are: play a
   card, use a card's action, a standard project, convert 8 plants to a greenery or 8 heat to a
   temperature step, claim a milestone, fund an award, trade with a colony, send a delegate.
3. Production: everyone gains M€ equal to TR plus M€ production, and the other resources.
4. Solar phase (World Government Terraforming) when that option is on.
5. Turmoil: TR drops by 1, the **current** global event resolves, the dominant party becomes
   the ruling party and its leader the chairman, then the events move up one slot.

The game ends at the close of the generation in which temperature, oxygen and oceans are all at
maximum (plus Venus and the Moon when those are required). Players then place greeneries from
leftover plants. No production or turmoil phase follows the last generation.

**Scoring**

TR + 5 per milestone + awards (5 for first, 2 for second) + 1 per greenery + 1 per greenery
adjacent to each of your cities (anyone's greenery counts) + points on cards.

**Strategy sources**

Read these for how strong players think. Each is already digested in a repo file; go to the
original when a claim matters.

| Source | Use it for | Digest in repo |
|---|---|---|
| [tm-tierlist](https://github.com/rusliksu/tm-tierlist), live at [tm.knightbyte.win/tierlist](https://tm.knightbyte.win/tierlist/) | 0 to 100 scores for cards, corporations, preludes and CEOs in "3P / WGT / all expansions", plus guides | `data/tier_scores.json`, `STRATEGY_RESEARCH.md` |
| BGG: [VP value of money over time](https://boardgamegeek.com/thread/2037039/vp-value-of-money-over-time), [Production value by player count](https://boardgamegeek.com/thread/2377599/production-value-depending-on-the-number-of-player) | What M€, production, TR and VP are worth as the game goes on | `STRATEGY_RESEARCH.md` |
| [Dutch Open strategy data](https://terraformingmars.nl/improve-your-strategy/) | VP per generation that winners reach | `META.md` |
| [1,500 Arena 3-player games](https://www.reddit.com/r/TerraformingMarsGame/comments/1frbj1b/analysis_of_1500_3p_arena_games_base/), [corp win rates](https://www.reddit.com/r/TerraformingMarsGame/comments/13dg1w8/updated_corporations_winrates_from/), [ssimeonoff stats](https://ssimeonoff.github.io/stats) | Which corporations and plans actually win | `META.md` |
| [Strategy differences by number of players](https://www.reddit.com/r/TerraformingMarsGame/comments/12tfw72/strategy_differences_depending_on_number_of/), [advanced strategy concepts](https://www.reddit.com/r/TerraformingMarsGame/comments/1n0y1vo/some_advanced_strategy_concepts/), [engine how-to](https://www.reddit.com/r/TerraformingMarsGame/comments/1lashta/how_does_building_an_engine_win_you_games/) | Tempo, engine versus rush, player-count effects | `META.md` |
| [Sleeve Kings guide](https://sleevekings.com/blogs/news/terraforming-mars-strategy-the-ultimate-guide-to-winning-the-game) | A plain overview for a first read | `META.md` |
| Gaina et al., [TAG: Terraforming Mars](https://ojs.aaai.org/index.php/AIIDE/article/view/18902) | Why search-based agents struggle here (huge, growing action space) | `STRATEGY_RESEARCH.md` |

Two sources outrank all of the above because they come from this table:

- `PLAYER_NOTES.md` and `ERIC_STYLE.md`: generation-by-generation reviews of Eric's wins. His
  approach is adaptability, money first, playing to his engine's strengths, and timing.
  When a guide and Eric's results disagree at his table, Eric's results win.
- `TFMBOT_PROFILE.md`: 12 games lost to a strong 1v1 bot, with what it played and when. It
  stocks cards early, levels TR and income, takes milestones in generations 5 to 8, then plays
  7 or 8 cards a generation and places two thirds of its greeneries in the last three.

A guide is a hypothesis. It becomes bot behaviour only after it wins a bench (section 7).

## 3. Where the logs are and what they say

**Service log**: `%LOCALAPPDATA%\tmbot\tmbot.log`. One line per event, per seat (first 8
characters of the player id).

| Line | Meaning |
|---|---|
| `options: 0:Play project card \| 1:Trade ...` | The choices the server offered |
| `move 17 gen 5: <prompt> -> {json}` | What the bot answered |
| `rejected (try 1, Brain): {json} -> HTTP 400: {...}` | The server refused the answer. Always a bug: a payment, a requirement or a reserve the bot got wrong |
| `WATCHDOG ... replacing seat thread` | A seat was stuck over 15 s and was restarted |
| `idle hb: phase=action age=...` | Heartbeat while waiting for other players |
| `Rules briefing done: ...` | Board, player count and expansions of that game |

Count rejections by message first (`grep "rejected (try"`). A rejection often explains the odd
move right after it: the bot retries with its first choice banned and takes its second-best.

**Game archive**: `archives/<game id>/`, written when a game ends (gitignored).

| File | Contents |
|---|---|
| `decision_journal.jsonl` | One record per bot decision. Fields: `generation`, `phase`, `prompt`, `response`, `top_options` (each offered option with the value `v` the bot gave it), `state` (`gens_left`, `mc`, `mc_prod`, `tr`, `hand`, `tableau`), `seat`; on card choices also `offered` and `table` (every player's public state) |
| `logs_by_gen.json` | The server's game log by generation: every play, tile, standard project, milestone and award by every player, humans included |
| `final_<name>.json` | The final view from that seat: board, tableaus, `victoryPointsBreakdown` |
| `end_game_log*` | The server's end-of-game log when it offers one |
| `NOTES.md` | The written review of that game |

`top_options` is the most useful thing in the repo. It shows what the bot believed. A bad move
is one of three things, and the fix differs:

1. **Wrong value.** The bad option scored high, or the good one low. Fix the valuation.
2. **Wrong belief about the game.** `gens_left` was far off, so everything was priced for the
   wrong game length. Fix the pace model in `State.__init__`.
3. **Least bad of bad options.** Everything scored below zero and the bot took the highest.
   Fix the floor or the pass value, not the option.

**Tools**

- `python tools/postgame.py archives/<game>`: per-generation buys, plays, sells, standard
  projects, milestone and award timing, leftovers.
- `python tools/tfm_extract.py` and `tools/tfm_profile*.py`: the same idea for the 1v1 games.
- To replay one decision, build `State(view)` from a saved view and call the valuation
  directly (`card_value`, `behavior_value`, `Brain.option_value`). `tests/fixtures/` has two
  saved views; `tests/test_fin.py` shows the pattern.

## 4. How the bot decides

The bot does not search. It scores every offered option in M€-now and takes the best, one
action at a time. So every mistake is a wrong number somewhere below.

| Where | What it does |
|---|---|
| `tmbot/runner.py`, `service.py` | One thread per seat; polls, answers, retries, journals |
| `tmbot/moves.py` | Builds a legal answer for each prompt type, including payments |
| `tmbot/evaluator.py` `State` | Reads the table: steps left, pace, **`gens_left`**, final round |
| `evaluator.py` `vp_per_mc`, `State.mc`, `money_weight` | Converts VP and future M€ into M€-now |
| `evaluator.py` `behavior_value`, `card_value` | What an effect or a card is worth now |
| `evaluator.py` `Brain.option_value` | Scores each action-phase option, pass included |
| `evaluator.py` `_buy`, `_initial_buy`, `_draft_pick` | Buying and drafting |
| `evaluator.py` `award_value`, `milestone_value` | Awards and milestones |
| `evaluator.py` `_party_place_value`, `_delegate_action_value`; `globalevents.py` | Turmoil: parties, delegates, influence against the coming global events |
| `tmbot/colonies.py` | Trades, builds, fleets |
| `tmbot/actions.py`, `triggers.py`, `countable.py` | Card actions, triggered effects, "per tag" amounts |
| `tmbot/meta_priors.py`, `tierlist.py`, `eric_style.py` | Priors from guides, tier scores and Eric's play. Tie-breakers, never the main value |
| `tmbot/knobs.py` | Per-seat switches for benching (section 7) |

`gens_left` drives almost everything: production is worth its remaining payouts, and money's
weight falls as the end nears. Check it first in any review. It has been wrong by 6 or more
generations in live games, in both directions.

## 5. Player count

**The bot does change with player count, in about a dozen places, but only by scaling numbers.
It has no separate plan per table size.** What exists today (`st.np` in `evaluator.py`):

| What | 2 players | 3 | 4 to 5 |
|---|---|---|---|
| Table pace prior, so game length (`State.__init__`) | slowest | middle | fastest |
| City value (`behavior_value`) | +1.8 VP | +0.8 VP | base |
| VP gifted when our greenery touches an opponent's city | full | 0.5 to 0.6 | 0.3 to 0.35 |
| Hate-draft weight (`meta_priors.hate_weight`) | 1.0 | 0.7 | 0.45, 0.35 |
| Draft denial share (`_draft_pick`) | whole | half | a third or less |
| Award funding: win chance needed | 0.68 | 0.62 | 0.60 |
| Second place in an award | worth nothing | 2 VP | 2 VP |
| Value of VP taken from the leader versus others (`_opp_weight`) | 0.75 | 0.75 / 0.375 | 0.75 / 0.25 or less |
| Corporation bias (`meta_priors.corp_bias`) | by count | by count | by count |

What the strategy sources say, and what a change should respect:

- **2 players.** The game is zero-sum: a point taken from the opponent is as good as a point
  gained. Games are long, so engines, card VP and cities pay. Denial in the draft is critical.
  Attacks are at full value. An award needs near certainty, because second place pays nothing
  and the other player wins what you fund. Ending the game is a weapon: the player ahead should
  close it and the player behind should not help.
- **3 players.** Both engine and rush work. The danger is being the odd one out, for example the
  only one not terraforming while two others race. Hurting one opponent helps the third player
  for free, so an attack is worth about half what it is in a 2-player game, and should go at
  the leader only.
- **4 to 5 players.** Games are short, 7 to 9 generations without the long expansions. TR,
  heat, plants and early milestones dominate; a late engine rarely catches up. Milestones go
  fast, so claim early. Denial and attacks are mostly a waste of a card or an action: you pay
  the whole cost and get a quarter of the benefit. Awards are contested by more players, so
  project before funding.
- **Eric's table is the exception to the short-game rule.** With Venus and the Moon required,
  3 and 4 player games still run 11 to 16 generations. Trust the measured `gens_left`, not the
  player count alone.

Rules for player-count changes:

- Gate on `st.np` and say why in a comment with the game that showed it.
- A value learned in one table size stays in that size until a bench says otherwise. The
  `cityv` and `duo` knobs came from 1v1 games and lost or did nothing; they are off.
- Bench the size you changed **and** Eric's 3-player settings.

## 6. Going after the leader

**What the bot does now (knob `tgt`, on since Nov 13).** `projected_score` estimates each
player's final score, `opp_weight` turns that into what a point of damage is worth, and
`attack_value`, `plant_removal_value` and `Brain.choose_player` use it. Before that the bot hit
the highest TR every time, valued every attack at a flat 1.5 M€, and skipped almost every
plant removal because the option was priced as its own loss. The rules below are what that
code implements; extend them there.

When to attack, and whom:

1. **Who is really ahead.** TR is a poor guide. Estimate final score: TR, plus VP on the table
   now (`victoryPointsBreakdown`), plus income times generations left turned into points. At
   Eric's table the leader is usually the player with the most M€ production and the most
   cards played, not the most TR.
2. **Whether the hit lands.** Removing plants only matters if the target has them and would
   have reached 8. Cutting production matters only with generations left to pay out. Check
   `protectedResources` and `protectedProduction`; a protected target takes nothing.
3. **What it costs you.** This is the part that depends on your hand. Count an attack card as
   its own value plus the damage, not the damage alone:
   - If the card is good for you anyway (an asteroid that raises temperature and also removes
     plants), play it on your own timing and aim the damage at the leader. The attack is free.
   - If the card is mainly an attack (Hackers, Sabotage, Virus, Energy Tapping), buy and play it
     only when the damage times the weight below beats the best other use of the money and the
     action, and when the leader is the one hit.
   - If playing it now delays your own engine in the early game, wait. Damage to a leader is
     worth most late, when it cannot be rebuilt, and when you know who the leader is.
4. **How much a point of damage is worth.** About 1 VP per VP in a 2-player game. In larger
   games, hitting the leader is worth roughly 0.75 and anyone else `0.75 / (players - 1)`;
   that is what `_opp_weight` already uses for awards, so reuse it.
5. **When you are the leader**, do not start fights. Spread unavoidable damage to whoever is
   closest behind you, and end the game.
6. **Never attack to no purpose.** No plant removal against someone with 2 plants, no
   production cut in the last generation, no denial pick that costs you a card you need.

The same thinking covers the quiet forms of attack: taking an award slot the leader wanted,
taking the milestone they are one step from, hate-drafting their cornerstone card, placing a
tile on the spot next to their city, and choosing not to finish a track while behind.

## 7. The loop for every change

1. **Find the loss in the log.** Start from the score gap by category (TR, greenery, cities,
   cards, milestones, awards). Then find the generations where income or cards played fell
   behind, and the decisions in the journal that caused it.
2. **Show it is a pattern.** One odd move is noise. Count it across the archives before
   touching code ("32 City projects in 12 games at 0.9 VP each").
3. **Find the number.** Reproduce the decision from a saved view and see which term produced
   the value. Do not guess from reading the code alone.
4. **Change it behind a knob**, off by default: `if knob("name", NAME):`. Add a comment with
   the game, the date and what was observed. Plain bug fixes (a rejected payment, a crash)
   need no knob.
5. **Add a test** in `tests/` built from the real position. Run everything:

       python tools/runtests.py

6. **Bench it** on the local server (`bin\tmsrc-start.ps1` starts it; give it 30 seconds).
   Paired games rotate the changed seat through every position on the same seeds:

       TMBOT_BENCH_DIR=<dir> TM_PAIRED=1 TM_SEED_BASE=7600 TM_TIMEOUT=5400 \
         python tests/bench.py 24 "6@name=1,6,6"

   That is 24 three-player games on Eric's settings: one seat with the knob, two without.
   Several knobs: `"6@a=1;b=2,6,6"`. Add `TM_PRESET=classic` and two tags for 1v1 base game.
   Run benches in the background; a 3-player run takes about 40 minutes.
7. **Read the result honestly.** The output gives VP, seats won, and `margin ± margin_se`.
   - 24 three-player games have a standard error near 9 VP. A margin under two standard errors
     is not a result.
   - Check `mc_prod_g5`. If the changed seats were already ahead in generation 5 and the change
     only acts later, the margin is luck of the deal.
   - Before turning anything on, run it again with a new `TM_SEED_BASE`. Two runs that agree
     are worth more than one large margin. The last-generation knob `fin` scored +15 and then
     -6 on the same seeds with a small variation; it is off.
   - A real gain usually shows in a mid-game number too (income at generation 10, cards
     played), not only in final VP.
8. **Turn it on, or leave it off and write down why.** A lost bench is a finding. Record it
   in the constant's comment so nobody tries the same thing again.
9. **Report to Eric plainly**: what was wrong in the log, what changed, the bench table, what
   is on, what is off, and what is not proven.

**Going live.** `C:\tm-bot-live` is a separate checkout that the serve window runs from.
Fast-forward it to the commit, run the tests there, then restart the one serve window. Ask
Eric first if a game is in progress.

## 8. What has been tried

Read the knob constants at the top of `evaluator.py`; each carries its bench result. Short
version so far:

| Change | Result |
|---|---|
| Countable amounts (`cnt`) | On. +11.7 ± 8.1 VP |
| Global events in delegate choices (`gev`) | On. About +12 ± 5 VP over 48 games |
| Trade floor (`tradefloor`) | On. Stops trades the bot itself rates as a loss |
| Attack targeting and plant removal (`tgt`) | On. About +10 ± 6.5 VP in 3-player, +6.5 ± 5.1 in 1v1. Control run with a dummy knob: +2.1 ± 7.3 |
| Exact last-generation scoring (`fin`) | Off. Four benches on both sides of zero |
| City priced by own greeneries (`cityv`) | Off. Lost in 1v1 (-14.3 ± 4.5) |
| Faster 2-player pace (`duo`), plant weight (`pmul`) | Off. Neutral, and worse against the 1v1 bot |
| Bundled opening-buy rewrite (`nov3_buy`) | Off. Lost while bundled with two other changes; bench parts alone |

Open ideas, ranked by evidence: buy more cards and hold them for the right moment; stop
hoarding steel and titanium; value animal and microbe VP cards properly; do not finish a
required track while far behind; fund awards late and only when sure; draft with the next
player's needs in mind; choose attack targets as in section 6; a real plan for the last two or
three generations (greeneries around cities), which is where both Eric and the 1v1 bot score
most.

## 9. The post-game review

After every finished game Eric wants a full review, not headlines:

- A section in `PLAYER_NOTES.md`: the game line (players, generations, scores), then Eric's
  play generation by generation, Katya's when she is human, then "The bots this game" with
  the specific decisions that cost points and what was changed because of them.
- Copy it to `archives/<game>/NOTES.md`, update the cross-game sections, and commit.
- Lead with what a player did well and why it worked. Name cards and generations. Give
  numbers (income by generation, cards played, VP by category).
