# Terraforming Mars Bot: Design (no build yet)
Target: https://terraforming-mars.herokuapp.com (open source, github.com/terraforming-mars/terraforming-mars; cloned at /workspace/tmsrc)

## 1. How the site works (from the source)
- Each seat has a secret player id (`/player?id=p...`). Whoever holds the link controls that seat. No login is needed.
- The bot uses the same JSON API as the web client, so it needs no browser:
  - `GET /api/player?id=` returns a PlayerViewModel: the board, global parameters, the bot's hand, all players' tableaus, `game.gameOptions`, and `waitingFor` (the pending input tree).
  - `GET /api/waitingfor?id=&gameAge=&undoCount=` returns `GO` (your input is needed), `REFRESH` (state changed), or `WAIT`. This is cheap to poll.
  - `POST /player/input?id=` takes a JSON InputResponse body and returns the new player model, or an error, which means the bot must retry with a different move.
  - `GET /api/game/logs?id=&generation=` returns the game log.
- Input types (src/common/inputs/InputResponse.ts): `option`, `or {index, response}`, `and {responses[]}`, `initialCards`, `card {cards[]}`, `projectCard {card, payment}`, `space {spaceId}`, `player`, `party`, `delegate`, `amount`, `colony`, `payment`, `productionToLose`, `aresGlobalParameters`, plus the newer Moon/Underworld/claimed-token types. Inputs nest. For example, the main action menu is an `or`, and playing a card is a `projectCard` with a Payment of MC, steel, titanium, heat, and so on. A recursive encoder/decoder over this tree is the core of the bot.
- **Chat: the site has none.** I searched the source and found no chat route. The game log is read-only. The bot will talk in its own agent chat.
- Options (GameOptionsModel): expansions (corpera, promo, venus, colonies, prelude, prelude2, turmoil, community, ares, moon, pathfinders, ceo, starwars, underworld), boardName, draftVariant, initialDraftVariant, preludeDraftVariant, ceosDraftVariant, twoCorpsVariant, solarPhaseOption (WGT), politicalAgendasExtension, aresExtremeVariant, altVenusBoard, requiresVenus/MoonTrackCompletion, escapeVelocity, fastModeOption, undoOption, shuffleMapOption, randomMA/modularMA/includeFanMA, bannedCards/includedCards, custom corp/colony/prelude/CEO lists, and showOtherPlayersVP.
- Rate limits: the source has no explicit limiter. Even so, the public site is a donation-funded Heroku dyno, so the bot must be polite:
  - Poll `waitingfor` every 2–3 s per seat, backing off to 10 s while waiting.
  - Fetch `/api/player` only on GO or REFRESH.
  - Send one in-flight POST per seat.
  - Allow at most about 1 request/s across the whole box.
  - Use a User-Agent that identifies the bot.
  - Option: self-host the server (Node) for heavy testing.
- Existing bots: the repo ships no AI. A few hobby projects exist (search GitHub for "terraforming mars bot" / "tm-ai"), but they are immature, and none target this API robustly. The plan is to build our own and reuse the repo's card data instead.

