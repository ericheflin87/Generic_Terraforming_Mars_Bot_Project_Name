# TMBot: a Terraforming Mars seat bot

TMBot plays a seat in a game on the open-source Terraforming Mars web app
(https://terraforming-mars.herokuapp.com). You create a game there as usual,
hand the bot one of the player links, and it plays that seat.

It is plain Python with hand-written heuristics: no AI model, no paid services
and no packages to install.

## What you need

- Python 3.10 or newer (`python3 --version`). On Windows the command is `python`.
- Git, to get the code.

```bash
git clone https://github.com/ericheflin87/Generic_Terraforming_Mars_Bot_Project_Name.git tm-bot
```

```bash
cd tm-bot
```

## Quick start: the web page

This starts a small web page on your own computer where you add and stop seats.

macOS / Linux:

```bash
TMBOT_PASSWORD=pick-a-password python3 cloud/webui.py
```

Windows (PowerShell):

```powershell
$env:TMBOT_PASSWORD = "pick-a-password"; python cloud\webui.py
```

Then:

1. Open http://localhost:8080 in a browser.
2. Log in with any username and the password you picked.
3. On the Terraforming Mars site, create a game with one extra player for each
   bot. Copy that player's link (it looks like `…/player?id=p1a2b3c…`).
4. Paste the link into the page, pick a level, and press **Add / start seat**.
5. Play your own seat as normal. The bot moves when it is its turn.

The page refreshes every 20 seconds and shows each seat's status and the last
60 lines of the log. Leave the terminal window open for as long as the game
runs; closing it stops the bot. If you start it again, it picks up every active
seat where it left off, because the game state lives on the game server.

Press Ctrl+C in the terminal to stop.

### Levels

| Level | Name | How it plays |
|---|---|---|
| 1 | Beginner | Greedy, noisy, makes frequent believable mistakes |
| 2 | Casual | Basic timing, still forgets actions and awards |
| 3 | Solid | Full heuristics, occasional mistakes |
| 4 | Strong | Card synergies, light hate-drafting, rare mistakes |
| 5 | Expert | Opponent modelling and endgame race maths |
| 6 | Stomp | No deliberate mistakes, plans each generation |

### Settings

All settings are environment variables.

| Variable | Default | Meaning |
|---|---|---|
| `TMBOT_PASSWORD` | none (required) | Password for the web page |
| `TMBOT_PORT` | `8080` | Port the web page listens on |
| `TMBOT_HOME` | `~/.local/share/tmbot` (Windows: `%LOCALAPPDATA%\tmbot`) | Where the seat list (`seats.json`) and log (`tmbot.log`) are kept |

### Things to know

- **A player link is a key to that seat.** Anyone who has it can play the seat,
  so only paste links for seats you want the bot to play.
- **The page is reachable from your local network**, not only from your own
  computer, and the password travels unencrypted over plain HTTP. That is fine
  at home. Don't expose the port to the internet without HTTPS in front of it
  (see "Running it on a server").
- **One password, one shared view.** Everyone who logs in sees and controls
  every seat.
- **Run one copy per `TMBOT_HOME`.** A second copy would play the same seats.
- **Be gentle with the public game server.** It is a donation-funded hobby
  site. The bot limits itself to one request a second in total, so many seats
  at once make every seat slower.

## Other ways to run it

### Command line, no web page

Play in the foreground until the game ends:

```bash
python3 -m tmbot play "https://terraforming-mars.herokuapp.com/player?id=pXXXX" --level 6
```

Several links can go in one command. Without `--level` it asks for each seat.

Or run it as a background service with a saved seat list:

```bash
python3 -m tmbot serve
```

```bash
python3 -m tmbot add "https://terraforming-mars.herokuapp.com/player?id=pXXXX" --level 6
```

```bash
python3 -m tmbot status
```

```bash
python3 -m tmbot remove "https://terraforming-mars.herokuapp.com/player?id=pXXXX"
```

The web page runs this same service, so use one or the other, not both.

### Docker

```bash
docker build -f cloud/Dockerfile -t tmbot .
```

```bash
docker run -d --name tmbot -p 8080:8080 -e TMBOT_PASSWORD=pick-a-password -v tmbot-data:/data tmbot
```

Then open http://localhost:8080. The `tmbot-data` volume keeps the seat list
and log across restarts.

### Windows app

`winapp/tmbot_gui.py` is a double-click window around the same engine:

```powershell
python winapp\tmbot_gui.py
```

## Running it on a server

`cloud/deploy_gcp.sh` puts the web page on a Google Cloud free-tier VM with
HTTPS (via Caddy) at an automatic `sslip.io` address. It needs the `gcloud`
tool, logged in, with a project selected:

```bash
TMBOT_PASSWORD=pick-a-password ./cloud/deploy_gcp.sh
```

To use your own domain instead, point a DNS record for a subdomain at the VM's
IP address and put that name in `/etc/caddy/Caddyfile` on the VM in place of
the `sslip.io` one. Caddy fetches the certificate itself.

Before sharing the address beyond people you trust, note the limits under
"Things to know": one shared password, and every visitor controls every seat.

## What the bot will and won't do

- It only plays seats whose links you give it. It never creates or joins games.
- It never uses "Undo".
- Each bot seat plays for itself, with no teaming between bots.

## Repository layout

| Path | Contents |
|---|---|
| `tmbot/` | The bot: API client, move builder, evaluator, seat runner, service |
| `cloud/` | Web page, Dockerfile, systemd unit and Google Cloud deploy script |
| `winapp/` | Windows GUI |
| `data/` | Card data, tier scores, play-style statistics and game replays |
| `rules/` | Rules digests for each expansion, loaded at the start of a game |
| `tests/` | Unit tests, plus bot-vs-bot benchmarks that need a local game server |
| `tools/`, `bin/` | Data export scripts and service start/stop/watchdog scripts |

## Development

Unit tests need `pytest`:

```bash
python3 -m pytest tests
```

Three tests in `tests/test_city2.py` read a game archive under `archives/`,
which is not kept in the repository, so they fail on a fresh clone.

More background:

- `DESIGN.md`: how the game site's API works and how the bot is built.
- `DEVLOG.md`: build status, tournament results and dated change notes.
- `HANDOFF.md`: operating notes for whoever runs the bot for Eric's games.
- `META.md`, `FAN_STRATEGY.md`, `STRATEGY_RESEARCH.md`, `ERIC_STYLE.md`:
  strategy research behind the evaluator.
- `LESSONS_*.md`, `PLAYER_NOTES.md`: post-game reviews.
