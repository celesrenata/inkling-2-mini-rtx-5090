#!/usr/bin/env bash
# Host-side: engine start probes (no requests) that print the card plan and KV pool for a pack at several --max-context values.
set -u
BASALT=${BASALT:?}; LOCK=/run/arcane-gpu/5090.lock; M=/var/lib/vllm/models; O=/root/kvprobe; mkdir -p $O; rm -f $O/summary.txt
for p in $PACKS; do
  n=${p%%:*}; f=${p#*:}
  for ctx in $CTXS; do
    printf 'QUIT\n' | env ${ENVX:-} BASALT_NVFP4_READER=d1 BASALT_NVFP4_WRITER=f6 timeout 240 flock -xn $LOCK $BASALT --serve --model $M/$f --gpu 0 --max-context $ctx --kv nvfp4 --ppl-out /dev/null > $O/$n-$ctx.txt 2>&1
    echo "$n $ctx rc=$? | $(grep -a -E 'KV pool' $O/$n-$ctx.txt | head -1 | cut -c1-230)" >> $O/summary.txt
  done
done
touch $O/done
