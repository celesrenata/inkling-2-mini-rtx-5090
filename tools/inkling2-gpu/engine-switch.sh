#!/usr/bin/env bash
# Explicit, drain-first engine switch on the single RTX 5090: Qwen (port 8010) <-> Inkling (port 18081).
#   engine-switch.sh status
#   engine-switch.sh switch qwen|inkling [--drain-timeout SECONDS] [--dry-run]
#   engine-switch.sh rollback          # back to the engine recorded as "previous" by the last switch
# Order (ledger "Phase II P4"): 1 stop routing to the outgoing engine, 2 drain (or report blocked, restore routing,
# change nothing), 3 stop the outgoing unit, 4 verify the lease is free, 5 start the incoming unit, 6 verify readiness
# and model identity, 7 route to the incoming engine, 8 on any failure from 3 on restore the previous engine.
# Never kills active work: if requests are still running at the timeout the switch is blocked, not forced.
# Not automatic: nothing calls this per request, and a fallback leg of a combo never switches engines.
#
# Configuration comes from the environment (the NixOS module's `inkling2-engine-switch` wrapper sets all of it).
set -u -o pipefail
QWEN_UNIT=${QWEN_UNIT:-qwen27b.service};       INKLING_UNIT=${INKLING_UNIT:-inkling2-rtx.service}
QWEN_URL=${QWEN_URL:-http://127.0.0.1:8010};   INKLING_URL=${INKLING_URL:-http://127.0.0.1:18081}
QWEN_MODEL=${QWEN_MODEL:-qwen3.8-27b-nvfp4};   INKLING_MODEL=${INKLING_MODEL:-}   # empty: any model id is accepted
LOCK=${LOCK:-/run/arcane-gpu/5090.lock}
STATE=${STATE:-/var/lib/inkling2-rtx/engine-switch.state}
DRAIN_TIMEOUT=${DRAIN_TIMEOUT:-900}
LEASE_TIMEOUT=${LEASE_TIMEOUT:-60}
# routing: OmniRoute provider connections, switched with PATCH /api/providers/<id> {"isActive": bool}
OMNIROUTE_URL=${OMNIROUTE_URL:-}               # e.g. http://127.0.0.1:20128 ; empty: routing is not managed (refused unless NO_ROUTING=1)
OMNIROUTE_KEY_FILE=${OMNIROUTE_KEY_FILE:-}     # management key, read from this file
QWEN_CONNECTIONS=${QWEN_CONNECTIONS:-}         # space separated connection ids
INKLING_CONNECTIONS=${INKLING_CONNECTIONS:-}
NO_ROUTING=${NO_ROUTING:-0}
DRY=0
WAS_ACTIVE=0
log() { echo "$(date -Is) engine-switch: $*" >&2; }
die() { log "$*"; exit "${2:-1}"; }
url_of()   { [ "$1" = qwen ] && echo "$QWEN_URL" || echo "$INKLING_URL"; }
unit_of()  { [ "$1" = qwen ] && echo "$QWEN_UNIT" || echo "$INKLING_UNIT"; }
conns_of() { [ "$1" = qwen ] && echo "$QWEN_CONNECTIONS" || echo "$INKLING_CONNECTIONS"; }
active()   { systemctl is-active --quiet "$(unit_of "$1")"; }
other()    { [ "$1" = qwen ] && echo inkling || echo qwen; }
run()      { if [ "$DRY" = 1 ]; then log "dry-run: $*"; else "$@"; fi; }
healthy()  { curl -sf -m 5 "$(url_of "$1")/health" >/dev/null; }
# the engine's running+waiting request count; non-zero exit when the engine does not answer
busy_count() {
  local m
  m=$(curl -sf -m 5 "$(url_of "$1")/metrics") || return 1
  if [ "$1" = qwen ]; then
    awk '/^q27:num_requests_(running|waiting) /{n+=$2} END{print n+0}' <<<"$m"
  else
    awk '/^basalt_requests_(running|waiting)[{ ]/{n+=$NF} END{print n+0}' <<<"$m"
  fi
}
set_routing() {   # set_routing ENGINE true|false
  local c key
  [ "$NO_ROUTING" = 1 ] && { log "routing not managed (NO_ROUTING=1): $1 -> $2 skipped"; return 0; }
  [ -n "$OMNIROUTE_URL" ] && [ -r "$OMNIROUTE_KEY_FILE" ] || die "routing is not configured (OMNIROUTE_URL, OMNIROUTE_KEY_FILE); set NO_ROUTING=1 to switch without it" 2
  key=$(<"$OMNIROUTE_KEY_FILE")
  for c in $(conns_of "$1"); do
    log "routing: $1 connection $c isActive=$2"
    run curl -sf -m 15 -X PATCH -H "Authorization: Bearer $key" -H 'Content-Type: application/json' \
      -d "{\"isActive\": $2}" "$OMNIROUTE_URL/api/providers/$c" >/dev/null || return 1
  done
}
lease_free() {   # the 5090 lease can be taken non-blocking: nothing holds it
  local t=0
  while [ "$t" -lt "$LEASE_TIMEOUT" ]; do
    flock --exclusive --nonblock "$LOCK" true 2>/dev/null && return 0
    sleep 2; t=$((t + 2))
  done
  return 1
}
identity_ok() {   # the engine answers /v1/models with the model it should serve
  local ids want
  ids=$(curl -sf -m 10 "$(url_of "$1")/v1/models") || return 1
  want=$([ "$1" = qwen ] && echo "$QWEN_MODEL" || echo "$INKLING_MODEL")
  [ -z "$want" ] || grep -q "\"$want\"" <<<"$ids"
}
start_engine() {  # start_engine ENGINE: start, wait for health and identity; a unit that fails or restarts is a failure now
  local u; u=$(unit_of "$1")
  run systemctl start --no-block "$u" || return 1
  [ "$DRY" = 1 ] && return 0
  local t=0
  until healthy "$1" && identity_ok "$1"; do
    [ "$(systemctl show -p NRestarts --value "$u" 2>/dev/null || echo 0)" -gt 0 ] && { log "$u restarted after a failure"; return 1; }
    systemctl is-failed --quiet "$u" && { log "$u failed"; return 1; }
    t=$((t + 3)); [ "$t" -gt "${START_TIMEOUT:-600}" ] && return 1; sleep 3
  done
}
restore() {       # restore ENGINE: bring the previous engine back after a failed switch (only when it was serving)
  local prev=$1 out=$2
  [ "$WAS_ACTIVE" = 1 ] || { run systemctl stop "$(unit_of "$out")" 2>/dev/null; log "$prev was not serving before: left stopped"; return 0; }
  log "ROLLBACK: restoring $prev"
  run systemctl stop "$(unit_of "$out")" 2>/dev/null
  lease_free || log "warning: the lease is still held while restoring $prev"
  if start_engine "$prev" && set_routing "$prev" true; then
    log "rolled back: $prev is serving"
  else
    log "CRITICAL: $prev did not come back; both routes are off. Inspect journalctl -u $(unit_of "$prev")"
  fi
}
status() {
  local e
  for e in qwen inkling; do
    printf '%s: unit=%s active=%s health=%s busy=%s\n' "$e" "$(unit_of $e)" "$(active $e && echo yes || echo no)" \
      "$(healthy $e && echo ok || echo down)" "$(busy_count $e 2>/dev/null || echo -)"
  done
  printf 'lease: %s\n' "$(flock --exclusive --nonblock "$LOCK" true 2>/dev/null && echo free || echo held)"
  [ -f "$STATE" ] && { printf 'state: '; cat "$STATE"; }
  return 0
}
switch_to() {
  local to=$1 from
  from=$(other "$to")
  if active "$to" && ! active "$from"; then
    healthy "$to" && { log "$to is already serving"; return 0; }
    die "$to is active but not healthy; not touching it" 3
  fi
  active "$to" && active "$from" && die "both engines are active: refusing (one GPU lease)" 3
  WAS_ACTIVE=0; active "$from" && WAS_ACTIVE=1
  [ "$WAS_ACTIVE" = 1 ] || log "note: $from is not active; starting $to on a free GPU"
  mkdir -p "$(dirname "$STATE")"
  if active "$from"; then
    set_routing "$from" false || die "could not stop routing to $from" 3
    local t=0 n
    while :; do
      n=$(busy_count "$from") || { log "warning: $from metrics unreadable"; n=0; break; }
      [ "$n" = 0 ] && break
      [ "$t" -ge "$DRAIN_TIMEOUT" ] && {
        set_routing "$from" true
        die "BLOCKED: $from still has $n active or queued request(s) after ${DRAIN_TIMEOUT}s; nothing was stopped, routing restored" 4; }
      [ $((t % 30)) = 0 ] && log "draining $from: $n request(s) active or queued ($t s)"
      sleep 5; t=$((t + 5))
    done
    log "$from drained; stopping $(unit_of "$from")"
    run systemctl stop "$(unit_of "$from")" || { set_routing "$from" true; die "stop of $from failed; routing restored" 5; }
    if [ "$DRY" != 1 ] && ! lease_free; then
      log "the GPU lease was not released within ${LEASE_TIMEOUT}s"
      restore "$from" "$to"; exit 5
    fi
  fi
  [ "$DRY" = 1 ] || echo "previous=$from current=$to at=$(date -Is)" > "$STATE"
  if ! start_engine "$to"; then
    log "$to failed to start or to identify itself"
    restore "$from" "$to"; exit 6
  fi
  if ! set_routing "$to" true; then
    log "routing to $to failed"
    restore "$from" "$to"; exit 7
  fi
  [ "$DRY" = 1 ] && { log "dry run complete: nothing was changed"; return 0; }
  log "$to is serving (health ok, model identity verified, routing on)"
}
cmd=${1:-status}; shift || true
while [ $# -gt 0 ]; do
  case $1 in
    --drain-timeout) DRAIN_TIMEOUT=$2; shift ;;
    --dry-run) DRY=1 ;;
    qwen|inkling) target=$1 ;;
    *) die "unknown argument $1" 2 ;;
  esac
  shift
done
case $cmd in
  status) status ;;
  switch) [ -n "${target:-}" ] || die "usage: switch qwen|inkling" 2; switch_to "$target" ;;
  rollback)
    [ -f "$STATE" ] || die "no previous switch recorded" 2
    prev=$(sed -n 's/^previous=\([a-z]*\) .*/\1/p' "$STATE"); [ -n "$prev" ] || die "state file unreadable" 2
    switch_to "$prev" ;;
  *) die "usage: status | switch qwen|inkling | rollback" 2 ;;
esac
