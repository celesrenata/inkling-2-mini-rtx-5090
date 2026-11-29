#!/usr/bin/env bash
# GPU session 3: patch 0025 (BASALT_PROMPT_QUANTUM). Waits for session2 to finish, stops qwen27b, starts it at the end.
# Hypotheses: (Q1) with a quantum, decoders keep producing tokens during another slot's long prefill (max gap << 6 s);
# (Q2) tokens stay IDENTICAL (batch_identity with admissions beside running slots); (Q3) 4x128K TTFT p95 and aggregate
# decode improve or stay within 15%. Bounded: ~25 min; no retries.
set -u
export PATH=/run/current-system/sw/bin:$PATH
K=${K:?store path of the 0025 build}
PY=/nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
LOCK=/run/arcane-gpu/5090.lock
PORT=18090
OUT=/home/celes/inkling-evidence/session3/$(date +%F)
LOAD=/home/celes/il/inkling2-load
FIX=/home/celes/inkling-evidence/ws-b/2026-11-29-nvfp4f6/fixtures
export BASALT_NVFP4_WRITER=f6 BASALT_NVFP4_READER=d1
mkdir -p $OUT
LOG=$OUT/session.log
say() { echo "$(date -Is) $*" | tee -a $LOG; }
while systemctl is-active --quiet session2.service; do sleep 30; done
systemctl stop qwen27b.service
SRV=; SMI=
trap 'kill $SMI $SRV 2>/dev/null; say "restarting qwen27b"; systemctl start qwen27b.service' EXIT
{ sha256sum $K/bin/basalt; env | grep ^BASALT_; date -Is; } > $OUT/provenance.txt
exec 9>$LOCK; flock --exclusive 9
nvidia-smi --query-gpu=timestamp,power.draw,memory.used,temperature.gpu,utilization.gpu --format=csv -l 2 > $OUT/gpu.csv 2>&1 &
SMI=$!
serve() {  # tag quantum
  (cd $K && BASALT_PROMPT_QUANTUM=$2 exec $PY -m serve.server --engine-bin $K/bin/basalt --model $PACK --alias inkling \
     --host 127.0.0.1 --port $PORT --parallel 4 --max-context 163840 --kv nvfp4) > $OUT/server-$1.log 2>&1 &
  SRV=$!
  for i in $(seq 1 180); do $PY -c "import urllib.request as u; u.urlopen('http://127.0.0.1:$PORT/health', timeout=3)" 2>/dev/null && return 0; sleep 5; done
  return 1
}
stop() { kill $SRV 2>/dev/null; wait $SRV 2>/dev/null; SRV=; sleep 5; }
for q in 0 2048 4096 8192; do
  serve stall-q$q $q && timeout 600 $PY /home/celes/prefill_stall.py http://127.0.0.1:$PORT > $OUT/stall-q$q.json 2>&1
  say "Q1 quantum $q: $(tr -d '\n ' < $OUT/stall-q$q.json | cut -c1-260)"
  stop
done
for q in 2048; do
  mkdir -p $OUT/bi-q$q-logs
  BASALT_PROMPT_QUANTUM=$q timeout 1800 $PY $K/tools/batch_identity.py $K/bin/basalt --model $PACK --slots 1,2,4,8 \
    --fixtures $FIX --tokens 512 --out $OUT/bi-q$q.json --log-dir $OUT/bi-q$q-logs -- --kv nvfp4 > $OUT/bi-q$q.txt 2>&1
  say "Q2 batch_identity quantum $q exit $?: $(grep -o IDENTICAL $OUT/bi-q$q.txt | wc -l) IDENTICAL $(grep -o DIFFERS $OUT/bi-q$q.txt | wc -l) DIFFERS; interleaved reads: $(grep -c 'PP' $OUT/bi-q$q-logs/*.log 2>/dev/null | tail -1)"
done
for q in 0 4096; do
  serve cell-q$q $q
  timeout 1500 $PY $LOAD run --endpoint http://127.0.0.1:$PORT --model inkling --cells 4x160Ki --fill 0.8 --mix homog:coding \
    --turns 2 --calibrate --max-tokens 512 --temperature 0 --gpu off --out $OUT/cell-q$q --run-id q$q > $OUT/cell-q$q.txt 2>&1
  say "Q3 4x128K quantum $q: $(grep -E 'ok [0-9]+/' $OUT/cell-q$q.txt | head -1)"
  stop
done
say "session done"
