#!/usr/bin/env bash
# Bench hook for tools/ratfire2/window.sh (BENCH_SCRIPT), long context, checkpoints and capacity. Tags (exp ids):
#   <c>-l    checkpoint parity cold phase; 4 concurrent coding sessions of ~0.88 x 262,144 (fits every config's pool):
#            drafter acceptance and speed at depth
#   <c>-lb   (a fresh engine) checkpoint parity warm phase and compare; with CAP=1 in the tag's env (tag ends -lbc) four
#            concurrent sessions of ~0.97 x 262,144 (about 1.02M positions live): the 4 x 256 Ki guarantee
# Usage: long-bench.sh <tag> <outdir>
set -u
TAG=$1; OUT=$2; HOST=${HOST:-root@192.168.133.3}; URL=${URL:-http://192.168.133.3:18081}
HERE=$(cd "$(dirname "$0")" && pwd); LOAD="$HERE/../inkling2-load/inkling2-load"
R() { local i rc; for i in 1 2 3; do ssh -n -o BatchMode=yes -o ConnectTimeout=15 "$HOST" "$@"; rc=$?; [ $rc -ne 255 ] && return $rc; sleep 5; done; return 255; }
LOG='L=$(ls -t /var/lib/inkling2-rtx/.cache/basalt/*/engine.log | head -1)'
SRC=/tmp/rf2-src/src/models/inkling2/session.cpp
P="python3 /root/ratfire-ckpt-parity.py --src $SRC --chars 120000 --mode msgs"
base=${TAG%-l*}
R "$LOG; grep -a 'KV pool:\|card plan' \$L | head -2"
case $TAG in
  *-l)
    R "$P --phase cold --out /root/rf3-pc-$base-cold.json"; echo "parity cold rc=$?"
    timeout 1500 "$LOAD" run --run-id rf3-4x230 --endpoint "$URL" --model inkling-2-mini --cells 4x256Ki --mix homog:coding --turns 1 \
      --fill 0.88 --max-tokens 512 --keep-text --canary --calibrate --gpu "ssh:$HOST" --out "$OUT/$TAG/load-4x230"
    echo "4x230 rc=$?";;
  *-lb|*-lbc)
    R "$P --phase warm --out /root/rf3-pc-$base-warm.json; python3 /root/ratfire-ckpt-parity.py --compare /root/rf3-pc-$base-cold.json /root/rf3-pc-$base-warm.json"
    echo "parity compare rc=$?"
    case $TAG in *-lbc)
      timeout 1800 "$LOAD" run --run-id rf3-4x254 --endpoint "$URL" --model inkling-2-mini --cells 4x256Ki --mix homog:coding --turns 1 \
        --fill 0.97 --max-tokens 256 --canary --calibrate --gpu "ssh:$HOST" --out "$OUT/$TAG/load-4x254"
      echo "4x254 rc=$?";;
    esac;;
esac
R "$LOG; grep -a 'KV pool: \|no room\|waits for\|left VRAM' \$L | tail -20"
