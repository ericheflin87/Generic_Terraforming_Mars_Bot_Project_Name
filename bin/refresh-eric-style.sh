#!/usr/bin/env bash
# Re-pull game logs for seats in ~/.local/share/tmbot/seats.json and rebuild data/eric_style.json
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m tmbot.eric_style "$@"
