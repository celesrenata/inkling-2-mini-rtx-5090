#!/usr/bin/env bash
# Controlled expert-kernel A/B from the Mac: per setting, a fresh profiled server, a warm-up cell, then a captured
# identical 4x16Ki struct cell (run id rfab).  Usage: ratfire-xt-ab.sh <basalt-bin> NAME:U:L2PF [NAME:U:L2PF ...]
set -u
XB=$1; shift
H=root@192.168.133.3
LOAD="$(cd "$(dirname "$0")/inkling2-load" && pwd)/inkling2-load"
for spec in "$@"; do
  IFS=: read -r N U P <<< "$spec"
  ssh $H "bash /root/ratfire-prof-ab.sh start $XB $N BASALT_XT_U=$U BASALT_XT_L2PF=$P" | grep BASALT_XT | tr '\n' ' '
  timeout 600 "$LOAD" run --run-id rfwarm --endpoint http://192.168.133.3:18081 --model inkling-2-mini --cells 4x16Ki --mix homog:struct --turns 2 --gpu off --out /tmp/rf-warm > /dev/null 2>&1
  ssh $H "bash /root/ratfire-prof-ab.sh cap $N" > /dev/null
  rm -rf /tmp/rf-$N
  timeout 900 "$LOAD" run --run-id rfab --endpoint http://192.168.133.3:18081 --model inkling-2-mini --cells 4x16Ki --mix homog:struct --turns 4 --keep-text --gpu off --out /tmp/rf-$N > /tmp/rf-$N.log 2>&1
  echo "$N $(grep 'ok ' /tmp/rf-$N.log | sed -E 's/jain.*//; s/ +/ /g')"
  ssh $H "bash /root/ratfire-prof-ab.sh stop" > /dev/null
done
ssh $H "bash /root/ratfire-prof-ab.sh restore"
