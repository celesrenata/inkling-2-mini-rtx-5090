#!/usr/bin/env bash
# kivi5i4 targeted screening (ledger section 8, KV-S1). Runs only after full3 finishes; never duplicates it.
# Hypothesis: kivi5i4 is non-inferior to fp8 on crossfile, toolcall (semantic S/U/A), codeedit and truncation T.
# Reuses full3's fp8 (reference) and fp8-rerun (noise floor): same harness clone, seed, max-context, binary and
# profile give identical prompts; compare pairs items by semantic key, so the subset pairs with full3's items.
# Stop condition: one run, hard budget 3600 s; no automatic expansion to full qualification.
# Run as the user that ran full3 (root), e.g. `sudo nohup bash run-kivi5i4-screen.sh > /tmp/k5i4.log 2>&1 &`.
set -u
Q=/home/celes/inkling-evidence/quality/full3
S=/home/celes/inkling-evidence/quality/kivi5i4-screen
R=/home/celes/f3-repo                      # the clone full3 used (harness revision in $Q/f3-rev.txt)
PY=/nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python
KIVI=/nix/store/70ss1vdl4icxwsqcclgcla1prnp9fiqy-basalt-inkling2-kivi-tests-0.5.7
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
LOCK=/run/arcane-gpu/5090.lock
IQ=$R/tools/inkling2-quality/inkling2-quality
while [ ! -f $Q/done.flag ]; do sleep 60; done
[ -f $Q/fp8/results.json ] && [ -f $Q/fp8-rerun/results.json ] || { echo "full3 fp8 or fp8-rerun missing"; exit 2; }
mkdir -p $S
{ cat $Q/f3-rev.txt; cat $Q/maxctx.txt; sha256sum $KIVI/bin/basalt $PACK; date -Is; } > $S/provenance.txt
export BASALT_NVFP4_READER=d1              # as full3
M=$(cat $Q/maxctx.txt)
nvidia-smi --query-gpu=timestamp,power.draw,memory.used,temperature.gpu --format=csv -l 5 > $S/gpu.csv 2>&1 &
SMI=$!
flock $LOCK $PY $IQ run --profile full3 --tests crossfile,toolcall,codeedit --python $PY --max-context $M \
  --seed 1234 --model $PACK --kv kivi5i4 --engine-bin $KIVI/bin/basalt --basalt-root $KIVI \
  --budget-seconds 3600 --out $S/kivi5i4 > $S/kivi5i4.log 2>&1
echo "run exit=$?" >> $S/provenance.txt
kill $SMI
$PY $IQ compare $Q/fp8 $S/kivi5i4 --floor $Q/fp8-rerun --out $S/cmp-kivi5i4 > $S/cmp-kivi5i4.log 2>&1
echo DONE > $S/done.flag
