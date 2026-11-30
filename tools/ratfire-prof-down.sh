#!/usr/bin/env bash
# Stop the hand-started profiled server and bring the production unit back.
set -u
kill "$(cat /root/prof/server.pid)" 2>/dev/null
for i in $(seq 1 30); do pgrep -f "/root/prof/engine.sh|nsys launch" >/dev/null || break; sleep 1; done
pkill -f "session-new=rf" 2>/dev/null
sleep 2
systemctl reset-failed inkling2-rtx 2>/dev/null
systemctl start --no-block inkling2-rtx
for i in $(seq 1 100); do sleep 3; curl -sf -m3 localhost:18081/health >/dev/null && { echo "production up after $((i*3)) s"; exit 0; }; done
echo "PRODUCTION NOT UP"; exit 1
