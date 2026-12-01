#!/usr/bin/env bash
# RATFIRE Scurry window 1 from the Mac: parity binaries and allocator probes under the GPU lease, production stopped for the
# job and restored (trap) and verified by tools/ratfire2/gpu-experiment.sh.  Usage: w1-window.sh <results-dir>
# Env: TESTS, BASALT, MODEL (host paths), HOST (default root@192.168.133.3), FORCE=1 to skip the idle guard.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); RF2="$HERE/../ratfire2"; HOST=${HOST:-root@192.168.133.3}; OUT=${1:?results dir}; mkdir -p "$OUT"
TESTS=${TESTS:?}; BASALT=${BASALT:?}; MODEL=${MODEL:-/var/lib/vllm/models/ratfire2-A-f6-allnvfp4-dspark.basalt}
R() { local i rc; for i in 1 2 3; do ssh -n -o BatchMode=yes -o ConnectTimeout=15 "$HOST" "$@"; rc=$?; [ $rc -ne 255 ] && return $rc; sleep 5; done; return 255; }
put() { for _ in 1 2 3; do scp -q "$1" "$HOST:$2" && return 0; sleep 2; done; return 1; }
idle=$(R 'L=$(ls -t /var/lib/inkling2-rtx/.cache/basalt/*/engine.log | head -1); echo $(( $(date +%s) - $(stat -c %Y "$L") ))')
echo "engine log idle for ${idle}s"
if [ "${FORCE:-0}" != 1 ] && [ "${idle:-0}" -lt 180 ]; then echo "recent traffic; wait or FORCE=1"; exit 3; fi
put "$RF2/gpu-experiment.sh" /root/gpu-experiment.sh && put "$RF2/exp/quality.env" /root/quality.env && put "$HERE/w1-job.sh" /root/rf3-w1-job.sh || exit 1
W=$(R "bash /root/gpu-experiment.sh begin /root/quality.env" | tail -1)
case $W in /var/lib/inkling2-rtx/ratfire2/window-*) ;; *) echo "preflight failed, production untouched: $W"; exit 1;; esac
echo "$W" > "$OUT/window-dir.txt"
T0=$(date +%s)
restore() { trap - EXIT INT TERM; R "bash /root/gpu-experiment.sh restore $W" | tee "$OUT/restore.log"; echo "window seconds $(( $(date +%s) - T0 ))" | tee -a "$OUT/restore.log"; }
trap restore EXIT INT TERM
R "bash /root/gpu-experiment.sh stop $W" || exit 1
R "TESTS=$TESTS BASALT=$BASALT MODEL=$MODEL nohup bash /root/rf3-w1-job.sh > /root/rf3-w1.log 2>&1 &"
for _ in $(seq 1 120); do sleep 10; R 'test -f /root/rf3-w1/done' && break; done
scp -q "$HOST:/root/rf3-w1/*.txt" "$OUT/" 2>/dev/null
cat "$OUT/summary.txt"
