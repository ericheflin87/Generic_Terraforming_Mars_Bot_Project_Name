#!/bin/bash
# Idempotent: start the service and the watchdog if they are not running.
# Safe under concurrent calls (serve.lock + watchdog.lock flocks).
cd "$(dirname "$0")/.."
H=${TMBOT_HOME:-$HOME/.local/share/tmbot}; mkdir -p "$H"
bin/tmbot-start.sh >/dev/null
if ! { [ -f "$H/watchdog.pid" ] && kill -0 "$(cat "$H/watchdog.pid")" 2>/dev/null; }; then
  nohup python3 bin/tmbot-watchdog.py >> "$H/watchdog.out" 2>&1 &
  sleep 0.3
fi
