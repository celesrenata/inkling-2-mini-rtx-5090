#!/usr/bin/env bash
# full3, scoped to the KV formats under selection (ledger section 8): fp8 reference, NVFP4 f6 lead candidate,
# (no fp8 rerun: full2 showed 0/339 discordant; compares are redone with --floor-cited), kivi5i4 targeted screen, then the FP8-vs-f16 prompt-attention pair on shipped NVFP4.
# Replaces /tmp/f3.sh and the f3-trim watcher. Resumable: an item whose results.json has complete=true is skipped;
# an item already running (started by the old driver) is waited for, not restarted. Run as root:
#   sudo systemd-run --unit=full3-scoped bash <repo>/tools/inkling2-quality/campaign-full3-scoped.sh
# Skip the prompt-attention pair with --setenv=PREFILL=0.
# Stop condition: each item has a hard budget (BUDGET seconds); no item is retried automatically.
set -u
export PATH=/run/current-system/sw/bin:$PATH
PREFILL=${PREFILL:-1}
BUDGET=${BUDGET:-4500}
Q=/home/celes/inkling-evidence/quality/full3
R=/home/celes/f3-repo                     # harness clone full3 started with (rev in $Q/f3-rev.txt): identical prompts
PY=/nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python
KIVI=/nix/store/70ss1vdl4icxwsqcclgcla1prnp9fiqy-basalt-inkling2-kivi-tests-0.5.7
PRE=/nix/store/4imc57li3crbzvplib2i98wmnpgm51x4-basalt-inkling2-prefill-0.5.7
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
LOCK=/run/arcane-gpu/5090.lock
IQ=$R/tools/inkling2-quality/inkling2-quality
M=$(cat $Q/maxctx.txt)
export BASALT_NVFP4_READER=d1             # as the original full3 driver
LOG=$Q/campaign.log
say() { echo "$(date -Is) $*" | tee -a $LOG; }

# Retire the old driver and watcher. Killing the old bash does not touch its running child.
pkill -TERM -f '^bash /tmp/f3.sh' && say "old driver /tmp/f3.sh stopped"
systemctl stop f3-trim 2>/dev/null && say "f3-trim watcher stopped"

complete() { [ -f $Q/$1/results.json ] && $PY -c "import json,sys; sys.exit(0 if json.load(open('$Q/$1/results.json')).get('complete') else 1)"; }

# item NAME KV BUILD TESTS(or -) ENV...
item() {
  local name=$1 kv=$2 build=$3 tests=$4; shift 4
  local p
  while p=$(pgrep -f "inkling2-quality run .*--out $Q/$name\$|inkling2-quality run .*--out $Q/$name "); do
    say "$name: already running (pid $p), waiting"; while kill -0 $p 2>/dev/null; do sleep 30; done
  done
  if complete $name; then say "$name: complete, skipped"; return 0; fi
  [ -d $Q/$name ] && mv $Q/$name $Q/$name.partial-$(date +%H%M) && say "$name: moved partial run aside"
  local t=(); [ "$tests" != - ] && t=(--tests $tests)
  { echo "item $name kv=$kv tests=$tests env=$* build=$build"; sha256sum $build/bin/basalt $PACK; cat $Q/f3-rev.txt; } > $Q/$name.provenance
  nvidia-smi --query-gpu=timestamp,power.draw,memory.used,temperature.gpu,utilization.gpu --format=csv -l 5 > $Q/$name.gpu.csv 2>&1 &
  local smi=$!
  say "$name: start"
  env "$@" flock $LOCK $PY $IQ run --profile full3 "${t[@]}" --python $PY --max-context $M --seed 1234 --model $PACK \
    --kv $kv --engine-bin $build/bin/basalt --basalt-root $build --budget-seconds $BUDGET --out $Q/$name > $Q/$name.log 2>&1
  local rc=$?
  kill $smi 2>/dev/null
  say "$name: exit $rc, complete=$(complete $name && echo yes || echo no)"
}
compare_runs() { $PY $IQ compare $Q/$1 $Q/$2 ${3:+--floor $Q/$3} --out $Q/cmp-$2 > $Q/cmp-$2.log 2>&1; say "compare $1 vs $2: exit $?"; }

say "campaign start (PREFILL=$PREFILL, BUDGET=$BUDGET)"
item fp8 fp8 $KIVI -
item nvfp4-f6 nvfp4 $KIVI - BASALT_NVFP4_WRITER=f6
item kivi5i4 kivi5i4 $KIVI crossfile,toolcall,codeedit
compare_runs fp8 nvfp4-f6
compare_runs fp8 kivi5i4
if [ "$PREFILL" = 1 ]; then
  item pre-f16 nvfp4 $PRE - BASALT_PROMPT_ATTN=f16
  item pre-fp8 nvfp4 $PRE - BASALT_PROMPT_ATTN=fp8
  $PY $IQ compare $Q/pre-f16 $Q/pre-fp8 --out $Q/cmp-prefill > $Q/cmp-prefill.log 2>&1; say "compare prefill: exit $?"
fi
echo DONE > $Q/done.flag
say "campaign done"
