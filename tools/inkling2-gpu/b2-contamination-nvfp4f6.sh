#!/usr/bin/env bash
# B2 cross-session contamination on NVFP4 f6 (docs/ws-b-concurrency.md B2). Hypothesis: no reply ever carries another
# session's secret, and a request's greedy tokens do not change when other sessions share its prefix, prompt cache on
# or off. Stop-ship rule: a single foreign secret. Bounded: 4 load runs (8 agents x 4 turns at 64Ki) + 2 exact runs.
# Run as root: sudo systemd-run --unit=b2 bash <repo>/tools/inkling2-gpu/b2-contamination-nvfp4f6.sh
set -u
export PATH=/run/current-system/sw/bin:$PATH
K=/nix/store/70ss1vdl4icxwsqcclgcla1prnp9fiqy-basalt-inkling2-kivi-tests-0.5.7
PY=/nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
LOAD=/home/celes/il/inkling2-load                     # copy of tools/inkling2-load
LOCK=/run/arcane-gpu/5090.lock
PORT=18090
OUT=/home/celes/inkling-evidence/ws-b/$(date +%F)-nvfp4f6/b2
export BASALT_NVFP4_WRITER=f6 BASALT_NVFP4_READER=d1
mkdir -p $OUT
LOG=$OUT/b2.log
say() { echo "$(date -Is) $*" | tee -a $LOG; }
{ sha256sum $K/bin/basalt $PACK; (cd $(dirname $LOAD) && find . -name '*.py' -o -name inkling2-load | sort | xargs sha256sum);
  env | grep ^BASALT_; date -Is; } >> $OUT/provenance.txt
exec 9>$LOCK; flock --exclusive --nonblock 9 || { say "lease held: abort"; exit 3; }   # hold the lease for the whole run
nvidia-smi --query-gpu=timestamp,power.draw,memory.used,temperature.gpu,utilization.gpu --format=csv -l 5 > $OUT/gpu.csv 2>&1 &
SMI=$!; SRV=; trap 'kill $SMI $SRV 2>/dev/null' EXIT
say "start"

serve() {  # tag, extra engine words
  local tag=$1; shift
  (cd $K && exec $PY -m serve.server --engine-bin $K/bin/basalt --model $PACK --alias inkling --host 127.0.0.1 --port $PORT \
     --parallel 8 --max-context 65536 --kv nvfp4 "$@") > $OUT/server-$tag.log 2>&1 &
  SRV=$!
  for i in $(seq 1 180); do $PY -c "import urllib.request as u; u.urlopen('http://127.0.0.1:$PORT/health', timeout=3)" 2>/dev/null && { say "server $tag up ($*)"; return 0; }; sleep 5; done
  say "server $tag did not come up"; return 1
}
stop() { kill $SRV 2>/dev/null; wait $SRV 2>/dev/null; SRV=; sleep 5; }
load() {  # tag mix
  timeout 1500 $PY $LOAD run --endpoint http://127.0.0.1:$PORT --model inkling --cells 8x64Ki --mix $2 --turns 4 --canary --calibrate \
    --shared-prefix-chars 60000 --seed 7 --temperature 0 --max-tokens 1024 --extra-body '{"reasoning_effort":"none"}' --keep-text --gpu off --out $OUT/$1 --run-id $1 > $OUT/$1.txt 2>&1
  local rc=$?
  local s; s=$(find $OUT/$1 -name summary.json | head -1)
  $PY - "$s" "$1" <<'EOF' | tee -a $LOG
import json, sys, glob, os
s = json.load(open(sys.argv[1])) if sys.argv[1] else {}
c = s.get("canary", {})
rows = []
for f in glob.glob(os.path.join(os.path.dirname(sys.argv[1]), "**", "requests.jsonl"), recursive=True):
    rows += [json.loads(l) for l in open(f)]
ok = [r for r in rows if r.get("ok")]
later = [r for r in ok if (r.get("turn") or 0) >= 2]
cached = sum(1 for r in later if (r.get("cached_tokens") or 0) > 0)
print(f"{sys.argv[2]}: requests {len(rows)} ok {len(ok)}; foreign {c.get('requests_with_foreign_secret')} "
      f"missing-own {c.get('requests_without_own_code')}; turn>=2 with cached_tokens>0: {cached}/{len(later)}")
EOF
  say "load $1 exit $rc"
}

serve cache-on && { load on-coding homog:coding; load on-hetero hetero; }
stop
serve cache-off --prompt-cache 0 && { load off-coding homog:coding; load off-hetero hetero; }
stop

# Exact check: A alone vs A beside B that shares a long unaligned prefix (4,007 ids), prompt cache 6 and 0.
FIX=$OUT/fixtures; mkdir -p $FIX
P=$K/data/bench/inkling2/prefill.ids
ids() { tr ',' '\n' < $P | sed -n "$1"p | paste -sd, - ; }
ids 1,4007 > $FIX/conv.ids
{ ids 1,4007; ids 5001,5600; } | paste -sd, - > $FIX/struct.ids
{ ids 1,4007; ids 7001,7300; } | paste -sd, - > $FIX/prose.ids
for PC in 6 0; do
  mkdir -p $OUT/exact-pc$PC-logs
  timeout 1800 $PY $K/tools/batch_identity.py $K/bin/basalt --model $PACK --slots 1,2,4,8 --fixtures $FIX --tokens 512 \
    --out $OUT/exact-pc$PC.json --log-dir $OUT/exact-pc$PC-logs -- --kv nvfp4 --prompt-cache $PC > $OUT/exact-pc$PC.txt 2>&1
  rc=$?; echo "exit=$rc" >> $OUT/exact-pc$PC.txt
  say "exact prompt-cache $PC exit $rc: $(grep -o 'IDENTICAL' $OUT/exact-pc$PC.txt | wc -l) IDENTICAL, $(grep -o 'DIFFERS' $OUT/exact-pc$PC.txt | wc -l) DIFFERS"
done
say "done"
