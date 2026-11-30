#!/usr/bin/env bash
# Wait until the production unit has at most N starts in the last 10 minutes. Exit 1 on timeout (no fall-through).
# Usage: wait-starts.sh N [max_seconds]
N=${1:?}; MAX=${2:-1200}; HOST=${HOST:-root@192.168.133.3}; t0=$(date +%s)
while :; do
  n=$(ssh -n -o BatchMode=yes -o ConnectTimeout=10 "$HOST" 'journalctl -u inkling2-rtx --since "-10min" -o cat --no-pager | grep -c "^Starting "')
  echo "$(date +%T) starts=$n"; [ -n "$n" ] && [ "$n" -le "$N" ] && exit 0
  [ $(( $(date +%s) - t0 )) -ge "$MAX" ] && { echo "timed out waiting for start-limit headroom"; exit 1; }
  sleep 20
done
