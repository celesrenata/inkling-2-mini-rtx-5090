#!/usr/bin/env bash
# Bench hook (tags ndkv, ndkv-b): pool line, parity cold, 16Ki fixtures, qualification code-edit, 4x216Ki load; ndkv-b: parity warm
set -u
TAG=$1; OUT=$2; HOST=${HOST:-root@192.168.133.3}; URL=http://192.168.133.3:18081
HERE=$(cd "$(dirname "$0")" && pwd); Q="$HERE/../inkling2-quality/inkling2-quality"; LOAD="$HERE/../inkling2-load/inkling2-load"
R() { local i rc; for i in 1 2 3; do ssh -n -o BatchMode=yes -o ConnectTimeout=15 "$HOST" "$@"; rc=$?; [ $rc -ne 255 ] && return $rc; sleep 5; done; return 255; }   # retry only connection failures (255)
P="python3 /root/ratfire-ckpt-parity.py --src /tmp/rf2-src/src/models/inkling2/session.cpp --chars 120000 --mode msgs"
case $TAG in
  ndkv)
    R 'L=$(ls -t /var/lib/inkling2-rtx/.cache/basalt/*/engine.log | head -1); grep -a "KV pool\|card plan" $L | tail -2'
    R "$P --phase cold --out /root/rf2-nd-cold.json"
    timeout 1500 "$LOAD" run --run-id rf2win --endpoint $URL --model inkling-2-mini --cells 1x16Ki 4x16Ki --mix homog:coding homog:struct --turns 3 --keep-text --calibrate --gpu "ssh:$HOST" --out "$OUT/fix16"
    echo "fixtures rc=$?"
    timeout 1500 python3 "$Q" run --endpoint $URL --served-model inkling-2-mini --kv nvfp4 --profile full3 --tests codeedit --context 32K,128K --split qualification --seed 2000 --out "$OUT/qual-codeedit"
    echo "codeedit rc=$?"
    timeout 1200 "$LOAD" run --run-id rf2-4x216 --endpoint $URL --model inkling-2-mini --cells 4x216Ki --mix homog:coding --turns 1 --calibrate --gpu "ssh:$HOST" --out "$OUT/load-4x216"
    echo "load rc=$?";;
  ndkv-b)
    R "$P --phase warm --out /root/rf2-nd-warm.json; python3 /root/ratfire-ckpt-parity.py --compare /root/rf2-nd-cold.json /root/rf2-nd-warm.json"
    echo "parity rc=$?";;
esac
