#!/usr/bin/env bash
# Per-layer sensitivity sweep window. Usage: sens-window.sh <results-dir>
set -u
HERE=$(cd "$(dirname "$0")" && pwd); HOST=${HOST:-root@192.168.133.3}; OUT=${1:?results dir}; mkdir -p "$OUT"
BENCH=${BENCH:-/nix/store/x954bpfmmldh2rvzi7zcyb50wwdlfyrp-basalt-inkling2-ratfire-iq-0.5.7/bin/basalt-bench}
S=/home/celes/inkling-models/ratfire2/sens
R() { local i rc; for i in 1 2 3; do ssh -n -o BatchMode=yes -o ConnectTimeout=15 "$HOST" "$@"; rc=$?; [ $rc -ne 255 ] && return $rc; sleep 5; done; return 255; }   # retry only connection failures (255)
put() { for _ in 1 2 3; do scp -q "$1" "$HOST:$2" && return 0; sleep 2; done; return 1; }
put "$HERE/gpu-experiment.sh" /root/gpu-experiment.sh && put "$HERE/exp/quality.env" /root/quality.env && put "$HERE/sens-job.sh" /root/sens-job.sh && put "$HERE/pack_hybrid.py" /home/celes/inkling-models/ratfire2/pack_hybrid.py || exit 1
W=$(R "bash /root/gpu-experiment.sh begin /root/quality.env" | tail -1)
case $W in /var/lib/inkling2-rtx/ratfire2/window-*) ;; *) echo "preflight failed, production untouched: $W"; exit 1;; esac
echo "$W" > "$OUT/window-dir.txt"
R "BENCH=$BENCH CHUNKS=${CHUNKS:-20} nohup bash /root/sens-job.sh > /root/sens-job.log 2>&1 &"
for _ in $(seq 1 90); do R "test -f $S/ready" && break; R "test -f $S/done" && { echo "job ended before ready"; scp -q "$HOST:$S/summary.txt" "$OUT/" ; exit 1; }; sleep 5; done
T0=$(date +%s)
restore() { trap - EXIT INT TERM; R "bash /root/gpu-experiment.sh restore $W" | tee "$OUT/restore.log"; echo "window seconds $(( $(date +%s) - T0 ))" | tee -a "$OUT/restore.log"; }
trap restore EXIT INT TERM
R "bash /root/gpu-experiment.sh stop $W" || exit 1
R "touch $S/GO"
for _ in $(seq 1 330); do sleep 10; R "test -f $S/done" && break; done
scp -q "$HOST:$S/summary.txt" "$HOST:$S/*.txt" "$OUT/" 2>/dev/null
cat "$OUT/summary.txt"
