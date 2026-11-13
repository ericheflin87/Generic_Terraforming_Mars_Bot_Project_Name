# tm-bot: Terraforming Mars seat bot (Phase 1 + start of Phase 2/3)

## Ground rules (enforced in code)
- The bot follows only the player links Eric gives it. It never creates games and never makes links for Eric. `TMClient.create_game` refuses to run against the public host; only `tests/` use it, and only on the local test server.
- It never undoes a move. The "Undo last action" option is stripped from every choice, and `tests/test_units.py` checks this.
- No paid AI. It's heuristics only.
- Each seat plays independently, with no teaming.
- It polls politely: on the public host, it sends at most 1 request a second in total and backs off to 10 s while waiting.

## Launch (Eric gives links)
    cd /workspace/tm-bot
    python3 -m tmbot "https://terraforming-mars.herokuapp.com/player?id=pXXXX" "…/player?id=pYYYY"
The bot asks for a difficulty from 1 to 6 for each seat that doesn't have one yet. You can also pass `--level 3` for every seat, or `--levels pXXXX=2,pYYYY=5` per seat. Links from different games can go in one command, and each game gets its own rules briefing.

## Layout
- `tmbot/archive.py` + `archives/`: auto post-game logs (end_game_log, finals, decision journal).
- `tmbot/paths.py`: Windows-safe home (`%LOCALAPPDATA%\tmbot`) and archive paths.
- `tmbot/client.py`: the API: `api/player`, `api/waitingfor`, `player/input` (with runId and requestId), and `api/game/logs`.
- `tmbot/briefing.py`: reads `gameOptions` and loads the `rules/*.md` digests and card pool. It blocks moves until its status is READY.
- `tmbot/moves.py`: a legal-response builder for every input type. If a branch is infeasible, it backtracks to another choice in the same OR.
- `tmbot/policy.py`: levels 1–6 (temperature plus a mistake model). For now it uses a simple scorer.
- `tmbot/runner.py`: one thread per seat, with a supervisor and a session for each game.
- `tests/`: local-server end-to-end games and unit tests.

## Local test server (testing only)
    cd /workspace/tmsrc && HOST=127.0.0.1 PORT=8765 LOCAL_FS_DB=1 node build/src/server/server.js
    python3 tests/run_full_game.py base2,corp_prelude3,... 3

## Status (Oct 25, 2026, 9:20 PM ET)
- **Phase 2: rules digests.** Base, Venus, Colonies, Turmoil, Prelude, Ares, Moon, Pathfinders, Underworld, and CEO are written out in detail. The other expansions and variants have short digests. The briefing also loads the descriptions of the game's milestones and awards and its colony tiles.
- **Phase 3: move evaluation** (`tmbot/evaluator.py`).
  - Values are in MC equivalents.
  - Card effects come from `data/behavior.json`, exported from the server's own card classes (`tmsrc/build/export_behavior.js`).
  - It accounts for generations left, VP and TR value, awards and milestones, tile placement and adjacency, payment (steel and titanium first), and the Reds tax.
- **Phase 4: background service** (`python3 -m tmbot serve`, plus `bin/tmbot-start.sh` and `bin/tmbot-stop.sh`).
  - Seats are saved in `~/.local/share/tmbot/seats.json`.
  - A kill-and-restart test resumed mid-game and finished.
- **Phase 5: planning (level 6).**
  - It picks a bundle of plays that fits this generation's money, choosing among playable cards.
  - It only buys cards it can afford to play before the game ends.
  - It has an endgame race model: rush to the end when ahead, stall when behind.
  - It hate-drafts lightly.
  - This is not a full game-tree search.
- **Difficulty levels:** they differ in decision noise, mistake rate (forgotten actions, milestones, awards, and conversions; overbuying; spending cash before steel or titanium), how much card text they "read", and planning.

### Tournament (local server, Oct 25)
2-player, Corporate Era, 8 games per pair (wins listed first):
- L2 beat L1 7–1.
- L3 beat L2 7–1.
- L4 beat L3 7–1.
- L5 beat L4 6–2.
- L6 beat L5 6–2.
- L6 beat L1 8–0 (avg 170 VP vs 51).

6-player, all levels in each game, with Corporate Era, Prelude, Venus, Colonies, and Turmoil, 4 games:

| Level | Wins | Average rank |
|---|---|---|
| L6 | 3 | 1.25 |
| L5 | 1 | 2.75 |
| L3 | 0 | 3.25 |
| L4 | 0 | 4.5 |
| L1 | 0 | 4.5 |
| L2 | 0 | 4.75 |

### Gaps
- It isn't tested against humans, so "strong" only means strong relative to the lower levels.
- In 6-player games, adjacent levels at the bottom (1–4) overlap.
- Expansion-specific tactics are rough: Turmoil delegates, colony choice, Moon, Underworld, and CEO timing.
- There is no full game-tree search.
- No in-game chat exists. Status goes to the log and to agent chat.

