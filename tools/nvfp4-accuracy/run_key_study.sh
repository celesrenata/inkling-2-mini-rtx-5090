#!/usr/bin/env bash
# One-command reproduction of the WS-D P7-3 NVFP4 key study (CPU only).  Usage: run_key_study.sh DUMP_DIR [OUT_DIR] [JOBS]
# DUMP_DIR: a copy of the patch-0010 dump (manifest.json + visit*_{k,v,q}.f16 ...), e.g. scp of esnixi:/home/celes/inkling-evidence/nvfp4-accuracy/dump32k
set -euo pipefail
DUMP="${1:?usage: run_key_study.sh DUMP_DIR [OUT_DIR] [JOBS]}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OUT="${2:-$ROOT/results/$(date +%F)-nvfp4-key-study}"
JOBS="${3:-8}"
mkdir -p "$OUT"
cd "$ROOT/tools/nvfp4-accuracy"
uv run --with numpy python key_study.py --selftest 2>&1 | tee "$OUT/selftest.log"
uv run --with numpy python key_study.py --run --report --dump "$DUMP" --out "$OUT" --jobs "$JOBS" 2>&1 | tee "$OUT/run.log"
