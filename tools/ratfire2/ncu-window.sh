#!/usr/bin/env bash
# Nsight Compute window: stop production, profile G2 (IQ) and N (native) expert kernels in decode, restore. Usage: ncu-window.sh <results-dir>
set -u
HERE=$(cd "$(dirname "$0")" && pwd); HOST=${HOST:-root@192.168.133.3}; OUT=${1:?results dir}; mkdir -p "$OUT"
IQB=/nix/store/x954bpfmmldh2rvzi7zcyb50wwdlfyrp-basalt-inkling2-ratfire-iq-0.5.7
R() { local i rc; for i in 1 2 3; do ssh -n -o BatchMode=yes -o ConnectTimeout=15 "$HOST" "$@"; rc=$?; [ $rc -ne 255 ] && return $rc; sleep 5; done; return 255; }   # retry only connection failures (255)
put() { for _ in 1 2 3; do scp -q "$1" "$HOST:$2" && return 0; sleep 2; done; return 1; }
put "$HERE/gpu-experiment.sh" /root/gpu-experiment.sh && put "$HERE/exp/quality.env" /root/quality.env && put "$HERE/ncu-job.sh" /root/ncu-job.sh || exit 1
W=$(R "bash /root/gpu-experiment.sh begin /root/quality.env" | tail -1)
case $W in /var/lib/inkling2-rtx/ratfire2/window-*) ;; *) echo "preflight failed, production untouched: $W"; exit 1;; esac
T0=$(date +%s)
restore() { trap - EXIT INT TERM; R "bash /root/gpu-experiment.sh restore $W" | tee "$OUT/restore.log"; echo "window seconds $(( $(date +%s) - T0 ))" | tee -a "$OUT/restore.log"; }
trap restore EXIT INT TERM
R "bash /root/gpu-experiment.sh stop $W" || exit 1
R "rm -f /root/prof2/summary.txt; JOB_TIMEOUT=600 ENG=$IQB/bin/basalt BENCH=$IQB/bin/basalt-bench nohup bash -c 'bash /root/ncu-job.sh G2 /var/lib/vllm/models/ratfire2-G2-IQ3_S-nativedense-dspark.basalt; bash /root/ncu-job.sh N /var/lib/vllm/models/Inkling-2-Mini-NVFP4-MX8.basalt' > /root/prof2.log 2>&1 &"
for _ in $(seq 1 270); do sleep 10; n=$(R 'cat /root/prof2/summary.txt 2>/dev/null | grep -c csv'); [ "${n:-0}" -ge 2 ] && break; done
scp -q "$HOST:/root/prof2/*.csv" "$HOST:/root/prof2/*.bench.txt" "$HOST:/root/prof2/summary.txt" "$OUT/" 2>/dev/null
cat "$OUT/summary.txt"
