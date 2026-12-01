#!/usr/bin/env bash
# Bench hook for tools/ratfire2/window.sh (BENCH_SCRIPT): one configuration's short production fixtures.
#   1. greedy 16 Ki coding and struct, 1 and 6 concurrent, 3 turns, texts kept, per-agent canaries (session isolation)
#   2. seeded sampling (temperature 0.7, seed 4242), 6 concurrent coding, 1 turn, texts kept, canaries
# Usage: perf-bench.sh <tag> <outdir>
set -u
TAG=$1; OUT=$2; HOST=${HOST:-root@192.168.133.3}; URL=${URL:-http://192.168.133.3:18081}
HERE=$(cd "$(dirname "$0")" && pwd); LOAD="$HERE/../inkling2-load/inkling2-load"
timeout 1500 "$LOAD" run --run-id rf3win --endpoint "$URL" --model inkling-2-mini --cells 1x16Ki 6x16Ki --mix homog:coding homog:struct \
  --turns 3 --keep-text --canary --calibrate --gpu "ssh:$HOST" --out "$OUT/$TAG/greedy"
echo "greedy rc=$?"
timeout 900 "$LOAD" run --run-id rf3samp --endpoint "$URL" --model inkling-2-mini --cells 6x16Ki --mix homog:coding --turns 1 \
  --temperature 0.7 --extra-body '{"seed": 4242}' --keep-text --canary --gpu "ssh:$HOST" --out "$OUT/$TAG/sampled"
echo "sampled rc=$?"
