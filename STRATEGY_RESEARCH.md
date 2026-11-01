# Strategy research (Nov 1, 2026)

What I added on top of Grok's `META.md` / `FAN_STRATEGY.md`, focused on Eric's format:
3 players, draft, World Government Terraforming, Merger (two corps), Moon + Venus required,
CEOs, Turmoil, Colonies, Prelude 1+2, community cards.

## Sources

| Source | What it gave us | Access |
|---|---|---|
| [Game wiki](https://github.com/terraforming-mars/terraforming-mars/wiki) (cloned to `C:\tmwiki`) | Exact rules for Variants, The Moon, CEOs, community colonies, Political Agendas, and Merger | full |
| [rusliksu/tm-tierlist](https://github.com/rusliksu/tm-tierlist) (MIT), live at [tm.knightbyte.win/tierlist](https://tm.knightbyte.win/tierlist/) | 0–100 scores for 956 cards, corps, preludes and CEOs **in the format "3P / WGT / all expansions" on this server's card pool**; guides for strategy, decision-making, CEOs, Turmoil, colonies and Venus. Draws on BGA elite games, BonelessDota's MARSterclass, Erik Twice, BGG and Reddit | full (cloned to `C:\tmref`) |
| BGG threads: [VP value of money over time](https://boardgamegeek.com/thread/2037039/vp-value-of-money-over-time), [Production value by player count](https://boardgamegeek.com/thread/2377599/production-value-depending-on-the-number-of-player), "A Quantified Guide to TM Strategy" | Search snippets only: money loses ~10%/gen; 1 VP ≈ 3–4 M€ early, 5–10 late | blocked (403) |
| Gaina, Goodman, Perez-Liebana, [*TAG: Terraforming Mars*](https://ojs.aaai.org/index.php/AIIDE/article/view/18902) (AIIDE 2021) | Academic baseline: MCTS/RHEA agents; the game's action space is large and grows during play, and simulations are noisy | abstract only (blocked) |
| Reddit r/TerraformingMarsGame | Already summarized in Grok's `META.md` | blocked for me |

## The numbers that changed the bot

Community value table (3p/WGT, tier-list strategy guide):

| Item | Gen 1 | Mid-game | Last gen |
|---|---|---|---|
| 1 M€ production | 5–6 M€ | ~4 | 0 |
| Steel / Ti / plant / energy / heat production (gen 1) | 8 / 12.5 / 10 / 7.5 / 4 | | |
| 1 TR | 7–8 | 7–8 | 7–8 |
| 1 card drawn | 3.5 | 3.5 | 2 |
| 1 VP | ~1 | 2–5 | ~8 |
| Milestone | 8 M€ for 5 VP: the best rate in the game | | |

The bot's rollout valued 1 M€-prod at **~17 M€** in gen 1 and a TR at 15. Cause: it assumed reinvested cash grows 5%/gen, and Grok layered a +78% "early game" multiplier and a 1.3× production weight on top. With a 20%/gen rate and those multipliers removed, the model reproduces the table within ~10% (pinned by `test_value_scale_matches_community_table`).

The same audit found the "play like Eric" priors adding **~+43 M€ to every card play** (applied three times), and +4.5 to every card action, including Utopia Invest cutting M€ production. They're now a tie-breaker (×0.3, applied once), and they can't make a losing move look good.

## Strategy rules worth keeping (and where they live)

**Tempo and game length**
- 3p with preludes runs 8–10 gens (11 if greedy). WGT shortens a game by 1–2 gens and cuts production's value ~10–15%. Eric's Moon + Venus-required games ran 16, so the required-track floors on `gens_left` matter. → `State` in `evaluator.py`
- Production first in gens 1–3; balance engine and TR in 4–6; pure VP from 7+. Early VP cards are a trap: 1 VP in gen 1 is worth about 1 M€.
- Don't close the game for the leader. A late global step is also a vote on when the game ends. → `end_bias` (existing)

**Buying and the hand**
- A bought card costs 3 M€ before it's played. Every card should have a realistic play window: soon, after a clear condition, or don't buy. → `_initial_buy`, `_buy`
- Don't buy far-requirement cards early ("13% oxygen in gen 2"). Expensive cards often convert *better* if you can pay with steel or Ti within 1–2 gens.
- A hand of 4–6 is normal early, 10–12 for tempo, 20+ only with a card-draw engine.

**Milestones and awards**
- Milestone = 5 VP for 8 M€. In 3p, claim even to block. → claim immediately (`option_value`)
- Fund an award only when sure of 1st. A tie for 1st means fund (both get full VP). The 3rd award (20 M€) is fine in the last gen if nothing converts better. → `award_value` (existing lead/margin checks)

**Standard projects**
- Build Colony is the best early SP. Greenery SP only for the last TR, a bonus or the endgame. City SP only with synergy (Tharsis, Immigrant City, Mayor).
- Power Plant SP is for trade energy ("3 energy ASAP" with Colonies), not as an engine. → energy-demand check
- Heat: aim for multiples of 8 production.

**Colonies**: S tier is Luna and Pluto; A tier is Ganymede, Triton and Ceres. Trade most gens, and get 3 energy for free trades.

**Turmoil**: always place the free lobby delegate (worth 5 M€). Reds = +3 M€ per TR, so block them with a delegate when they'd cost you 15–30 M€. Best parties: Greens and Unity (A), Reds (B, a tool against the leader), Mars First (D).

**CEOs** (format scores): Gordon 85, Clarke 84, Asimov 82, Naomi 82, Ryu 80, Oscar 80. Yvonne 56, Apollo 30. Ongoing CEOs beat once-per-game ones on average. Timing: Duncan/Lowell early; Karen, Asimov, Maria and Ryu around gens 3–5; Stefan, HAL, Floyd, Ulrich and Jansson late. → CEO selection now adds the tier prior; timing lives in `ceo.py`.

**Merger** (this variant gives *everyone* a Merger prelude): tier 72/B, "the most volatile prelude". You draw 4 corps, take the best, get its starting M€, and pay 42. Double Down (80/A) copies it for a third corp. Eric opened Merger + Double Down and ran four corps. Both bots skipped Merger last game. → `_prelude_value` / `_prelude_pair`

**Traps** the tier list calls out: floater cards (Titan Air-scrapping, Rotator Impacts, Aerosport Tournament), Security Fleet early, Underground Detonations, Micro-Mills, Research Outpost in gen 1, and take-that cards in 3p, which help the third player.

## Still open
- The tier list includes per-card "timing profiles" and "playlines", which the public site doesn't publish. Its author's advisor/smartbot repo is private.
- Mid-game production comes out ~35% under the community figure at the 20% rate (2.6 vs 4). The benchmark should tell whether that matters.
- Moon strategy has no community guide. The wiki gives rules only: tiles raise rates (+1 TR each), roads score next to mines and habitats, and Luna Senate is "very OP".
