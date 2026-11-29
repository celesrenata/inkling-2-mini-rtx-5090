#!/usr/bin/env bash
# GPU session 4: patch 0026 (park a slot's conversation on reuse). Stops qwen27b, starts it at the end.
# P1 (exactness): batch_identity with the conversation cache on -> IDENTICAL, and parks happen.        ~5 min
# P2 (retention): the S4 replay again (busiest 120 min, speed 2), parking on, quantum 4096; hypothesis: reuse rises
#     from 37.9% toward the window's 46.8% ideal; parks and restores appear in the log.                ~60 min
set -u
export PATH=/run/current-system/sw/bin:$PATH
K=${K:?store path of the 0026 build}
PY=/nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
LOCK=/run/arcane-gpu/5090.lock
PORT=18090
OUT=/home/celes/inkling-evidence/session4/$(date +%F)
FIX=/home/celes/inkling-evidence/ws-b/2026-11-29-nvfp4f6/fixtures
REPLAY=/home/celes/inkling-workload-private/replay-1125/replay.jsonl
export BASALT_NVFP4_WRITER=f6 BASALT_NVFP4_READER=d1 BASALT_PROMPT_QUANTUM=4096
mkdir -p $OUT
LOG=$OUT/session.log
say() { echo "$(date -Is) $*" | tee -a $LOG; }
systemctl stop qwen27b.service
SRV=; SMI=
trap 'kill $SMI $SRV 2>/dev/null; say "restarting qwen27b"; systemctl start qwen27b.service' EXIT
{ sha256sum $K/bin/basalt; env | grep ^BASALT_; date -Is; } > $OUT/provenance.txt
exec 9>$LOCK; flock --exclusive 9
nvidia-smi --query-gpu=timestamp,power.draw,memory.used,temperature.gpu,utilization.gpu --format=csv -l 2 > $OUT/gpu.csv 2>&1 &
SMI=$!
PARK="--conversation-cache-mib 24576 --conversation-cache-slots 48 --prompt-cache 32 --checkpoint-pool-mib 8192"
mkdir -p $OUT/p1-logs
timeout 1800 $PY $K/tools/batch_identity.py $K/bin/basalt --model $PACK --slots 1,2,4 --fixtures $FIX --tokens 512 \
  --out $OUT/p1.json --log-dir $OUT/p1-logs -- --kv nvfp4 $PARK > $OUT/p1.txt 2>&1
say "P1 exit $?: $(grep -o IDENTICAL $OUT/p1.txt | wc -l) IDENTICAL $(grep -o DIFFERS $OUT/p1.txt | wc -l) DIFFERS; parks $(cat $OUT/p1-logs/*.log | grep -c "idle conversation.*to RAM"), restores $(cat $OUT/p1-logs/*.log | grep -c "conversation cache: restored")"
(cd $K && exec $PY -m serve.server --engine-bin $K/bin/basalt --model $PACK --alias inkling --host 127.0.0.1 --port $PORT \
   --parallel 4 --max-context 163840 --kv nvfp4 $PARK) > $OUT/server-p2.log 2>&1 &
SRV=$!
for i in $(seq 1 180); do $PY -c "import urllib.request as u; u.urlopen('http://127.0.0.1:$PORT/health', timeout=3)" 2>/dev/null && break; sleep 5; done
timeout 4500 $PY /home/celes/replay.py --replay $REPLAY --endpoint http://127.0.0.1:$PORT --model inkling --window-minutes 120 \
  --speed 2 --max-tokens-cap 512 --out $OUT/p2-replay > $OUT/p2-replay.txt 2>&1
say "P2 replay exit $?: $(grep -E '"reuse"' $OUT/p2-replay/summary.json | head -2 | tr -d '\n ') parks $(grep -c 'idle conversation.*to RAM' $OUT/server-p2.log) restores $(grep -c 'conversation cache: restored' $OUT/server-p2.log)"
say "session done"
