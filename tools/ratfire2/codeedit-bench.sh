#!/usr/bin/env bash
# Bench hook: 16 Ki fixtures (greedy, outputs kept) and the qualification code-edit set (seed 2000)
set -u
TAG=$1; OUT=$2; HERE=$(cd "$(dirname "$0")" && pwd); URL=http://192.168.133.3:18081
timeout 1500 "$HERE/../inkling2-load/inkling2-load" run --run-id rf2win --endpoint $URL --model inkling-2-mini --cells 1x16Ki 4x16Ki --mix homog:coding homog:struct --turns 3 --keep-text --calibrate --gpu off --out "$OUT/fix16-$TAG"
echo "fixtures rc=$?"
timeout 1500 python3 "$HERE/../inkling2-quality/inkling2-quality" run --endpoint $URL --served-model inkling-2-mini --kv nvfp4 --profile full3 --tests codeedit --context 32K,128K --split qualification --seed 2000 --out "$OUT/qual-codeedit-$TAG"
echo "codeedit rc=$?"
