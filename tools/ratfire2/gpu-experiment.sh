#!/usr/bin/env bash
# RATFIRE II bounded GPU experiment lifecycle for inkling2-rtx.service. Run as root on the production host.
#
#   gpu-experiment.sh identity <outdir>                  record the exact production identity (read-only)
#   gpu-experiment.sh preflight <exp.env>                everything that can fail, checked BEFORE production stops
#   gpu-experiment.sh run <exp.env> -- <cmd> [args...]   swap, wait ready, run cmd, restore, verify, report times
#   gpu-experiment.sh restore <outdir>                   manual restoration from a recorded identity
#
# exp.env (plain KEY=VALUE, sourced):
#   EXP_ID       distinct experiment name, [a-z0-9-]+                      (required)
#   ENGINE_BIN   prebuilt /nix/store/.../bin/basalt (built before this)      (required)
#   MODEL        model pack path; default = the production model
#   ENGINE_FLAGS extra engine flags, each is checked against ENGINE_BIN --help
#   ENGINE_ENV   space separated K=V for the experiment drop-in
#   BENCH_TIMEOUT seconds the benchmark command may run (default 1800)
#
# Rules this script keeps:
#   * No pkill/killall. The only processes signalled are the benchmark child by PID and the unit by systemctl.
#   * Production is not stopped until the binary, flags, model and start-limit headroom were verified.
#   * The experiment is its own drop-in (zz-experiment-<id>.conf). The production drop-in ratfire-ckpt.conf and the unit
#     are never edited, so restoration is "remove the experiment drop-in and restart", and the restored identity is
#     compared with the recorded one.
#   * One restoration attempt, no retry loop. reset-failed is used only when the unit is in `failed` state after the
#     experiment, once, and only if start-limit headroom was 0 because of this script's own restarts. Otherwise it stops
#     and reports.
set -u
UNIT=inkling2-rtx
DROPDIR=/run/systemd/system/$UNIT.service.d
PORT=${PORT:-18081}
READY_TIMEOUT=${READY_TIMEOUT:-420}
LIMIT_BURST=5
LIMIT_WINDOW_MIN=10

die() { echo "ratfire2: $*" >&2; exit 1; }
now() { date +%s; }
unit_prop() { systemctl show "$UNIT" -p "$1" --value; }
prod_bin() { # engine binary in effect: --engine-bin from the effective ExecStart, else the wrapper's default
  systemctl show "$UNIT" -p ExecStart --value | grep -oE -- '--engine-bin [^ ;]+' | head -1 | awk '{print $2}'
}
healthy() { curl -sf -m3 "http://127.0.0.1:$PORT/health" >/dev/null; }

starts_in_window() { # starts of the unit in the start-limit window, from the journal
  journalctl -u "$UNIT" --since "-${LIMIT_WINDOW_MIN}min" -o cat --no-pager 2>/dev/null | grep -c '^Starting '
}

