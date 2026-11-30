#!/usr/bin/env bash
# Code-edit qualification for several seeds against whatever serves the endpoint. Usage: codeedit-seeds.sh <tag> <outdir> ; SEEDS env
set -u
TAG=$1; OUT=$2; HERE=$(cd "$(dirname "$0")" && pwd)
for s in ${SEEDS:-2001 2002}; do
  timeout 1500 python3 "$HERE/../inkling2-quality/inkling2-quality" run --endpoint http://192.168.133.3:18081 --served-model inkling-2-mini --kv nvfp4 \
    --profile full3 --tests codeedit --context 32K,128K --split qualification --seed $s --out "$OUT/codeedit-$TAG-s$s"
  echo "seed $s rc=$?"
done
