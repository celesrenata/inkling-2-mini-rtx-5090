#!/usr/bin/env bash
# Bench hook for window.sh: short qualification (full3 toolcall + codeedit, 32K/128K, qualification split seed 2000)
set -u
TAG=$1; OUT=$2; HERE=$(cd "$(dirname "$0")" && pwd)
timeout 3000 python3 "$HERE/../inkling2-quality/inkling2-quality" run --endpoint http://192.168.133.3:18081 --served-model inkling-2-mini \
  --kv nvfp4 --profile full3 --tests toolcall,codeedit --context 32K,128K --split qualification --seed 2000 --out "$OUT/qual-$TAG"
echo "qual rc=$?"
