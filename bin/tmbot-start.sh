#!/bin/bash
# Start the background service if it is not already running (safe to call repeatedly).
# Real single-instance guarantee is the flock inside `python3 -m tmbot serve`.
cd "$(dirname "$0")/.."
H=${TMBOT_HOME:-$HOME/.local/share/tmbot}; mkdir -p "$H"
if [ -f "$H/tmbot.pid" ] && kill -0 "$(cat "$H/tmbot.pid")" 2>/dev/null; then
  echo "already running"
  exit 0
fi
nohup python3 -m tmbot serve >> "$H/service.out" 2>&1 &
echo "started pid $!"
sleep 0.4
if [ -f "$H/tmbot.pid" ] && kill -0 "$(cat "$H/tmbot.pid")" 2>/dev/null; then
  exit 0
fi
# Orphan may still hold serve.lock — adopt it into the pidfile
orphan=$(pgrep -u "$(id -u)" -f "python3 -m tmbot serve" | head -n1)
if [ -n "$orphan" ] && kill -0 "$orphan" 2>/dev/null; then
  echo "$orphan" > "$H/tmbot.pid"
  echo "adopted orphan pid $orphan"
  exit 0
fi
echo "start failed" >&2
exit 1
