#!/usr/bin/env bash
# Host-side: profile the expert gate_up / down kernels of one pack in steady decode with Nsight Compute, via basalt-bench's
# decode fixture. Usage: BENCH=... ENG=... ncu-job.sh <tag> <model> ; output /root/prof2/<tag>.ncu-rep and <tag>.csv
set -u
TAG=$1; MODEL=$2; BIN=${ENG:?}; BENCH=${BENCH:?}
NCU=/nix/store/06y381q4rmrzsabv41h1f1ryx79z7g6x-cuda13.4-nsight_compute-2026.3.1.2/bin/ncu
SKIP=${SKIP:-4000}; COUNT=${COUNT:-200}; LOCK=/run/arcane-gpu/5090.lock
mkdir -p /root/prof2
cat > /root/prof2/engine-$TAG.sh <<EOS
#!/usr/bin/env bash
case " \$* " in *" --serve "*) ;; *) exec $BIN "\$@";; esac
exec $NCU --target-processes all -k regex:"^(gate_up|down)_kernel" --launch-skip $SKIP --launch-count $COUNT \
  --section SpeedOfLight --section MemoryWorkloadAnalysis --section Occupancy --section LaunchStats --section WarpStateStats \
  --section ComputeWorkloadAnalysis --section InstructionStats -f -o /root/prof2/$TAG $BIN "\$@"
EOS
chmod +x /root/prof2/engine-$TAG.sh
BASALT_NVFP4_READER=d1 BASALT_NVFP4_WRITER=f6 BASALT_XT_U=3 timeout ${JOB_TIMEOUT:-1500} flock -xn $LOCK $BENCH --model $MODEL -t conv --engine /root/prof2/engine-$TAG.sh -- --kv nvfp4 > /root/prof2/$TAG.bench.txt 2>&1
echo "$TAG bench rc=$?" >> /root/prof2/summary.txt
# a timed-out bench can leave its profiled engine holding the GPU; stop only compute processes started from this job's wrapper
for pid in $(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null); do
  if tr '\0' ' ' < /proc/$pid/cmdline 2>/dev/null | grep -q "/root/prof2/\|$BIN"; then kill $pid 2>/dev/null; echo "$TAG killed leftover pid $pid" >> /root/prof2/summary.txt; fi
done
sleep 3
[ -f /root/prof2/$TAG.ncu-rep ] && $NCU --import /root/prof2/$TAG.ncu-rep --page details --csv > /root/prof2/$TAG.csv 2>/dev/null
echo "$TAG csv rows $(wc -l < /root/prof2/$TAG.csv 2>/dev/null)" >> /root/prof2/summary.txt
