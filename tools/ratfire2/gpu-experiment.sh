#!/usr/bin/env bash
# RATFIRE II bounded GPU experiment lifecycle for inkling2-rtx.service. Run as root on the production host.
# The Mac-side driver tools/ratfire2/window.sh calls these over ssh and guarantees `restore` through a trap.
#
#   identity <outdir>              record the exact production identity (read-only)
#   preflight <exp.env>...         everything that can fail, checked BEFORE production stops
#   begin <exp.env>...             preflight all, record identity; prints the window directory
#   swap <windowdir> <exp.env>     install the experiment drop-in, restart once, wait until healthy; prints JSON
#   stop <windowdir>               stop production for a GPU job that needs the lease itself (restore starts it again)
#   restore <windowdir>            remove experiment drop-ins, restart once, verify the recorded identity
#
# exp.env (plain KEY=VALUE, sourced):
#   EXP_ID        distinct name, [a-z0-9-]+                                   (required)
#   ENGINE_BIN    prebuilt /nix/store/.../bin/basalt                           (default: the production binary)
#   MODEL         model pack, readable by the unit (under /var/lib/vllm/models) (default: the production model)
#   MODEL_SHA256  optional sha256 of MODEL, checked in preflight
#   ENGINE_FLAGS  extra flags appended to the unit's command line, checked against ENGINE_BIN --help
#   ENGINE_ENV    space separated K=V added to the experiment drop-in
#   PARALLEL, MAX_CONTEXT  replace the unit's --parallel / --max-context values
#
# Rules: no pkill/killall; production is not stopped until every preflight passed; the production drop-in
# ratfire-ckpt.conf and the unit are never edited, the experiment is zz-experiment-<id>.conf; one restoration attempt, no
# retry loop; reset-failed only if the unit is `failed` after the window, once.
set -u
UNIT=inkling2-rtx
DROPDIR=/run/systemd/system/$UNIT.service.d
PORT=${PORT:-18081}
READY_TIMEOUT=${READY_TIMEOUT:-600}
LIMIT_BURST=5
LIMIT_WINDOW_MIN=10

die() { echo "ratfire2: $*" >&2; exit 1; }
now() { date +%s; }
unit_prop() { systemctl show "$UNIT" -p "$1" --value; }
exec_argv() { systemctl show "$UNIT" -p ExecStart --value | grep -oE 'argv\[\]=[^;]*' | head -1 | sed 's/^argv\[\]=//'; }
prod_bin() { exec_argv | grep -oE -- '--engine-bin [^ ]+' | head -1 | awk '{print $2}'; }
prod_model() { exec_argv | grep -oE -- '--model [^ ]+' | head -1 | awk '{print $2}'; }
healthy() { curl -sf -m3 "http://127.0.0.1:$PORT/health" >/dev/null; }
starts_in_window() { journalctl -u "$UNIT" --since "-${LIMIT_WINDOW_MIN}min" -o cat --no-pager 2>/dev/null | grep -c '^Starting '; }

