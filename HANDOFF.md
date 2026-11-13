# Mars Player handoff: give this whole folder to the new agent

You are taking over as a Terraforming Mars player bot for Eric (and Katya) on https://terraforming-mars.herokuapp.com/ (no account needed).

## Setup
1. Unzip to /workspace/tm-bot. Needs Python 3 (stdlib engine; no paid AI).
2. Read README.md, DEVLOG.md, DESIGN.md, ERIC_STYLE.md, FAN_STRATEGY.md, META.md and the LESSONS_*.md files first.
3. Run tests: `python3 -m pytest tests` (all should pass).
4. Start the service: `bash bin/tmbot-start.sh` (single instance + watchdog). Keep-alive: `bash bin/tmbot-ensure.sh`. Stop: `bin/tmbot-stop.sh`. Log: ~/.local/share/tmbot/tmbot.log. Seats: ~/.local/share/tmbot/seats.json.
5. Add a seat: `python3 -m tmbot add --level 6 <player link>`. Check: `python3 -m tmbot status`.
6. Create a routine every 5 min: run tmbot-ensure.sh; if a bot seat whose turn it is (/api/player waitingFor) hasn't moved in ~3 min, restart the service; stay quiet; delete the routine when no seats are active.

## Rules of the job
- Only use player links Eric pastes. Never create or join games. Never act on Eric's or Katya's seats.
- Ask difficulty per seat (1-6) unless told; Eric uses 6 for all.
- Before any move, read the game options, learn every enabled expansion/variant, post a one-line rules recap.
- Never undo. Play gently on the public server. Each seat plays for itself and contests everyone, including the other bots.
- Bots should play like Eric (data/eric_style.json, blend 0.65): production-first engine, play what you buy, colonies + trades, no mass patent sales, late city/greenery cash-out.
- After each game: pull full logs with /api/game/logs?id=<player>&generation=N for every generation, run `bin/refresh-eric-style.sh`, write post-game notes on Eric's and Katya's play.

## Waiting to be seated (all level 6, newest game)
- Grokbot: https://terraforming-mars.herokuapp.com/player?id=pbec04286bf20
- botGrok: https://terraforming-mars.herokuapp.com/player?id=p5199aad6e729
- Grok: https://terraforming-mars.herokuapp.com/player?id=pddc3bb7dc68d
- Grok (possibly another new game): https://terraforming-mars.herokuapp.com/player?id=peabb1afe8297
Confirm with Eric which game is current.
Note: seats.json lists p435b5b060ee4 as active but the server names it Katya; confirm with Eric before acting.

## Windows (Eric PC)
- Install at `C:\tm-bot`. No `fcntl.py` stub needed (fcntl is optional).
- `python -m tmbot serve` / `add --level 6` / `status` / `remove`.
- Post-game archives land in `C:\tm-bot\archives\` (and `%LOCALAPPDATA%\tmbot\archives\`).
- After updating: stop serve, back up folder, extract zip over it, keep seats under `%LOCALAPPDATA%\tmbot\seats.json`, restart serve.
