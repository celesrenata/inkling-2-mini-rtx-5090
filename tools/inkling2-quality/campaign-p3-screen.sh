#!/usr/bin/env bash
# P3: bounded targeted screening of the frozen canary candidate (ledger section "Phase II P3"). NOT the qualification
# campaign and it replaces nothing of the pre-registered three-seed plan (docs/quality.md).
#
# What it answers, in this order, stopping at the first reproducible correctness defect:
#   S1  the 14 full3 items at <= 128K that reached the 9,216-token thinking budget (5 ended as greedy loops with an empty
#       answer, 10 ended normally), on the candidate (patch 0027), greedy.            ~15 min
#   S1b the same items with speculation off (--spec 0), to compare the transition with and without the drafter. ~20 min
#   S2  the same items with the client's own sampling: temperature omitted, as Menagerie sends it (openai.ts omits it
#       unless the user set one).                                                      ~15 min
#   S3  every full3 tool-call item at <= 128K, client-default sampling.               ~30 min
# Stop rule: after S1 and S2, any reply with finish=length and an empty answer is a reproducible defect: the run stops
# there (the server log of the item is the evidence) and S3 is not started. No item is retried; a budget caps each stage.
# Run as root on the host inside an authorized GPU window (stops nothing itself: it waits on the lease):
#   systemd-run --unit=p3-screen --setenv=CAND=/nix/store/...-basalt-inkling2-candidate-tests-0.5.7 \
#     bash tools/inkling2-quality/campaign-p3-screen.sh
set -u -o pipefail
export PATH=/run/current-system/sw/bin:$PATH
CAND=${CAND:?set CAND to the candidate build (nix attr basalt-candidate-tests)}
Q=${Q:-/home/celes/inkling-evidence/quality/p3-screen-$(date +%Y%m%d-%H%M)}
R=${R:-/home/celes/f3-repo}               # harness clone the full3 prompts came from: identical prompts and hashes
PY=${PY:-/nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python}
PACK=${PACK:-/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt}
LOCK=${LOCK:-/run/arcane-gpu/5090.lock}
HERE=$(cd "$(dirname "$0")" && pwd)
FIX=$HERE/fixtures/p0-thinking-transition.json
IQ=$R/tools/inkling2-quality/inkling2-quality
[ -f "$HERE/iq/runner.py" ] && IQ=$HERE/inkling2-quality     # this checkout, which has --only-hashes
MAXCTX=163840
mkdir -p "$Q"
LOG=$Q/campaign.log
say() { echo "$(date -Is) $*" | tee -a "$LOG"; }
# the candidate's production environment (module profile nvfp4f6-4x160k + FP8 prompt attention + prompt quantum)
export BASALT_NVFP4_WRITER=f6 BASALT_NVFP4_READER=d1 BASALT_PROMPT_ATTN=fp8 BASALT_PROMPT_QUANTUM=4096
# stage NAME BUDGET_S TESTS TEMPERATURE ONLY_ROLES(or -) EXTRA_ENGINE_WORDS...
stage() {
  local name=$1 budget=$2 tests=$3 temp=$4 roles=$5; shift 5
  local only=() eng=(--engine-arg=--parallel --engine-arg=4) w
  [ "$roles" != - ] && only=(--only-hashes "$FIX" --only-roles "$roles")
  for w in "$@"; do eng+=("--engine-arg=$w"); done
  { echo "stage $name tests=$tests temperature=$temp roles=$roles extra=$* build=$CAND"; sha256sum "$CAND/bin/basalt" "$PACK"
    env | grep '^BASALT_' | sort; } > "$Q/$name.provenance"
  nvidia-smi --query-gpu=timestamp,power.draw,memory.used,temperature.gpu,utilization.gpu --format=csv -l 5 > "$Q/$name.gpu.csv" 2>&1 &
  local smi=$!
  say "$name: start"
  flock "$LOCK" "$PY" "$IQ" run --profile full3 --tests "$tests" --context 32K,64K,128K --python "$PY" \
    --max-context $MAXCTX --seed 1234 --model "$PACK" --kv nvfp4 --engine-bin "$CAND/bin/basalt" --basalt-root "$CAND" \
    --budget-seconds "$budget" --temperature "$temp" --effort low "${only[@]}" "${eng[@]}" \
    --out "$Q/$name" > "$Q/$name.log" 2>&1
  local rc=$?
  kill $smi 2>/dev/null
  say "$name: exit $rc"
  return $rc
}
# a reply with finish=length and no answer in this stage's results: the stop-rule evidence
defects() {
  "$PY" - "$Q/$1/results.json" "${2:-0}" <<'PYEOF'
import json, sys
d = json.load(open(sys.argv[1]))
want = int(sys.argv[2])
if want and len(d["items"]) != want:        # the fixture's hashes did not all match: not the full3 prompts
    print("EXPECTED", want, "fixture items, ran", len(d["items"]))
    sys.exit(2)
bad = [i for i in d["items"] if i.get("finish_reason") == "length" and not i.get("answer")]
print(len(bad), "empty length-ended;", len(d["items"]), "items")
for i in bad:
    print(" ", i["test"], i["ctx"], i["item_id"], i.get("completion_tokens"), "reasoning_tail" in i)
sys.exit(1 if bad else 0)
PYEOF
}
say "p3 screen start (candidate $CAND)"
stage s1-greedy 2400 crossfile,toolcall,codeedit 0 loop,wrap_ok
defects s1-greedy 14 | tee -a "$LOG" || { say "STOP: reproducible empty length-ended reply after the thinking budget (S1); S1b/S2/S3 not run"; exit 3; }
stage s1b-nospec 2700 crossfile,toolcall,codeedit 0 loop,wrap_ok --spec 0 || true
defects s1b-nospec 14 | tee -a "$LOG" || say "note: S1b (no speculation) also shows the defect: not a speculative-rollback problem"
stage s2-default 2400 crossfile,toolcall,codeedit default loop,wrap_ok
defects s2-default 14 | tee -a "$LOG" || { say "STOP: defect under client-default sampling (S2); S3 not run"; exit 3; }
stage s3-toolcall 3600 toolcall default -
defects s3-toolcall | tee -a "$LOG" || say "S3: empty length-ended tool-call replies present"
say "p3 screen done; compare against results/2026-11-29-full3/nvfp4-f6 (same hashes) with: $IQ compare-models"
