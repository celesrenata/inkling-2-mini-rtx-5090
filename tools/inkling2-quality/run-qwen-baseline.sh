#!/usr/bin/env bash
# Qwen quality + speed + VRAM + power baseline run (WS-A, docs/ws-a-qwen-baseline.md "Reproducible Qwen run").
#
# NOT EXECUTED in Phase II prep. Nothing in this repository has run it; no Qwen measurement exists. Running it
# needs (1) a decision on the window or on measuring the live service (ledger open question), (2) the user's
# confirmation of the arms and gate margins (docs/ws-a-qwen-baseline.md section 3.1), and (3) a host where
# nvidia-smi and the endpoint are reachable. It sends chat requests and reads /health, /v1/models, /metrics and
# /tokenize; it writes only under $OUT. It does not start, stop or configure any service.
#
# Primary arm: greedy (temperature 0 + seed, effort low), 3 repeats of the same seed = the noise floor.
# Secondary arm: client defaults (--effort default --temperature default), 1 repeat by default.
# Every run uses --split qualification (seeds 2000-2009). The Inkling side must use the same seed and profile.
set -euo pipefail

ENDPOINT="${ENDPOINT:-http://127.0.0.1:8010}"
SERVED="${SERVED:-qwen3.8-27b-nvfp4}"
OUT="${OUT:-results/$(date -u +%Y-%m-%d)-qwen-baseline}"
SEED="${SEED:-2000}"
PRIMARY_REPEATS="${PRIMARY_REPEATS:-3}"
SECONDARY_REPEATS="${SECONDARY_REPEATS:-1}"
KV_LABEL="${KV_LABEL:-endpoint}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IQ=(python3 "$HERE/inkling2-quality")

mkdir -p "$OUT"
log() { printf '%s %s\n' "$(date -u +%H:%M:%SZ)" "$*" | tee -a "$OUT/run.log" >&2; }

# ---- preflight (read-only) ----
curl -fsS "$ENDPOINT/health" >"$OUT/health.txt" || { log "preflight: $ENDPOINT/health failed"; exit 2; }
curl -fsS "$ENDPOINT/v1/models" >"$OUT/models.json"
MAX_LEN="$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1]))["data"][0]; print(d.get("max_model_len", ""))' "$OUT/models.json")"
log "preflight: max_model_len=${MAX_LEN:-unknown}"

metrics() { curl -fsS "$ENDPOINT/metrics"; }
metric_value() { awk -v k="$1" '$1 == k { print $2; exit }' "$2"; }
metrics >"$OUT/metrics-preflight.txt"
for k in 'q27:num_requests_running' 'q27:num_requests_waiting'; do
  v="$(metric_value "$k" "$OUT/metrics-preflight.txt")"
  if [ -n "$v" ] && [ "$v" != "0" ] && [ "$v" != "0.0" ]; then
    log "preflight: $k=$v, the service is busy; speed numbers would be contaminated. Aborting."
    exit 3
  fi
done

# dry run: contacts nothing and uses the approximate counter, so its hashes are not the real-tokenizer hashes (those come from the first real run's results.json)
"${IQ[@]}" run --endpoint "$ENDPOINT" --served-model "$SERVED" --profile full3 --split qualification --seed "$SEED" \
  --kv "$KV_LABEL" --label qwen --out "$OUT/dry" --dry-run | tee -a "$OUT/run.log"

# ---- GPU sampler, stopped by the trap ----
SAMPLER_PID=""
cleanup() { [ -n "$SAMPLER_PID" ] && kill "$SAMPLER_PID" 2>/dev/null || true; }
trap cleanup EXIT INT TERM
if command -v nvidia-smi >/dev/null 2>&1; then
  nvidia-smi --query-gpu=timestamp,power.draw,memory.used,utilization.gpu,clocks.sm \
    --format=csv,noheader,nounits -lms 1000 >"$OUT/gpu.csv" &
  SAMPLER_PID=$!
else
  log "nvidia-smi not found: no gpu.csv, power and VRAM are not captured"
fi

run_one() {  # TAG SEED extra-run-args...
  local tag="$1" seed="$2"; shift 2
  metrics >"$OUT/metrics-before-$tag.txt"
  "${IQ[@]}" run --endpoint "$ENDPOINT" --served-model "$SERVED" --profile full3 --split qualification \
    --seed "$seed" --kv "$KV_LABEL" --label "qwen-$tag" --out "$OUT/$tag" "$@"
  metrics >"$OUT/metrics-after-$tag.txt"
  # counters: after minus before; kv_free_pages is a gauge, both values are shown
  for k in 'q27:prompt_tokens_total' 'q27:generation_tokens_total' 'q27:engine_busy_seconds_total' 'q27:kv_free_pages'; do
    b="$(metric_value "$k" "$OUT/metrics-before-$tag.txt")"; a="$(metric_value "$k" "$OUT/metrics-after-$tag.txt")"
    awk -v k="$k" -v b="${b:-0}" -v a="${a:-0}" 'BEGIN { printf "%s before=%s after=%s diff=%s\n", k, b, a, a - b }'
  done >"$OUT/metrics-diff-$tag.txt"
  log "run $tag done"
}

# ---- quality + speed ----
for i in $(seq 1 "$PRIMARY_REPEATS"); do
  run_one "primary-r$i" "$SEED"                                  # greedy, effort low: the default of `run`
done
for i in $(seq 1 "$SECONDARY_REPEATS"); do
  run_one "secondary-r$i" "$((SEED + i - 1))" --effort default --temperature default
done

# ---- speed, VRAM and power summary ----
cleanup; SAMPLER_PID=""
for d in "$OUT"/primary-r* "$OUT"/secondary-r*; do
  if [ -f "$OUT/gpu.csv" ]; then
    "${IQ[@]}" speed-summary "$d" --gpu-csv "$OUT/gpu.csv"
  else
    "${IQ[@]}" speed-summary "$d"
  fi
done | tee -a "$OUT/run.log" >/dev/null
log "finished; compare with: inkling2-quality compare-models <inkling run> $OUT/primary-r1 --floor <inkling rerun>"