## Evaluator v2 (Oct 27): situational rollout
- `tmbot/evaluator.py` is now v2. The old phase/threshold evaluator is kept as `tmbot/evaluator_v1.py` (backup). Seats take `engine="v1"` to use it (`Supervisor.add_seat(..., engine=)`); the default is v2.
- There are no engine/cash-out phases. Each value is the projected end-game VP, converted to "M€ now" with `vp_per_mc(k)`. Generations left comes from observed table pace plus heat/plant stockpiles about to convert, as a G-1/G/G+1 distribution. Production, TR, discounts, blue actions and VP-resource cards are played forward generation by generation.
- Opponent model: each player's VP growth rate (history plus engine income). It drives award projection (fund only if P(win at end) ≥ 0.55), milestone denial against every opponent including the other bot, and end timing (rush when ahead and slower, stall when behind and faster).
- Tuning knobs: `TMBOT_GROWTH`, `TMBOT_KB`, `TMBOT_KP`, `TMBOT_KD`, and `TMBOT_ABL` (ablation). They're for local tuning only; the defaults are the tuned values.
- Benchmark: `tests/tournament.py N "6,6o"`. `6o` is the old engine and `6b` is a second copy of the new one. `TM_SEED_BASE` picks fresh seeds.

### Game 5 postmortem fixes (Oct 27 late): awards + Moon + 5p long clock
- Trigger: 5p Moon+Venus-required game. Katya 148, Eric 95, bots 56/43/38. Bots funded Landlord/Miner/Banker for humans; placed zero Moon tiles; empty midgame buys.
- `logisticRate` API key fixed in `moon_left`. Award fund requires lead-now + projected margin + higher P(1st) in long/4–5p. Moon card/SP bias and resource-VP valuation raised.
- Lessons: `LESSONS_game5.md`. Unit tests: 16 passing.
- Local (new `6` vs pre-meta `6p`): 2p Corp+Prelude ×8 **4–4**; 2p Moon+Venus req ×4 **3–1** (308 vs 247 VP); 5p Moon+Venus ×3 avg rank **2.88 vs 3.14**.

### Meta upgrade (Oct 27 night): published meta + fan first-principles
- Research notes: `META.md` (core published meta), `FAN_STRATEGY.md` (CEOs, Merger, Prelude 2, Moon, community, WGT).
- Soft priors in `tmbot/meta_priors.py`; v2 evaluator buy curve, hate-draft, award funding, city/greenery placement, WGT param choice, moon card bias.
- Pre-meta v2 frozen as `evaluator_v2_premeta.py` (tournament tag `6p`). `6o` still = v1.
- Local tournaments (new `6` vs pre-meta `6p`):
  - 2p Corp+Prelude ×12: **9–3**, avg VP 168.2 vs 146.5
  - 4p Corp+Prelude ×6: wins 3–3, avg rank 2.33 vs 2.67, avg VP 78.8 vs 75.3
  - 2p Corp+Prelude+CEO ×8: 4–4 (mixed; fan CEO priors soft)
  - 5p Corp+Prelude ×4: new took 3/4 first places
- Unit tests: all 12 passing. Deployed to live serve after these results.

### Nov 1 update (Claude): fixes from game s8b15e9776bbb (Eric 247, Gary 118, Schlit 82)
- **Card actions are now scored.** `data/actions.json` (from `tools/export_actions.py`, read from the server's card source) + `tmbot/actions.py`. Before, every blue-card action scored a flat 3.0, so Gary used Utopia Invest every generation and cut his own M€ production in gens 1–4.
- **Opening buy** (`Brain._initial_buy`): budgets from the chosen corp + preludes and skips cards with far-off requirements. Gary kept 8 and Schlit 7 opening cards, then sold 13 of them in gen 1.
- **Energy/heat production** no longer outscore M€ production; energy only counts fully up to real demand (trades, energy-spending actions). The Power Plant SP is skipped when energy is already surplus (Schlit built 9).
- **Milestones** are claimed the moment they're offered. **Yvonne** fires with 2 colonies, and every CEO fires when ≤4 gens remain.
- **Decision journal** logs the bot's `gens_left`, cash, production and hand size on every move.
- **Bench:** `tests/bench.py N "6,6g,6g"` on the local server with Eric's settings (`tests/localgame.py: eric_preset`). `6g` = frozen Grok engine (`evaluator_v2_grok.py`). Start the server with `bin/tmsrc-start.ps1`.
- Not yet validated in local games: the server at C:\tmsrc still needs `npm ci` + `npm run build`.

### Nov 1 update, part 2: research + game ga53f06603645 (Eric 149, Katya 107, Dumas 80, Schlit 72)
- **Economy calibrated** to the community value table for 3p/WGT (`STRATEGY_RESEARCH.md`): GROWTH 0.20, no early-game multiplier, KP 1.0. Card draw is ~3.5 M€. Pinned by `test_value_scale_matches_community_table`.
- **Eric-style priors** are a tie-breaker (×0.3, applied once). They used to add ~+43 M€ to every card play.
- **Tier-list prior** from rusliksu/tm-tierlist (MIT; `data/tier_scores.json`, `tmbot/tierlist.py`).
- **Merger / Double Down** valued from the tier scale, and preludes picked as a pair. Both bots skipped Merger in both games.
- **The Moon is modeled:** tiles, rate steps (+1 TR) and the three Moon standard projects. The bots placed zero Moon tiles in both games.
- `PLAYER_NOTES.md`: what Eric and Katya could have done better.
- Local server: `C:\tmsrc` is built. `bin/tmsrc-start.ps1` starts it (needs `C:\tmsrc\db\files`, now created).
