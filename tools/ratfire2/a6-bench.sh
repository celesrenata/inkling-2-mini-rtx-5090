#!/usr/bin/env bash
# Bench hook for the 6-slot oversubscription test.
set -u
TAG=$1; OUT=$2; HOST=${HOST:-root@192.168.133.3}; URL=http://192.168.133.3:18081
HERE=$(cd "$(dirname "$0")" && pwd); LOAD="$HERE/../inkling2-load/inkling2-load"
R() { local i rc; for i in 1 2 3; do ssh -n -o BatchMode=yes -o ConnectTimeout=15 "$HOST" "$@"; rc=$?; [ $rc -ne 255 ] && return $rc; sleep 5; done; return 255; }
LOG='L=$(ls -t /var/lib/inkling2-rtx/.cache/basalt/*/engine.log | head -1)'
R "$LOG; grep -a 'KV pool\|card plan' \$L | tail -2"
# 1. throughput at 16 Ki: 4 and 6 concurrent
timeout 1500 "$LOAD" run --run-id rf2win --endpoint $URL --model inkling-2-mini --cells 4x16Ki 6x16Ki --mix homog:coding homog:struct --turns 3 --calibrate --gpu "ssh:$HOST" --out "$OUT/fix16"
echo "fix16 rc=$?"
# 2. six long sessions that fit the pool together (6 x ~150k)
timeout 1500 "$LOAD" run --run-id rf2-6x200 --endpoint $URL --model inkling-2-mini --cells 6x200Ki --mix homog:coding --turns 1 --fill 0.75 --max-tokens 256 --calibrate --gpu "ssh:$HOST" --out "$OUT/load-6x200"
echo "6x200 rc=$?"
# 3. deliberate overflow: six sessions of ~183k (1.1M positions wanted, more than the pool)
timeout 1800 "$LOAD" run --run-id rf2-6x256 --endpoint $URL --model inkling-2-mini --cells 6x256Ki --mix homog:coding --turns 1 --fill 0.70 --max-tokens 256 --calibrate --gpu "ssh:$HOST" --out "$OUT/load-6x256"
echo "6x256 rc=$?"
R "$LOG; grep -a 'KV pool: slot\|KV pool: every\|no room' \$L | tail -20"
