#!/usr/bin/env bash
# One bounded GPU window from the Mac: baseline on live production (no downtime), then each experiment config in turn,
# then restoration. Restoration is guaranteed by a trap and is verified against the recorded identity.
#
#   window.sh <results-dir> <exp.env>...        (exp.env files live in tools/ratfire2/exp/)
#
# Env: HOST (default root@192.168.133.3), CELLS (default "1x16Ki 4x16Ki"), MIXES (default "homog:coding homog:struct"),
#      TURNS (default 3), FORCE=1 to run even if the engine log shows recent traffic, SKIP_BASE=1 to skip the live baseline.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
HOST=${HOST:-root@192.168.133.3}
URL=${URL:-http://192.168.133.3:18081}
LOAD="$HERE/../inkling2-load/inkling2-load"
OUT=${1:?results dir}; shift
[ $# -gt 0 ] || { echo "no exp.env"; exit 2; }
CELLS=${CELLS:-1x16Ki 4x16Ki}; MIXES=${MIXES:-homog:coding homog:struct}; TURNS=${TURNS:-3}
mkdir -p "$OUT"
R() { local i rc; for i in 1 2 3; do ssh -n -o BatchMode=yes -o ConnectTimeout=15 "$HOST" "$@"; rc=$?; [ $rc -ne 255 ] && return $rc; sleep 5; done; return 255; }   # retry only connection failures (255)
put() { for _ in 1 2 3; do scp -q "$1" "$HOST:$2" && return 0; sleep 2; done; echo "scp $1 failed"; return 1; }

bench() { # <tag>
  local tag=$1
  if [ -n "${BENCH_SCRIPT:-}" ]; then "$BENCH_SCRIPT" "$tag" "$OUT" > "$OUT/$tag.log" 2>&1; echo "bench $tag rc=$?"
    R 'L=$(ls -t /var/lib/inkling2-rtx/.cache/basalt/*/engine.log | head -1); grep -a "basalt serve: prompt\|grammar:" "$L"' > "$OUT/$tag.done-lines.txt" 2>/dev/null; return; fi
  # same run id for every config, so the prompts are identical; greedy (the load tool's default temperature is 0)
  # shellcheck disable=SC2086
  timeout 1500 "$LOAD" run --run-id rf2win --endpoint "$URL" --model inkling-2-mini --cells $CELLS --mix $MIXES \
      --turns "$TURNS" --keep-text --calibrate --gpu "ssh:$HOST" --out "$OUT/$tag" > "$OUT/$tag.log" 2>&1
  echo "bench $tag rc=$?"
  R 'L=$(ls -t /var/lib/inkling2-rtx/.cache/basalt/*/engine.log | head -1); grep -a "basalt serve: prompt\|grammar:" "$L"' > "$OUT/$tag.done-lines.txt" 2>/dev/null
}

# idle check: refuse to take the GPU from someone's work
idle=$(R 'L=$(ls -t /var/lib/inkling2-rtx/.cache/basalt/*/engine.log | head -1); echo $(( $(date +%s) - $(stat -c %Y "$L") ))')
echo "engine log idle for ${idle}s"
if [ "${FORCE:-0}" != 1 ] && [ "${idle:-0}" -lt 180 ]; then echo "recent traffic; wait or FORCE=1"; exit 3; fi

R 'install -d -o vllm -g vllm -m 755 /var/lib/inkling2-rtx/ratfire2-draft'
put "$HERE/gpu-experiment.sh" /root/gpu-experiment.sh || exit 1
for f in "$@"; do put "$f" "/root/$(basename "$f")" || exit 1; done
ENVS=(); for f in "$@"; do ENVS+=("/root/$(basename "$f")"); done

if [ "${SKIP_BASE:-0}" != 1 ]; then bench N1-live; fi
W=$(R "bash /root/gpu-experiment.sh begin ${ENVS[*]}") || { echo "preflight failed: $W"; exit 1; }
W=$(echo "$W" | tail -1)
case $W in /var/lib/inkling2-rtx/ratfire2/window-*) ;; *) echo "preflight failed, production untouched: $W"; exit 1;; esac
echo "window dir $W"; echo "$W" > "$OUT/window-dir.txt"
T_BEGIN=$(date +%s)
restore() {
  trap - EXIT INT TERM
  echo "restoring production"
  R "bash /root/gpu-experiment.sh restore $W" | tee "$OUT/restore.log"
  echo "window seconds: $(( $(date +%s) - T_BEGIN ))" | tee -a "$OUT/restore.log"
}
trap restore EXIT INT TERM
for e in "${ENVS[@]}"; do
  id=$(basename "$e" .env)
  R "bash /root/gpu-experiment.sh swap $W $e" | tee -a "$OUT/swaps.jsonl"
  if [ "${PIPESTATUS[0]}" != 0 ] || ! tail -1 "$OUT/swaps.jsonl" | grep -q '"ready":1'; then echo "swap $id failed; no bench"; continue; fi
  bench "$id"
  scp -q "$HOST:/var/lib/inkling2-rtx/ratfire2-draft/$id.draft*" "$OUT/" 2>/dev/null
done
