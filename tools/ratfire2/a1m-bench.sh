#!/usr/bin/env bash
# Bench hook for window.sh (tags a1m, a1m-b). a1m: checkpoint parity cold, quality screen, 256K needle, 4x256Ki load probe.
# a1m-b: checkpoint parity warm on a fresh engine, then compare. Usage: a1m-bench.sh <tag> <outdir>
set -u
TAG=$1; OUT=$2; HOST=${HOST:-root@192.168.133.3}; URL=http://192.168.133.3:18081
HERE=$(cd "$(dirname "$0")" && pwd); Q="$HERE/../inkling2-quality/inkling2-quality"; LOAD="$HERE/../inkling2-load/inkling2-load"
R() { local i rc; for i in 1 2 3; do ssh -n -o BatchMode=yes -o ConnectTimeout=15 "$HOST" "$@"; rc=$?; [ $rc -ne 255 ] && return $rc; sleep 5; done; return 255; }   # retry only connection failures (255)
SRC=/tmp/rf2-src/src/models/inkling2/session.cpp
P="python3 /root/ratfire-ckpt-parity.py --src $SRC --chars 120000 --mode msgs"
case $TAG in
  a1m)
    R "$P --phase cold --out /root/rf2-pc-cold.json"
    timeout 3000 python3 "$Q" run --endpoint $URL --served-model inkling-2-mini --kv nvfp4 --profile full2 --tests needle,crossfile,toolcall,codeedit --context 32K,128K --split development --seed 101 --out "$OUT/quality-A"
    echo "quality rc=$?"
    timeout 900 python3 "$Q" run --endpoint $URL --served-model inkling-2-mini --kv nvfp4 --profile full2 --tests needle --context 256K --max-context 262144 --split development --seed 101 --out "$OUT/needle256-A"
    echo "needle256 rc=$?"
    timeout 1200 "$LOAD" run --run-id rf2-4x256 --endpoint $URL --model inkling-2-mini --cells 4x256Ki --mix homog:coding --turns 1 --calibrate --gpu "ssh:$HOST" --out "$OUT/load-4x256"
    echo "load rc=$?";;
  a1m-b)
    R "$P --phase warm --out /root/rf2-pc-warm.json; python3 /root/ratfire-ckpt-parity.py --compare /root/rf2-pc-cold.json /root/rf2-pc-warm.json"
    echo "parity rc=$?";;
esac
