#!/usr/bin/env bash
# Workload replay on NVFP4 f6 (0023 build): the busiest 30 min of a recorded day, real time, open loop.
# Hypothesis: with 4 slots at 163,840 positions and the prompt cache on, Basalt serves the recorded window without
# capacity errors and reuses >= Qwen's recorded share of prompt tokens on the same requests. Bounded: one window
# (WINDOW minutes at SPEED), output capped (CAP tokens). Run as root: systemd-run --unit=replay bash <this> [tag]
set -u
export PATH=/run/current-system/sw/bin:$PATH
TAG=${1:-base}
K=/nix/store/nwhah35py2xxpm7mgrg6xd126a9fi5g6-basalt-inkling2-kivi-tests-0.5.7
PY=/nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
REPLAY=/home/celes/inkling-workload-private/replay-1125/replay.jsonl
LOCK=/run/arcane-gpu/5090.lock
PORT=18090
WINDOW=${WINDOW:-30} SPEED=${SPEED:-1} CAP=${CAP:-512} PARALLEL=${PARALLEL:-4} CTX=${CTX:-163840}
ENGINE_EXTRA=${ENGINE_EXTRA:-}
OUT=/home/celes/inkling-evidence/replay/$(date +%F)-nvfp4f6-$TAG
export BASALT_NVFP4_WRITER=f6 BASALT_NVFP4_READER=d1
mkdir -p $OUT
LOG=$OUT/run.log
say() { echo "$(date -Is) $*" | tee -a $LOG; }
{ sha256sum $K/bin/basalt $PACK /home/celes/replay.py; echo "WINDOW=$WINDOW SPEED=$SPEED CAP=$CAP PARALLEL=$PARALLEL CTX=$CTX ENGINE_EXTRA=$ENGINE_EXTRA";
  env | grep ^BASALT_; date -Is; } > $OUT/provenance.txt
exec 9>$LOCK; flock --exclusive --nonblock 9 || { say "lease held: abort"; exit 3; }
nvidia-smi --query-gpu=timestamp,power.draw,memory.used,temperature.gpu,utilization.gpu --format=csv -l 2 > $OUT/gpu.csv 2>&1 &
SMI=$!
(cd $K && exec $PY -m serve.server --engine-bin $K/bin/basalt --model $PACK --alias inkling --host 127.0.0.1 --port $PORT \
   --parallel $PARALLEL --max-context $CTX --kv nvfp4 $ENGINE_EXTRA) > $OUT/server.log 2>&1 &
SRV=$!
trap 'kill $SMI $SRV 2>/dev/null' EXIT
for i in $(seq 1 180); do $PY -c "import urllib.request as u; u.urlopen('http://127.0.0.1:$PORT/health', timeout=3)" 2>/dev/null && break; sleep 5; done
say "server up; replay start"
$PY /home/celes/replay.py --replay $REPLAY --endpoint http://127.0.0.1:$PORT --model inkling --window-minutes $WINDOW \
  --speed $SPEED --max-tokens-cap $CAP --out $OUT > $OUT/replay.txt 2>&1
say "replay exit $?"
grep -E "KV pool|checkpoint pool" $OUT/server.log | head -3 >> $LOG
say "done"
