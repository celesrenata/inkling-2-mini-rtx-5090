#!/usr/bin/env bash
# Kernel-level A/B on the private port (RATFIRE Stampede P5-P8): per leg, the profiled server (prof-serve.sh) with the
# leg's environment, one fixed-text greedy conversation (park-restore.py, N=0: deterministic prompt), an nsys capture of
# CAP seconds after WAIT seconds, then the reply hashes and the named kernels' time.
#   kern-ab.sh <engine-bin> <a-tokens> <wait> <cap> <kernel-regex> LEG:K=V,K=V ...
set -u
BIN=$1; AT=$2; WAIT=$3; CAP=$4; RX=$5; shift 5
HERE=$(cd "$(dirname "$0")" && pwd)
for leg in "$@"; do
  n=${leg%%:*}; envs=${leg#*:}; envs=${envs//,/ }
  ssh root@esnixi "bash /root/prof-serve.sh down >/dev/null 2>&1; bash /root/rf5-serve.sh stop >/dev/null; bash /root/prof-serve.sh up kab$n $BIN BASALT_DSPARK_KV=nvfp4 $envs | tail -1"
  python3 "$HERE/park-restore.py" "$AT" 0 0 0 600 128 http://127.0.0.1:18177 5 > /tmp/kab-$n.txt 2>&1 &
  pid=$!
  sleep "$WAIT"
  ssh root@esnixi "bash /root/prof-serve.sh cap kab$n $CAP >/dev/null 2>&1; python3 - <<EOF
import sqlite3, re
db = sqlite3.connect('/var/lib/inkling2-rtx/prof/kab$n.sqlite')
names = dict(db.execute('select id, value from StringIds'))
rx = re.compile(r'$RX')
agg = {}
for s, d, g in db.execute('select shortName, end-start, gridX*gridY*gridZ from CUPTI_ACTIVITY_KIND_KERNEL'):
    nm = names[s]
    if rx.search(nm):
        a = agg.setdefault((nm, g), [0, 0]); a[0] += 1; a[1] += d
for (nm, g), (c, d) in sorted(agg.items(), key=lambda x: -x[1][1])[:8]:
    print(f'$n {nm} grid {g}: {c} calls, mean {d / c / 1e3:.1f} us, total {d / 1e6:.1f} ms')
EOF"
  wait $pid
  sed "s/^/$n /" /tmp/kab-$n.txt | grep turn
done
ssh root@esnixi "bash /root/prof-serve.sh down >/dev/null 2>&1"
