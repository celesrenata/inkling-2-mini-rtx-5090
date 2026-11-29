#!/usr/bin/env bash
# GPU session 2 on NVFP4 f6 (build 0001..0006, 0010..0024). Runs only after the Qwen screening finished; stops
# qwen27b for the session and starts it again at the end. Each step is bounded and logged; no retries.
#  S1 parking exactness (hypothesis: park + restore == cold read), fp8 and nvfp4 f6        ~5 min
#  S2 prefill stall (hypothesis: a ~120K prefill stalls the other slots' decoding)          ~3 min
#  S3 concurrency cells D-9 (1x57K, 4x57K, 4x119K, 4x128K, 10-request burst)                 ~25 min
#  S4 parking replay, busiest 120 min at speed 2 (hypothesis: reuse within 3 pp of ideal)   ~60 min
# Run as root: systemd-run --unit=session2 bash <this>   (STEPS="s1 s2 s3 s4" to select)
set -u
export PATH=/run/current-system/sw/bin:$PATH
STEPS=${STEPS:-"s1 s2 s3 s4"}
has() { [[ " $STEPS " == *" $1 "* ]]; }
K=/nix/store/rwh2qgaydq0926df7jhkx92fcha1ywbs-basalt-inkling2-kivi-tests-0.5.7
PY=/nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
LOCK=/run/arcane-gpu/5090.lock
PORT=18090
OUT=/home/celes/inkling-evidence/session2/$(date +%F)
LOAD=/home/celes/il/inkling2-load
REPLAY=/home/celes/inkling-workload-private/replay-1125/replay.jsonl
export BASALT_NVFP4_WRITER=f6 BASALT_NVFP4_READER=d1
mkdir -p $OUT
LOG=$OUT/session.log
say() { echo "$(date -Is) $*" | tee -a $LOG; }
while systemctl is-active --quiet qwen-screen.service; do sleep 60; done
say "qwen screening done; stopping qwen27b for the session"
systemctl stop qwen27b.service
trap 'kill $SMI $SRV 2>/dev/null; say "restarting qwen27b"; systemctl start qwen27b.service' EXIT
SRV=
{ sha256sum $K/bin/basalt $PACK /home/celes/park_exact.py /home/celes/prefill_stall.py /home/celes/replay.py; env | grep ^BASALT_; date -Is; } > $OUT/provenance.txt
exec 9>$LOCK; flock --exclusive 9
nvidia-smi --query-gpu=timestamp,power.draw,memory.used,temperature.gpu,utilization.gpu --format=csv -l 2 > $OUT/gpu.csv 2>&1 &
SMI=$!
serve() {  # tag, extra engine words
  local tag=$1; shift
  (cd $K && exec $PY -m serve.server --engine-bin $K/bin/basalt --model $PACK --alias inkling --host 127.0.0.1 --port $PORT \
     --parallel 4 --max-context 163840 --kv nvfp4 "$@") > $OUT/server-$tag.log 2>&1 &
  SRV=$!
  for i in $(seq 1 180); do $PY -c "import urllib.request as u; u.urlopen('http://127.0.0.1:$PORT/health', timeout=3)" 2>/dev/null && { say "server $tag up"; return 0; }; sleep 5; done
  say "server $tag did not come up"; return 1
}
stop() { kill $SRV 2>/dev/null; wait $SRV 2>/dev/null; SRV=; sleep 5; }

if has s1; then
  for kv in fp8 nvfp4; do
    timeout 900 $PY /home/celes/park_exact.py $K/bin/basalt $PACK $K/data/bench/inkling2/prefill.ids $kv > $OUT/s1-park-$kv.txt 2>&1
    say "S1 park $kv exit $?: $(grep PARK_EXACT $OUT/s1-park-$kv.txt)"
  done
fi
if has s2; then
  serve s2 && timeout 900 $PY /home/celes/prefill_stall.py http://127.0.0.1:$PORT > $OUT/s2-prefill-stall.json 2>&1
  say "S2 prefill stall exit $?: $(tr -d '\n' < $OUT/s2-prefill-stall.json | cut -c1-300)"
  stop
fi
if has s3; then
  serve s3
  cell() {  # tag, cell, fill, mix
    timeout 1500 $PY $LOAD run --endpoint http://127.0.0.1:$PORT --model inkling --cells $2 --fill $3 --mix $4 --turns 2 \
      --calibrate --max-tokens 512 --temperature 0 --gpu off --out $OUT/s3-$1 --run-id $1 > $OUT/s3-$1.txt 2>&1
    say "S3 $1 ($2 fill $3 $4) exit $?: $(grep -E 'ok [0-9]+/' $OUT/s3-$1.txt | head -1)"
  }
  cell 1x57k 1x96Ki 0.6 homog:coding
  cell 4x57k 4x96Ki 0.6 homog:coding
  cell 4x119k 4x160Ki 0.73 homog:coding
  cell 4x128k 4x160Ki 0.8 homog:coding
  cell burst10 10x32Ki 0.6 hetero
  grep -E "KV pool|room|out of" $OUT/server-s3.log | head -20 > $OUT/s3-pool-lines.txt
  stop
fi
if has s4; then
  serve s4 --conversation-cache-mib 24576 --conversation-cache-slots 48 --prompt-cache 32 --checkpoint-pool-mib 8192
  timeout 4500 $PY /home/celes/replay.py --replay $REPLAY --endpoint http://127.0.0.1:$PORT --model inkling --window-minutes 120 \
    --speed 2 --max-tokens-cap 512 --out $OUT/s4-replay > $OUT/s4-replay.txt 2>&1
  say "S4 replay exit $?: $(grep -E '"reuse"' $OUT/s4-replay/summary.json | head -2 | tr -d '\n ')"
  grep -ciE "park|left VRAM" $OUT/server-s4.log > $OUT/s4-park-count.txt
  stop
fi
say "session done"
