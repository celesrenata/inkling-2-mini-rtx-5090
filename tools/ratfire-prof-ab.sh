#!/usr/bin/env bash
# One profiled server per setting, run as root on the GPU host:
#   ratfire-prof-ab.sh start <basalt-bin> <name> [ENV=VAL ...]   stop production, start the profiled server
#   ratfire-prof-ab.sh cap <name>                                 start a capture
#   ratfire-prof-ab.sh stop                                       stop capture and the profiled server (production stays down)
#   ratfire-prof-ab.sh restore                                    bring production back (ratfire-spec build, U=3, batch spec 1..7, stride/msg/slot-all)
set -u
NSYS=/nix/store/sas94gbhj8nwgl3a6k8f8fgibaqm1jiq-cuda13.4-nsight_systems-2026.3.2.476/target-linux-x64/nsys
case "$1" in
start)
  BIN=$2; NAME=$3; shift 3
  for kv in "$@"; do export "$kv"; done
  BIN=$BIN bash /root/ratfire-prof-up.sh > /root/prof/up-$NAME.log 2>&1
  tail -1 /root/prof/up-$NAME.log | cut -c1-80
  tr '\0' '\n' < /proc/$(pgrep -f -- "--serve --model" | head -1)/environ | grep -E "^BASALT_(XT|INK|BATCH)" || true
  ;;
cap)
  $NSYS start --session=rf -o /root/prof/$2 -f true
  ;;
stop)
  $NSYS stop --session=rf 2>&1 | tail -1
  pid=$(cat /root/prof/server.pid); kill "$pid" 2>/dev/null
  for i in $(seq 1 30); do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
  sleep 3
  ;;
restore)
  EXTRA_ENV='BASALT_XT_U=3 BASALT_BATCH_SPEC_MIN=1 BASALT_BATCH_SPEC_MAX=7' bash /root/ratfire-set.sh /nix/store/nzc8isnirj53n1w087nrd3wzmlcii44v-basalt-inkling2-ratfire-spec-0.5.7/bin/basalt 2048 2 1
  ;;
esac
