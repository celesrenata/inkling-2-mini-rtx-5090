#!/usr/bin/env bash
# B-series for NVFP4 f6 (ledger P3-1a/P3-1d; plans in docs/ws-b-concurrency.md section 5): B0 parity, B4 capacity, B1
# batch identity. Hypotheses: (B0) the f6 writer and NVFP4 decode/prompt paths match the CPU reference on this exact
# binary; (B4) four slots hold 4 x (128K prompt + 32K output) = 655,360 positions; (B1) every slot's greedy tokens, alone
# and together, equal a one-slot engine's at 1, 2, 4 and 8 slots, with and without speculation.
# Stop conditions: B0 FAIL stops everything (later steps trust it); each step has a timeout; no retries.
# Run as root (lease):  sudo systemd-run --unit=b-series bash <repo>/tools/inkling2-gpu/b-series-nvfp4f6.sh
set -u
export PATH=/run/current-system/sw/bin:$PATH
K=/nix/store/70ss1vdl4icxwsqcclgcla1prnp9fiqy-basalt-inkling2-kivi-tests-0.5.7   # binary full3 qualified f6 on
PY=/nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
LOCK=/run/arcane-gpu/5090.lock
OUT=/home/celes/inkling-evidence/ws-b/$(date +%F)-nvfp4f6
STEPS=${STEPS:-"b0 b4 b1"}   # e.g. --setenv=STEPS=b1 to rerun one step
has() { [[ " $STEPS " == *" $1 "* ]]; }
export BASALT_NVFP4_WRITER=f6 BASALT_NVFP4_READER=d1   # as full3's nvfp4-f6 item (f16 prompt attention, the default)
mkdir -p $OUT
LOG=$OUT/b-series.log
say() { echo "$(date -Is) $*" | tee -a $LOG; }
gpu() { flock --exclusive --nonblock $LOCK timeout "$@"; }   # fail fast if Qwen or anything else holds the lease

{ sha256sum $K/bin/basalt $K/bin/inkling2_kv_nvfp4_parity $K/tools/batch_identity.py $PACK; env | grep ^BASALT_;
  nvidia-smi --query-gpu=name,driver_version,power.limit --format=csv,noheader; date -Is; } >> $OUT/provenance.txt
nvidia-smi --query-gpu=timestamp,power.draw,memory.used,temperature.gpu,utilization.gpu --format=csv -l 5 > $OUT/gpu.csv 2>&1 &
SMI=$!; trap 'kill $SMI 2>/dev/null' EXIT
say "start (out $OUT, steps $STEPS)"

if has b0; then
# B0: NVFP4 parity with the f6 writer, extended cases (shipped-writer checks run too)
gpu 1200 $K/bin/inkling2_kv_nvfp4_parity --extended --writer f6 > $OUT/b0-parity.txt 2>&1
rc=$?; echo "exit=$rc" >> $OUT/b0-parity.txt; say "B0 parity exit $rc"
[ $rc -eq 0 ] || { say "B0 FAIL: stopping"; exit 1; }
fi

# B4: capacity from real starts (startup lines only, no requests)
cap() {  # tag, kv, then engine args
  local tag=$1 kv=$2; shift 2
  printf 'QUIT\n' | gpu 300 $K/bin/basalt --serve --model $PACK --gpu 0 --kv $kv --ppl-out /dev/null "$@" > $OUT/cap-$tag.raw 2>&1
  local rc=$?; grep -E 'card plan|KV pool|ERR|rror|needs a KV pool' $OUT/cap-$tag.raw > $OUT/cap-$tag.txt
  echo "exit=$rc" >> $OUT/cap-$tag.txt; say "B4 $tag exit $rc: $(grep -m1 'KV pool' $OUT/cap-$tag.txt)"
}
if has b4; then
for N in 1 2 4 8 16; do cap slots$N nvfp4 --max-context 1048576 --batch $N; done
cap slots4-spec1 nvfp4 --max-context 1048576 --batch 4 --spec 1
cap slots4-ctx160k nvfp4 --max-context 163840 --batch 4      # 128K prompt + 32K output per slot: does it start?
cap slots4-ctx160k-fp8 fp8 --max-context 163840 --batch 4   # fallback profile, same question
fi

if has b1; then
# B1: batch identity. Long unaligned fixtures so prompt chunks and decode cross 128-token groups.
FIX=$OUT/fixtures; mkdir -p $FIX
P=$K/data/bench/inkling2/prefill.ids
cut_ids() { tr ',' '\n' < $P | sed -n "$1,$2p" | paste -sd, - ; }
cut_ids 1 2557 > $FIX/conv.ids; cut_ids 3001 8193 > $FIX/struct.ids; cut_ids 9001 9100 > $FIX/prose.ids
for SPEC in "" "--spec 1"; do
  TAG=bi${SPEC:+-spec1}; mkdir -p $OUT/$TAG-logs
  gpu 2400 $PY $K/tools/batch_identity.py $K/bin/basalt --model $PACK --slots 1,2,4,8 --fixtures $FIX --tokens 512 \
    --out $OUT/$TAG.json --log-dir $OUT/$TAG-logs -- --kv nvfp4 $SPEC > $OUT/$TAG.txt 2>&1
  rc=$?; echo "exit=$rc" >> $OUT/$TAG.txt
  say "B1 $TAG exit $rc: $(grep -c IDENTICAL $OUT/$TAG.txt) IDENTICAL, $(grep -c DIFFERS $OUT/$TAG.txt) DIFFERS"
done
gpu 900 $K/bin/basalt --model $PACK --gpu 0 --batch 4 --kv nvfp4 --tokens-file $FIX/struct.ids --max-new 600 \
  --diag-batch-check > $OUT/diag-batch.txt 2>&1
rc=$?; echo "exit=$rc" >> $OUT/diag-batch.txt; say "B1 diag-batch-check exit $rc: $(grep 'batch check:' $OUT/diag-batch.txt)"
fi
say "done ($STEPS)"