identity() {
  out=$1; mkdir -p "$out"
  {
    echo "recorded=$(date -Is)"
    echo "main_pid=$(unit_prop MainPID)"
    echo "active_enter=$(unit_prop ActiveEnterTimestamp)"
    echo "n_restarts=$(unit_prop NRestarts)"
    echo "dropins=$(unit_prop DropInPaths)"
    echo "engine_bin=$(prod_bin)"
    echo "model=$(prod_model)"
    echo "exec_start=$(exec_argv)"
  } > "$out/identity.txt"
  systemctl cat "$UNIT" --no-pager > "$out/unit-cat.txt" 2>&1
  for f in "$DROPDIR"/*.conf; do [ -f "$f" ] && cp -p "$f" "$out/$(basename "$f").saved"; done
  m=$(prod_model); [ -n "$m" ] && stat -c '%n %s %Y' "$m" > "$out/model.stat"
  nvidia-smi --query-gpu=name,memory.used,power.limit,clocks.max.sm --format=csv > "$out/gpu.csv" 2>&1
}

check_env() { # sources $1 in a subshell-free way; sets EXP_ID ENGINE_BIN MODEL ENGINE_FLAGS ENGINE_ENV
  unset EXP_ID ENGINE_BIN MODEL MODEL_SHA256 ENGINE_FLAGS ENGINE_ENV PARALLEL MAX_CONTEXT
  # shellcheck disable=SC1090
  . "$1" || die "cannot source $1"
  : "${EXP_ID:?EXP_ID}"
  [[ $EXP_ID =~ ^[a-z0-9-]+$ ]] || die "EXP_ID must match [a-z0-9-]+"
  [ "$EXP_ID" != "ratfire-ckpt" ] || die "EXP_ID collides with the production drop-in"
  ENGINE_BIN=${ENGINE_BIN:-$(prod_bin)}
  [ -x "$ENGINE_BIN" ] || die "engine binary not executable: $ENGINE_BIN"
  case $ENGINE_BIN in /nix/store/*) ;; *) die "engine binary must be a nix-store build (distinct identity)";; esac
  helptxt=$("$ENGINE_BIN" --help 2>&1) || true
  # --help lists flags Inkling still refuses at start (a refused flag cost 300 s twice), so known refusals are denied
  for fl in ${ENGINE_FLAGS:-}; do
    case $fl in
      --draft-experts|--prompt-cache-every) die "flag $fl is refused by the Inkling engine";;
      --*) printf '%s' "$helptxt" | grep -q -- "$fl" || die "engine does not list flag $fl";;
    esac
  done
  for fl in --prompt-cache --checkpoint-pool-mib; do printf '%s' "$helptxt" | grep -q -- "$fl" || die "engine does not list $fl"; done
  MODEL=${MODEL:-$(prod_model)}
  case $MODEL in /home/*|/root/*) die "model must live outside /home and /root (the unit runs with ProtectHome): $MODEL";; esac
  [ -r "$MODEL" ] || die "model not readable: $MODEL"
  sz=$(stat -c %s "$MODEL"); [ "$sz" -gt 1000000000 ] || die "model suspiciously small: $sz"
  head -c 8 "$MODEL" | grep -q BASALTMF || die "not a .basalt file: $MODEL"
  if [ -n "${MODEL_SHA256:-}" ]; then echo "$MODEL_SHA256  $MODEL" | sha256sum -c --quiet - || die "model sha256 mismatch: $MODEL"
  else echo "note: $EXP_ID: MODEL_SHA256 not given, size $sz only"; fi
  echo "preflight ok: $EXP_ID bin=$ENGINE_BIN model=$MODEL"
}

preflight() {
  [ $# -gt 0 ] || die "no exp.env"
  systemctl is-active -q "$UNIT" || die "production unit is not active; refusing to experiment on an unhealthy base"
  healthy || die "production is active but /health fails"
  for f in "$@"; do check_env "$f"; done
  n=$(starts_in_window); need=$(( $# + 1 ))
  [ "$n" -le $(( LIMIT_BURST - need )) ] || die "start limit: $n starts in the last ${LIMIT_WINDOW_MIN} min, window needs $need of $LIMIT_BURST"
  echo "start-limit headroom ok: $n used, window needs $need"
}

begin() {
  local w
  preflight "$@" || exit 1
  w=/var/lib/inkling2-rtx/ratfire2/window-$(date +%Y%m%d-%H%M%S); mkdir -p "$w"; identity "$w"
  echo "$w"
}

swap() {
  local w envf t0 ready base
  w=$1; envf=$2; [ -d "$w" ] || die "no window dir $w"
  check_env "$envf" >/dev/null || exit 1
  rm -f "$DROPDIR"/zz-experiment-*.conf
  base=$(grep '^exec_start=' "$w/identity.txt" | cut -d= -f2- | sed -E "s# --model [^ ]+# --model $MODEL#; s# --engine-bin [^ ]+# --engine-bin $ENGINE_BIN#")
  [ -n "${PARALLEL:-}" ] && base=$(printf '%s' "$base" | sed -E "s# --parallel [0-9]+# --parallel $PARALLEL#")
  [ -n "${MAX_CONTEXT:-}" ] && base=$(printf '%s' "$base" | sed -E "s# --max-context [0-9]+# --max-context $MAX_CONTEXT#")
  {
    echo "[Service]"
    for kv in ${ENGINE_ENV:-}; do echo "Environment=$kv"; done
    echo "ExecStart="
    echo "ExecStart=$base ${ENGINE_FLAGS:-}"
  } > "$w/$EXP_ID.conf"
  t0=$(now)
  cp "$w/$EXP_ID.conf" "$DROPDIR/zz-experiment-$EXP_ID.conf"
  systemctl daemon-reload; systemctl restart --no-block "$UNIT"
  ready=0
  for _ in $(seq 1 $((READY_TIMEOUT / 3))); do
    sleep 3
    systemctl is-failed -q "$UNIT" && break
    if healthy; then ready=1; break; fi
  done
  printf '{"exp":"%s","ready":%s,"load_s":%s,"model":"%s","engine_log":"%s"}\n' "$EXP_ID" "$ready" "$(( $(now) - t0 ))" "$MODEL" \
    "$(ls -t /var/lib/inkling2-rtx/.cache/basalt/*/engine.log 2>/dev/null | head -1)" | tee -a "$w/swaps.jsonl"
  [ $ready = 1 ] || { journalctl -u "$UNIT" -n 15 -o cat --no-pager > "$w/$EXP_ID.fail.log"; exit 3; }
}

