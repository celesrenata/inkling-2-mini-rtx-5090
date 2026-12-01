#!/usr/bin/env bash
# Host side (root), RATFIRE Stampede P5/P8: the private-port server (18177) with its engine under Nsight Compute, run as
# root (RmProfilingAdminOnly=1), HOME under /root/prof. inkling2-rtx must be stopped.
#   ncu-serve.sh up <tag> <engine-bin> <kernel-regex> <skip> <count> [K=V ...]   report -> /root/prof/<tag>.ncu-rep
#   ncu-serve.sh down
set -u
NCU=/nix/store/06y381q4rmrzsabv41h1f1ryx79z7g6x-cuda13.4-nsight_compute-2026.3.1.2/bin/ncu
P=/root/prof; mkdir -p $P/home/cache
case $1 in
up)
  TAG=$2; BIN=$3; RX=$4; SKIP=$5; COUNT=$6; shift 6
  cat > $P/ncu-engine.sh <<EOF
#!/usr/bin/env bash
case " \$* " in *" --serve "*) ;; *) exec $BIN "\$@";; esac
exec $NCU --target-processes all -k regex:"$RX" --launch-skip $SKIP --launch-count $COUNT --graph-profiling node \
  --section SpeedOfLight --section MemoryWorkloadAnalysis --section Occupancy --section WarpStateStats --section LaunchStats \
  --section SchedulerStats --metrics dram__bytes_read.sum,lts__t_sectors_srcunit_tex_op_read.sum,lts__t_sector_hit_rate.pct \
  -f -o $P/$TAG $BIN "\$@"
EOF
  echo "# $(grep -aoE -- '--[a-z0-9][a-z0-9-]*' $BIN | sort -u | tr '\n' ' ')" >> $P/ncu-engine.sh
  chmod 755 $P/ncu-engine.sh
  env -i ARCANE_GPU_LOCK=/run/arcane-gpu/5090.lock BASALT_BATCH_SPEC_MAX=7 BASALT_BATCH_SPEC_MIN=1 BASALT_CKPT_MSG=2 \
    BASALT_CKPT_MSG_IDS=200000,200001,200002,200003 BASALT_CKPT_SLOT_ALL=1 BASALT_CKPT_STRIDE=2048 BASALT_NVFP4_READER=d1 \
    BASALT_NVFP4_WRITER=f6 BASALT_PROMPT_ATTN=fp8 BASALT_PROMPT_QUANTUM=4096 BASALT_XT_U=3 BASALT_DSPARK_KV=nvfp4 \
    HOME=$P/home XDG_CACHE_HOME=$P/home/cache PATH=$PATH "$@" \
    /nix/store/bya4ansy58az5133kryqp2cvrxbnz8qy-python3-3.14.10/bin/python3 /nix/store/fp2xscy37j0666xxrmp23m8k35gclfvb-gpu_launch.py \
    /nix/store/pxchzsqwkwxsni5bbjydq9pj56c53vwq-inkling2-candidate/bin/inkling2-api \
    --model /var/lib/vllm/models/ratfire2-A-f6-allnvfp4-dspark.basalt --host 127.0.0.1 --port 18177 --alias inkling-2-mini \
    --kv nvfp4 --parallel 6 --max-context 262144 --engine-bin $P/ncu-engine.sh --prompt-cache 24 --checkpoint-pool-mib 8192 \
    > $P/$TAG.server.log 2>&1 &
  echo $! > $P/ncu.pid
  for _ in $(seq 1 300); do sleep 3; curl -sf -m3 http://127.0.0.1:18177/health >/dev/null && { echo "up $TAG"; exit 0; }
    kill -0 "$(cat $P/ncu.pid)" 2>/dev/null || { echo "died"; tail -5 $P/$TAG.server.log; exit 1; }; done
  echo "not ready"; exit 1;;
down)
  p=$(cat $P/ncu.pid 2>/dev/null); [ -n "$p" ] && { pkill -TERM -P "$p"; kill -TERM "$p"; }
  for _ in $(seq 1 90); do pgrep -f "ncu-engine.sh|bin/basalt --serve" >/dev/null || break; sleep 1; done
  pgrep -fa "bin/basalt --serve" | head -2; echo down;;
esac
