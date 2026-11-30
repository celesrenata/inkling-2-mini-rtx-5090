#!/usr/bin/env bash
# Quick weight-quality screen: wikitext KLD vs the BF16 base (basalt-bench --quality 100 --kld-base) for several packs.
# Stops production, runs the jobs under the lease, restores production through a trap. Usage: quality-window.sh <results-dir>
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
HOST=${HOST:-root@192.168.133.3}
OUT=${1:?results dir}; mkdir -p "$OUT"
BENCH=${BENCH:-/nix/store/x954bpfmmldh2rvzi7zcyb50wwdlfyrp-basalt-inkling2-ratfire-iq-0.5.7/bin/basalt-bench}
R() { local i rc; for i in 1 2 3; do ssh -n -o BatchMode=yes -o ConnectTimeout=15 "$HOST" "$@"; rc=$?; [ $rc -ne 255 ] && return $rc; sleep 5; done; return 255; }   # retry only connection failures (255)
put() { for _ in 1 2 3; do scp -q "$1" "$HOST:$2" && return 0; sleep 2; done; return 1; }
PACKS=${PACKS:-"N:Inkling-2-Mini-NVFP4-MX8.basalt A-mse:ratfire2-A-mse-allnvfp4-dspark.basalt G2:ratfire2-G2-IQ3_S-nativedense-dspark.basalt G1:ratfire2-G1-IQ3_S-dspark.basalt"}
put "$HERE/gpu-experiment.sh" /root/gpu-experiment.sh && put "$HERE/exp/quality.env" /root/quality.env || exit 1
for p in $PACKS; do f=/var/lib/vllm/models/${p#*:}; R "head -c 8 $f 2>/dev/null | grep -q BASALTMF" || { echo "pack missing or not a .basalt file: $f; production untouched"; exit 1; }; done
W=$(R "bash /root/gpu-experiment.sh begin /root/quality.env" | tail -1)
case $W in /var/lib/inkling2-rtx/ratfire2/window-*) ;; *) echo "preflight failed, production untouched: $W"; exit 1;; esac
echo "$W" > "$OUT/window-dir.txt"
T0=$(date +%s)
restore() { trap - EXIT INT TERM; R "bash /root/gpu-experiment.sh restore $W" | tee "$OUT/restore.log"; echo "window seconds $(( $(date +%s) - T0 ))" | tee -a "$OUT/restore.log"; }
trap restore EXIT INT TERM
R "bash /root/gpu-experiment.sh stop $W" || exit 1
# the job script runs on the host under flock and a per-job timeout; one job cannot hold the card past its timeout
NPACKS=$(echo $PACKS | wc -w)
ssh -o BatchMode=yes "$HOST" "cat > /root/rf2-quality.sh" <<JOB
#!/usr/bin/env bash
M=/var/lib/vllm/models
KLD=/home/celes/inkling-models/inkling2-bf16-base.kld
LOCK=/run/arcane-gpu/5090.lock
mkdir -p /root/rf2-quality
PACKS="$PACKS"
for p in \$PACKS; do
  n=\${p%%:*}; f=\${p#*:}
  t0=\$(date +%s)
  BASALT_NVFP4_READER=d1 BASALT_NVFP4_WRITER=f6 timeout \${JOB_TIMEOUT:-900} flock -xn \$LOCK $BENCH --model \$M/\$f --quality 100 --kld-base \$KLD -- --kv nvfp4 > /root/rf2-quality/\$n.txt 2>&1
  echo "\$n rc=\$? \$((\$(date +%s)-t0))s" >> /root/rf2-quality/summary.txt
done
JOB
R "rm -f /root/rf2-quality/summary.txt; nohup bash /root/rf2-quality.sh > /root/rf2-quality.log 2>&1 &"
for _ in $(seq 1 240); do
  sleep 10
  n=$(R 'cat /root/rf2-quality/summary.txt 2>/dev/null | wc -l'); [ "${n:-0}" -ge "$NPACKS" ] && break
done
scp -q "$HOST:/root/rf2-quality/*" "$OUT/" 2>/dev/null
cat "$OUT/summary.txt" 2>/dev/null
