#!/usr/bin/env bash
# RATFIRE Scurry window 1, host side (root, production stopped by gpu-experiment.sh stop): the GPU parity binaries of
# patches 0043-0045, the window-attention bench, then engine start probes (no requests) that print the card plan and the
# KV pool for each drafter KV format at the production geometry and at one slot of 1,048,576.
#   TESTS=/nix/store/...-dkv4-tests/bin  BASALT=/nix/store/...-dkv4/bin/basalt  MODEL=<pack>  bash w1-job.sh
set -u
TESTS=${TESTS:?}; BASALT=${BASALT:?}; MODEL=${MODEL:?}
LOCK=/run/arcane-gpu/5090.lock; O=/root/rf3-w1; rm -rf $O; mkdir -p $O
run() { local n=$1; shift; timeout 600 flock -xn $LOCK "$@" > $O/$n.txt 2>&1; echo "$n rc=$?" >> $O/summary.txt; }
run dspark_parity $TESTS/inkling2_dspark_parity
run gqa_window_parity $TESTS/gqa_window_parity
run gqa_window_bench $TESTS/gqa_window_parity --bench
probe() { # <name> <dspark kv> <parallel> <max-context> [extra env]
  local n=$1 kv=$2 par=$3 ctx=$4; shift 4
  printf 'QUIT\n' | env BASALT_DSPARK_KV=$kv "$@" BASALT_NVFP4_READER=d1 BASALT_NVFP4_WRITER=f6 timeout 300 flock -xn $LOCK \
    $BASALT --serve --model $MODEL --kv nvfp4 --max-context $ctx --prompt-cache 24 --checkpoint-pool-mib 8192 $( [ "$par" -gt 1 ] && echo --batch $par ) \
    --gpu 0 --grammar on > $O/probe-$n.txt 2>&1
  echo "probe $n rc=$? | $(grep -a -E 'card plan' $O/probe-$n.txt | head -1 | cut -c1-260) | $(grep -a -E 'KV pool' $O/probe-$n.txt | head -1 | cut -c1-230)" >> $O/summary.txt
}
probe i8-6x256k int8 6 262144
probe f4-6x256k nvfp4 6 262144
probe f4w6-6x256k nvfp4 6 262144 BASALT_DSPARK_W=f6
probe i8-4x256k int8 4 262144
probe f4-4x256k nvfp4 4 262144
probe f4-1x1m nvfp4 1 1048576
touch $O/done
