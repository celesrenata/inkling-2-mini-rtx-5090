#!/usr/bin/env bash
# Run a window driver once production has been idle IDLE seconds (default 180), checking every 30 s for at most MAX_WAIT
# seconds (default 3600). The driver keeps its own idle guard.  Usage: when-idle.sh <driver> [args...]
set -u
HOST=${HOST:-root@192.168.133.3}; IDLE=${IDLE:-180}; MAX_WAIT=${MAX_WAIT:-3600}; t0=$(date +%s)
while :; do
  idle=$(ssh -n -o BatchMode=yes -o ConnectTimeout=15 "$HOST" 'L=$(ls -t /var/lib/inkling2-rtx/.cache/basalt/*/engine.log | head -1); echo $(( $(date +%s) - $(stat -c %Y "$L") ))' 2>/dev/null)
  [ -n "$idle" ] && [ "$idle" -ge "$IDLE" ] && break
  [ $(( $(date +%s) - t0 )) -ge "$MAX_WAIT" ] && { echo "$(date +%T) gave up: production not idle for ${IDLE}s within ${MAX_WAIT}s"; exit 4; }
  sleep 30
done
echo "$(date +%T) idle ${idle}s; starting $*"
exec "$@"