## 2. Architecture (Python service on the always-on Linux box)
```
Supervisor (asyncio)
 ├─ GameSession (one per game id)  ── RulesBriefing (once, blocking)
 │    └─ SeatRunner (one per player link; can be 1..6 seats)
 │         poll waitingfor → fetch state → StateParser → MoveGenerator
 │         → Evaluator(level) → MistakeModel(level) → Encoder → POST
 └─ AgentChat bridge (asks difficulty, posts commentary/results to Eric)
```
- **Intake:** Eric pastes links. The bot groups them by game, reads the colors and seats, and asks "Difficulty 1–6 for each seat?" Nothing starts until he answers.
- **Phase 0, rules briefing (required, and it blocks moves):** On joining, the bot reads `gameOptions` and builds a GameRules object, then:
  - Loads a written rules digest for each enabled expansion or variant (`rules/*.md`, curated from the official rulebooks and the repo's implementation). Examples: Turmoil's ruling party and the TR-gain tax; Colonies trade and colony bonuses; Ares hazards; Moon tracks; WGT; draft direction.
  - Loads the card data for the actual card pool: the repo's card metadata exported to JSON with a Node script, filtered by expansions and banned/included cards.
  - Loads the board map for `boardName`.
  - Loads the end-game conditions (Venus/Moon track requirements) and the milestones and awards in play.
  - Writes a short summary to the agent chat ("Game X: Tharsis, Prelude+Venus+Colonies, draft on, WGT on").

  A seat refuses to POST until briefing status is READY. If an enabled module has no digest, the bot warns Eric and plays it at reduced strength rather than silently.
- **StateParser:** normalizes the player model into typed state (resources, production, tags, board, hand, opponents, and the generation).
- **MoveGenerator:** walks the `waitingFor` tree and lists the legal concrete responses. It trusts the server's lists of options and cards, and computes payments, placements, and amounts itself.
- **Evaluator:** heuristic value in VP-equivalents, by game phase. It estimates:
  - MC per generation, TR, card VP, and engine value of production (decaying over the remaining generations)
  - progress toward milestones and awards
  - tile adjacency
  - card synergies and tags
  - expansion terms (Turmoil influence, colony track value, Venus/Moon)

  Higher levels add a 1–2 ply lookahead over the action sequence and a model of opponents.
- **No LLM (Eric's decision):** all 6 levels are heuristics plus search, with zero ongoing cost. Card knowledge comes from the repo's card data (`data/cards.json`: tags, cost, VP, requirements).
- **MistakeModel:** human-like errors, not random ones. Examples:
  - overvaluing flashy cards
  - forgetting to use blue-card actions
  - spending heat or plants late
  - ignoring awards
  - mis-timing milestones
  - selling cards too eagerly
  - poor tile adjacency
  - buying too many cards at draft

  Each error has a per-level probability, applied as noise on the evaluator scores (softmax temperature).
- **Robustness:**
  - Retry with the next-best move if the server returns an error.
  - Resume after a box restart from the saved links.
  - Run sessions independently, so 2+ games run in parallel.

## 3. Difficulty levels
| Lvl | Name | Behavior |
|---|---|---|
|1|Beginner|Greedy one-step, high temperature, frequent believable mistakes, little engine planning|
|2|Casual|Basic engine-vs-TR timing, still forgets actions/awards often|
|3|Solid|Full heuristic, occasional mistakes, plays milestones/awards|
|4|Strong|+ synergies, light hate-drafting, opening-book heuristics, rare mistakes|
|5|Expert|+ 1–2 ply lookahead, opponent modeling, endgame VP race math, Turmoil/colony planning|
|6|"This AI is going to stomp you"|No mistakes, deepest search with a time budget per move (~20–40 s), exact endgame calculation|

## 4. Phased build plan (rough effort)
1. **API client, encoder, and runner:** a random-legal bot on a self-hosted local server. It should finish full games in every expansion. *About 3–4 days.*
2. **Rules briefing:** the options reader, card-data export, and expansion digests. *About 3 days.*
3. **Heuristic evaluator** (levels 1–3) and the mistake model. *About 1 week.*
4. **Multi-seat and multi-game supervisor,** the intake and difficulty chat, and politeness throttling. *About 2 days.*
5. **Lookahead and opponent model** (levels 4–6). Tune through bot-vs-bot tournaments on the local server. *About 1–2 weeks.*
6. **Live trial with Eric and his wife** on the public site, then tuning. *Ongoing.*

## 5. Decisions from Eric (Oct 25, 2026)
1. A private local server on the box is for **testing the bot only**. The bot never plays practice games on its own beyond automated tests, and it never joins real public games during development. `TMClient.create_game` refuses to run against the public host.
2. **No paid AI:** heuristics and search only.
3. Multiple bot seats in one game play **independently**, with no shared information and no teaming. Each seat has its own runner and its own policy.
4. **Never undo.** The move builder strips the "Undo last action" option from every choice, and a unit test enforces this.
5. **No in-game chat exists** on the site, so the bot talks in its own agent chat or terminal.

## 6. Build status
See README.md: Phases 1–5 are built, and the README holds the tournament results.
