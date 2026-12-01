#!/usr/bin/env bash
# Host side (root): run the Inkling server by hand on 127.0.0.1:18081 with the unit's settings and a chosen engine and
# environment, with inkling2-rtx stopped. No systemd restarts, so no start limit.
#   serve.sh start <tag> <engine-bin> [K=V ...]   start, wait until healthy (draft log /var/lib/inkling2-rtx/rf3/<tag>.draft)
#   serve.sh stop                                 stop the hand-run server
set -u
D=/var/lib/inkling2-rtx/rf3; mkdir -p $D; chown vllm:vllm $D
case $1 in
start)
  TAG=$2; BIN=$3; shift 3
  ENVS=(ARCANE_GPU_LOCK=/run/arcane-gpu/5090.lock BASALT_BATCH_SPEC_MAX=7 BASALT_BATCH_SPEC_MIN=1 BASALT_CKPT_MSG=2
        BASALT_CKPT_MSG_IDS=200000,200001,200002,200003 BASALT_CKPT_SLOT_ALL=1 BASALT_CKPT_STRIDE=2048 BASALT_NVFP4_READER=d1
        BASALT_NVFP4_WRITER=f6 BASALT_PROMPT_ATTN=fp8 BASALT_PROMPT_QUANTUM=4096 BASALT_XT_U=3 HOME=/var/lib/inkling2-rtx
        XDG_CACHE_HOME=/var/lib/inkling2-rtx/cache PATH=$PATH "$@")
  rm -f $D/$TAG.draft $D/$TAG.draft.batch
  runuser -u vllm -- env -i "${ENVS[@]}" /nix/store/bya4ansy58az5133kryqp2cvrxbnz8qy-python3-3.14.10/bin/python3 \
    /nix/store/fp2xscy37j0666xxrmp23m8k35gclfvb-gpu_launch.py /nix/store/pxchzsqwkwxsni5bbjydq9pj56c53vwq-inkling2-candidate/bin/inkling2-api \
    --model /var/lib/vllm/models/ratfire2-A-f6-allnvfp4-dspark.basalt --host 127.0.0.1 --port 18081 --alias inkling-2-mini \
    --kv nvfp4 --parallel 6 --max-context 262144 --engine-bin "$BIN" --prompt-cache 24 --checkpoint-pool-mib 8192 \
    --draft-log $D/$TAG.draft > $D/$TAG.server.log 2>&1 &
  echo $! > $D/server.pid
  for _ in $(seq 1 200); do sleep 3; curl -sf -m3 http://127.0.0.1:18081/health >/dev/null && { echo "up $TAG"; exit 0; }
    kill -0 "$(cat $D/server.pid)" 2>/dev/null || { echo "died $TAG"; tail -20 $D/$TAG.server.log; exit 1; }; done
  echo "not ready $TAG"; exit 1;;
stop)
  p=$(cat $D/server.pid 2>/dev/null) || exit 0
  pkill -TERM -P "$p" 2>/dev/null; kill -TERM "$p" 2>/dev/null
  for _ in $(seq 1 60); do kill -0 "$p" 2>/dev/null || break; sleep 1; done
  for _ in $(seq 1 30); do pgrep -u vllm -f -- "bin/basalt --serve" >/dev/null || break; sleep 1; done
  pgrep -u vllm -fa -- "bin/basalt --serve" && echo "engine still running" || echo stopped;;
esac
