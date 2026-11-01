# Full-scale update P0–P6 (approved Oct 31, 2026)

## What changed
- **P0** `tmbot/archive.py` + `tmbot/runner.py`: on `phase==end`, download `end_game_log`, final `api/player`, per-gen `api/game/logs`, write `decision_journal.jsonl` under `archives/<gameId>/` (also mirrored to `%LOCALAPPDATA%\tmbot\archives` / `~/.local/share/tmbot/archives`).
- **P1** Sell Patents heavily penalized when solvent before late cash-out (~last 20%).
- **P2** Stronger pass penalty when affordable hand cards / blue actions remain; play-card bias up.
- **P3** Stronger M€-production urgency when engine is thin (esp. after gen 3).
- **P4** Milestone claims valued higher when affordable.
- **P5** Late SP menu / project_net prefer City/Greenery/Air Scrapping; Sell Patents crushed in cash-out.
- **P6** `NOTES.md` stub per archive; `python -m tmbot.archive --rebuild-notes`; keep using `python -m tmbot.eric_style --rebuild-only` offline.
- **Windows**: `fcntl` optional in `service.py` and `bin/tmbot-watchdog.py`; paths via `tmbot/paths.py` (pathlib). No stub `fcntl.py` needed.

## Defaults
Level 6 unchanged. No undo. Public create_game still refused. No changes to box seat `p435b5b060ee4` or `eric_watch.py`.
