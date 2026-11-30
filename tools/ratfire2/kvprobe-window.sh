#!/usr/bin/env bash
# KV pool probes under the lease. Usage: PACKS="N:file A:file" CTXS="1048576 ..." kvprobe-window.sh <results-dir>
set -u
HERE=$(cd "$(dirname "$0")" && pwd); HOST=${HOST:-root@192.168.133.3}; OUT=${1:?results dir}; mkdir -p "$OUT"
BASALT=${BASALT:-/nix/store/x954bpfmmldh2rvzi7zcyb50wwdlfyrp-basalt-inkling2-ratfire-iq-0.5.7/bin/basalt}
R() { local i rc; for i in 1 2 3; do ssh -n -o BatchMode=yes -o ConnectTimeout=15 "$HOST" "$@"; rc=$?; [ $rc -ne 255 ] && return $rc; sleep 5; done; return 255; }   # retry only connection failures (255)
put() { for _ in 1 2 3; do scp -q "$1" "$HOST:$2" && return 0; sleep 2; done; return 1; }
put "$HERE/gpu-experiment.sh" /root/gpu-experiment.sh && put "$HERE/exp/quality.env" /root/quality.env && put "$HERE/kvprobe-job.sh" /root/kvprobe-job.sh || exit 1
W=$(R "bash /root/gpu-experiment.sh begin /root/quality.env" | tail -1)
case $W in /var/lib/inkling2-rtx/ratfire2/window-*) ;; *) echo "preflight failed, production untouched: $W"; exit 1;; esac
T0=$(date +%s)
restore() { trap - EXIT INT TERM; R "bash /root/gpu-experiment.sh restore $W" | tee "$OUT/restore.log"; echo "window seconds $(( $(date +%s) - T0 ))" | tee -a "$OUT/restore.log"; }
trap restore EXIT INT TERM
R "bash /root/gpu-experiment.sh stop $W" || exit 1
R "rm -rf /root/kvprobe; BASALT=$BASALT PACKS='$PACKS' CTXS='$CTXS' ENVX='${ENVX:-}' nohup bash /root/kvprobe-job.sh > /root/kvprobe.log 2>&1 &"
for _ in $(seq 1 90); do sleep 10; R 'test -f /root/kvprobe/done' && break; done
scp -q "$HOST:/root/kvprobe/*.txt" "$OUT/" 2>/dev/null
cat "$OUT/summary.txt"
