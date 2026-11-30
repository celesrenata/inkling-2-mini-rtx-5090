#!/usr/bin/env bash
# CPU-only test of engine-switch.sh against stub systemctl/curl/flock (no GPU, no services touched).
# Scenarios: clean switch both ways, drain timeout (blocked, nothing stopped), incoming start failure (rollback),
# lease never released (rollback), routing failure (rollback), refusal without routing config.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
mkdir -p "$W/bin" "$W/st"
# --- stubs: unit state is a file per unit; curl answers from files the scenarios edit
cat > "$W/bin/systemctl" <<'E'
#!/usr/bin/env bash
st=$STUB/st; cmd=$1; shift
case $cmd in
  is-active) [ "${1:-}" = --quiet ] && shift; [ -f "$st/$1.active" ] ;;
  show) echo 0 ;;
  is-failed) exit 1 ;;
  stop) echo "stop $1" >> "$STUB/calls"; rm -f "$st/$1.active"; [ -f "$STUB/lease.stuck" ] || rm -f "$STUB/lease.held" ;;
  start) [ "${1:-}" = --no-block ] && shift; echo "start $1" >> "$STUB/calls"; [ -f "$st/$1.failstart" ] && exit 1; touch "$st/$1.active"; touch "$STUB/lease.held" ;;
esac
E
cat > "$W/bin/flock" <<'E'
#!/usr/bin/env bash
[ -f "$STUB/lease.held" ] && exit 1 || exit 0
E
cat > "$W/bin/curl" <<'E'
#!/usr/bin/env bash
args="$*"
case $args in
  *-X\ PATCH*) echo "patch ${args##* }: $(grep -o '"isActive": [a-z]*' <<<"$args")" >> "$STUB/calls"; [ -f "$STUB/route.fail" ] && exit 22; exit 0 ;;
  *8010/health*) [ -f "$STUB/st/qwen27b.service.active" ] && [ ! -f "$STUB/qwen.sick" ] && exit 0 || exit 22 ;;
  *18081/health*) [ -f "$STUB/st/inkling2-rtx.service.active" ] && exit 0 || exit 22 ;;
  *8010/metrics*) echo "q27:num_requests_running $(cat "$STUB/qwen.busy" 2>/dev/null || echo 0)"; echo "q27:num_requests_waiting 0" ;;
  *18081/metrics*) echo "basalt_requests_running{model_name=\"x\"} 0"; echo "basalt_requests_waiting{model_name=\"x\"} 0" ;;
  *8010/v1/models*) echo '{"data":[{"id":"qwen3.8-27b-nvfp4"}]}' ;;
  *18081/v1/models*) echo '{"data":[{"id":"inkling-2-mini"}]}' ;;
  *) exit 22 ;;
esac
E
chmod +x "$W/bin/"*
echo secret > "$W/key"
export STUB=$W PATH="$W/bin:$PATH" STATE="$W/state" LOCK="$W/lock" LEASE_TIMEOUT=2 DRAIN_TIMEOUT=6
export OMNIROUTE_URL=http://om OMNIROUTE_KEY_FILE="$W/key" QWEN_CONNECTIONS="q1" INKLING_CONNECTIONS="i1 i2" INKLING_MODEL=inkling-2-mini
fails=0
check() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; fails=$((fails + 1)); fi; }
reset() { rm -f "$W/st/"* "$W/calls" "$W/lease.held" "$W/lease.stuck" "$W/route.fail" "$W/qwen.busy" "$W/qwen.sick"; touch "$W/st/qwen27b.service.active" "$W/lease.held"; }
sw() { bash "$HERE/engine-switch.sh" "$@" 2>"$W/err"; echo $? > "$W/rc"; }

reset; sw switch inkling
check "clean switch qwen -> inkling exits 0" '[ "$(cat $W/rc)" = 0 ]'
check "qwen stopped, inkling active" '[ ! -f $W/st/qwen27b.service.active ] && [ -f $W/st/inkling2-rtx.service.active ]'
check "routing: qwen off before the stop, inkling on after the start" \
  '[ "$(grep -n "stop qwen27b" $W/calls | cut -d: -f1)" -gt "$(grep -n "q1: \"isActive\": false" $W/calls | cut -d: -f1)" ] && grep -q "i2: \"isActive\": true" $W/calls'
check "state records the previous engine" 'grep -q "previous=qwen current=inkling" $W/state'

sw switch qwen
check "clean switch inkling -> qwen exits 0" '[ "$(cat $W/rc)" = 0 ]'
check "inkling off, qwen on" '[ ! -f $W/st/inkling2-rtx.service.active ] && [ -f $W/st/qwen27b.service.active ]'
sw rollback
check "rollback returns to inkling" '[ "$(cat $W/rc)" = 0 ] && [ -f $W/st/inkling2-rtx.service.active ]'

reset; echo 3 > "$W/qwen.busy"; sw switch inkling
check "active requests: switch is blocked (exit 4), nothing stopped" '[ "$(cat $W/rc)" = 4 ] && ! grep -q "^stop" $W/calls && [ -f $W/st/qwen27b.service.active ]'
check "blocked switch restores qwen routing" 'grep -q "q1: \"isActive\": true" $W/calls'

reset; touch "$W/st/inkling2-rtx.service.failstart"; sw switch inkling
check "incoming start failure rolls back (exit 6) to a serving qwen" '[ "$(cat $W/rc)" = 6 ] && [ -f $W/st/qwen27b.service.active ] && grep -q "q1: \"isActive\": true" $W/calls'

reset; touch "$W/lease.stuck"; sw switch inkling
check "lease not released: nothing is started on top of it (exit 5)" '[ "$(cat $W/rc)" = 5 ] && ! grep -q "start inkling" $W/calls'

reset; touch "$W/route.fail"; sw switch inkling
check "routing failure before the stop changes nothing (exit 3)" '[ "$(cat $W/rc)" = 3 ] && [ -f $W/st/qwen27b.service.active ] && ! grep -q "^stop" $W/calls'

reset; env -u OMNIROUTE_URL bash "$HERE/engine-switch.sh" switch inkling 2>"$W/err"; rc=$?
check "no routing configuration: refused (exit 2), nothing stopped" '[ "$rc" = 2 ] && [ -f $W/st/qwen27b.service.active ]'

reset; sw --dry-run switch inkling 2>/dev/null; sw switch inkling --dry-run
check "dry run stops and starts nothing" '[ -f $W/st/qwen27b.service.active ] && ! grep -q "^s" $W/calls 2>/dev/null'

echo "failures: $fails"
exit $fails