identity() {
  out=$1; mkdir -p "$out"
  {
    echo "recorded=$(date -Is)"
    echo "main_pid=$(unit_prop MainPID)"
    echo "active_enter=$(unit_prop ActiveEnterTimestamp)"
    echo "n_restarts=$(unit_prop NRestarts)"
    echo "dropins=$(unit_prop DropInPaths)"
    echo "engine_bin=$(prod_bin)"
    echo "exec_start=$(systemctl show $UNIT -p ExecStart --value | grep -oE 'argv\[\]=[^;]*' | head -1)"
  } > "$out/identity.txt"
  systemctl cat "$UNIT" --no-pager > "$out/unit-cat.txt" 2>&1
  for f in "$DROPDIR"/*.conf; do [ -f "$f" ] && cp -p "$f" "$out/$(basename "$f").saved"; done
  eb=$(prod_bin); [ -n "$eb" ] && { readlink -f "$eb" > "$out/engine-bin.realpath"; nix-store --query --references "$(dirname "$(dirname "$eb")")" > "$out/engine-closure.txt" 2>/dev/null; }
  m=$(systemctl show $UNIT -p ExecStart --value | grep -oE -- '--model [^ ;]+' | head -1 | awk '{print $2}')
  [ -n "$m" ] && stat -c '%n %s %Y' "$m" > "$out/model.stat"
  nvidia-smi --query-gpu=name,memory.used,power.limit,clocks.max.sm --format=csv > "$out/gpu.csv" 2>&1
  echo "identity recorded in $out"
}

preflight() {
  # shellcheck disable=SC1090
  . "$1" || die "cannot source $1"
  : "${EXP_ID:?EXP_ID}" "${ENGINE_BIN:?ENGINE_BIN}"
  [[ $EXP_ID =~ ^[a-z0-9-]+$ ]] || die "EXP_ID must match [a-z0-9-]+"
  [ "$EXP_ID" != "ratfire-ckpt" ] || die "EXP_ID collides with the production drop-in"
  [ -x "$ENGINE_BIN" ] || die "engine binary not executable: $ENGINE_BIN"
  case $ENGINE_BIN in /nix/store/*) ;; *) die "experimental binaries must be nix-store builds (distinct identity)";; esac
  [ "$(readlink -f "$ENGINE_BIN")" != "$(readlink -f "$(prod_bin)")" ] || echo "note: experiment binary equals production binary"
  helptxt=$("$ENGINE_BIN" --help 2>&1) || true
  # --help lists flags that Inkling still refuses at start (a refused flag cost 300 s twice), so known refusals are denied
  for w in ${ENGINE_FLAGS:-}; do
    case $w in
      --draft-experts|--prompt-cache-every) die "flag $w is refused by the Inkling engine (docs/status-2026-11-30-ratfire.md)";;
      --*) printf '%s' "$helptxt" | grep -q -- "$w" || die "engine does not list flag $w (checked before stopping production)";;
    esac
  done
  for w in --prompt-cache --checkpoint-pool-mib; do
    printf '%s' "$helptxt" | grep -q -- "$w" || die "engine does not list $w"
  done
  MODEL=${MODEL:-$(systemctl show $UNIT -p ExecStart --value | grep -oE -- '--model [^ ;]+' | head -1 | awk '{print $2}')}
  [ -r "$MODEL" ] || die "model not readable: $MODEL"
  sz=$(stat -c %s "$MODEL"); [ "$sz" -gt 1000000000 ] || die "model suspiciously small: $sz"
  if [ -n "${MODEL_SHA256:-}" ]; then
    echo "$MODEL_SHA256  $MODEL" | sha256sum -c --quiet - || die "model sha256 mismatch"
  else echo "note: MODEL_SHA256 not given; only size checked ($sz)"; fi
  n=$(starts_in_window)
  [ "$n" -le $((LIMIT_BURST - 3)) ] || die "only $((LIMIT_BURST - n)) restarts left in the start-limit window; need 3 (stop, start, restore)"
  systemctl is-active -q "$UNIT" || die "production unit is not active; refusing to experiment on top of an unhealthy base"
  healthy || die "production is active but /health fails"
  echo "preflight ok: exp=$EXP_ID bin=$ENGINE_BIN model=$MODEL starts_in_window=$n"
}

restore() {
  out=$1; t0=$(now)
  rm -f "$DROPDIR"/zz-experiment-*.conf
  # the production drop-in must still be what was recorded
  if [ -f "$out/ratfire-ckpt.conf.saved" ] && ! cmp -s "$out/ratfire-ckpt.conf.saved" "$DROPDIR/ratfire-ckpt.conf"; then
    cp -p "$out/ratfire-ckpt.conf.saved" "$DROPDIR/ratfire-ckpt.conf"; echo "restored production drop-in from record"
  fi
  systemctl daemon-reload
  if systemctl is-failed -q "$UNIT"; then
    echo "unit is failed; one reset-failed (start-limit state), no loop"; systemctl reset-failed "$UNIT"
  fi
  systemctl restart --no-block "$UNIT"
  for _ in $(seq 1 $((READY_TIMEOUT / 3))); do
    sleep 3
    if systemctl is-failed -q "$UNIT"; then echo "RESTORE FAILED: unit failed. Stop here and inspect: journalctl -u $UNIT -n 50"; return 1; fi
    if healthy; then
      want=$(grep '^engine_bin=' "$out/identity.txt" | cut -d= -f2-); have=$(prod_bin)
      [ "$want" = "$have" ] || { echo "RESTORE MISMATCH: engine $have, recorded $want"; return 1; }
      echo "restored: healthy, engine=$have, restore_seconds=$(( $(now) - t0 ))"; return 0
    fi
  done
  echo "RESTORE NOT READY after ${READY_TIMEOUT}s"; return 1
}

run() {
  envf=$1; shift; [ "${1:-}" = "--" ] && shift; [ $# -gt 0 ] || die "no benchmark command"
  preflight "$envf" || exit 1
  # shellcheck disable=SC1090
  . "$envf"
  out=/var/lib/inkling2-rtx/ratfire2/$EXP_ID-$(date +%Y%m%d-%H%M%S); mkdir -p "$out"
  identity "$out"
  # experiment drop-in: production ExecStart with the engine binary swapped and flags appended
  ex=$(systemctl show $UNIT -p ExecStart --value | grep -oE 'argv\[\]=[^;]*' | head -1 | sed 's/^argv\[\]=//')
  base=${ex%% --engine-bin *}
  tail=$(printf '%s' "$ex" | grep -oE -- '--prompt-cache.*' || true)
  {
    echo "[Service]"
    for kv in ${ENGINE_ENV:-}; do echo "Environment=$kv"; done
    echo "ExecStart="
    echo "ExecStart=$base --engine-bin $ENGINE_BIN $tail ${ENGINE_FLAGS:-}"
  } > "$out/experiment.conf"
  t_stop=$(now)
  cp "$out/experiment.conf" "$DROPDIR/zz-experiment-$EXP_ID.conf"
  systemctl daemon-reload; systemctl restart --no-block "$UNIT"
  ready=0
  for _ in $(seq 1 $((READY_TIMEOUT / 3))); do
    sleep 3
    systemctl is-failed -q "$UNIT" && break
    if healthy; then ready=1; break; fi
  done
  t_ready=$(now)
  rc=99
  if [ $ready = 1 ]; then
    timeout --foreground "${BENCH_TIMEOUT:-1800}" "$@" > "$out/bench.log" 2>&1 &
    bpid=$!; echo "$bpid" > "$out/bench.pid"
    wait "$bpid"; rc=$?
  else
    echo "experiment engine did not become ready; restoring" | tee -a "$out/bench.log"
    journalctl -u "$UNIT" -n 20 -o cat --no-pager >> "$out/bench.log"
  fi
  t_done=$(now)
  restore "$out" | tee "$out/restore.log"; rrc=${PIPESTATUS[0]}
  t_back=$(now)
  printf '{"exp":"%s","bench_rc":%s,"restore_rc":%s,"setup_s":%s,"productive_s":%s,"restore_s":%s,"downtime_s":%s}\n' \
    "$EXP_ID" "$rc" "$rrc" "$((t_ready - t_stop))" "$((t_done - t_ready))" "$((t_back - t_done))" "$((t_back - t_stop))" | tee "$out/times.json"
  [ "$rc" = 0 ] && [ "$rrc" = 0 ]
}

cmd=${1:-}; shift || true
case $cmd in
  identity) identity "${1:?outdir}";;
  preflight) preflight "${1:?exp.env}";;
  run) run "$@";;
  restore) restore "${1:?outdir}";;
  *) sed -n '2,12p' "$0"; exit 2;;
esac