stop_unit() { # stop production (the lease is released when the unit exits); restore starts it again
  local w=$1; [ -d "$w" ] || die "no window dir $w"
  systemctl stop "$UNIT" || die "stop failed"
  for _ in $(seq 1 30); do systemctl is-active -q "$UNIT" || break; sleep 1; done
  systemctl is-active -q "$UNIT" && die "unit still active after stop"
  echo "stopped"
}

restore() {
  local w t0 want wantm
  w=$1; t0=$(now)
  rm -f "$DROPDIR"/zz-experiment-*.conf
  if [ -f "$w/ratfire-ckpt.conf.saved" ] && ! cmp -s "$w/ratfire-ckpt.conf.saved" "$DROPDIR/ratfire-ckpt.conf"; then
    cp -p "$w/ratfire-ckpt.conf.saved" "$DROPDIR/ratfire-ckpt.conf"; echo "restored production drop-in from the record"
  fi
  systemctl daemon-reload
  if systemctl is-failed -q "$UNIT"; then echo "unit is failed; one reset-failed, no loop"; systemctl reset-failed "$UNIT"; fi
  systemctl restart --no-block "$UNIT"
  for _ in $(seq 1 $((READY_TIMEOUT / 3))); do
    sleep 3
    if systemctl is-failed -q "$UNIT"; then echo "RESTORE FAILED: unit failed; inspect: journalctl -u $UNIT -n 50"; return 1; fi
    if healthy; then
      want=$(grep '^engine_bin=' "$w/identity.txt" | cut -d= -f2-); wantm=$(grep '^model=' "$w/identity.txt" | cut -d= -f2-)
      [ "$want" = "$(prod_bin)" ] && [ "$wantm" = "$(prod_model)" ] || { echo "RESTORE MISMATCH: engine $(prod_bin) model $(prod_model)"; return 1; }
      echo "restored: healthy, engine and model match the record, restore_s=$(( $(now) - t0 ))"; return 0
    fi
  done
  echo "RESTORE NOT READY after ${READY_TIMEOUT}s"; return 1
}

cmd=${1:-}; shift || true
case $cmd in
  identity) identity "${1:?outdir}";;
  preflight) preflight "$@";;
  begin) begin "$@";;
  swap) swap "${1:?windowdir}" "${2:?exp.env}";;
  stop) stop_unit "${1:?windowdir}";;
  restore) restore "${1:?windowdir}";;
  *) sed -n '2,20p' "$0"; exit 2;;
esac
