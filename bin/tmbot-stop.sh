#!/bin/bash
# Stop every tmbot serve process for this user (pidfile + orphans). Does not stop the watchdog.
H=${TMBOT_HOME:-$HOME/.local/share/tmbot}
stopped=
if [ -f "$H/tmbot.pid" ]; then
  pid=$(cat "$H/tmbot.pid")
  if kill "$pid" 2>/dev/null; then stopped=1; fi
fi
for pid in $(pgrep -u "$(id -u)" -f "python3 -m tmbot serve" 2>/dev/null); do
  kill "$pid" 2>/dev/null && stopped=1
done
sleep 1
for pid in $(pgrep -u "$(id -u)" -f "python3 -m tmbot serve" 2>/dev/null); do
  kill -9 "$pid" 2>/dev/null
done
rm -f "$H/tmbot.pid"
[ -n "$stopped" ] && echo stopped || echo "not running"
