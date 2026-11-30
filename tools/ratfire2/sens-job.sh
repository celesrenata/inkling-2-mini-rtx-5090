#!/usr/bin/env bash
# Host-side per-layer sensitivity sweep (run as root by sens-window.sh). Base = native pack; layer L's experts come from the
# ISTA IQ3_S pack G2; everything else native. Builds pack L+1 while the GPU job for L runs; deletes each pack after use.
# Needs $S/GO (created by the driver after production stopped) before the first GPU job. Aborts on a failed first job.
set -u
S=/home/celes/inkling-models/ratfire2/sens; R=/home/celes/inkling-models/ratfire2
NAT=/var/lib/vllm/models/Inkling-2-Mini-NVFP4-MX8.basalt; IQP=/var/lib/vllm/models/ratfire2-G2-IQ3_S-nativedense-dspark.basalt
KLD=/home/celes/inkling-models/inkling2-bf16-base.kld; LOCK=/run/arcane-gpu/5090.lock
BENCH=${BENCH:?}; CHUNKS=${CHUNKS:-20}; LAYERS=${LAYERS:-$(seq 0 23)}
mkdir -p $S; rm -f $S/summary.txt $S/ready $S/done
build() { python3 $R/pack_hybrid.py --base $NAT --native $IQP --out $S/L$1.basalt --name sens-L$1 --native-expert-layers $1 > $S/build-L$1.log 2>&1; }
run() { # tag model
  BASALT_NVFP4_READER=d1 BASALT_NVFP4_WRITER=f6 timeout 600 flock -xn $LOCK $BENCH --model $2 --quality $CHUNKS --kld-base $KLD -- --kv nvfp4 > $S/$1.txt 2>&1
  echo "$1 rc=$? $(grep -E '^KLD mean' $S/$1.txt | head -1)" >> $S/summary.txt
}
set -- $LAYERS; first=$1
build $first || { echo "build $first failed" >> $S/summary.txt; touch $S/done; exit 1; }
touch $S/ready
while [ ! -f $S/GO ]; do sleep 1; done
run N $NAT
prev=""
for L in $LAYERS; do
  next=$(echo $LAYERS | tr ' ' '\n' | awk -v l=$L 'f{print;exit} $1==l{f=1}')
  [ -n "$next" ] && { build $next & bp=$!; }
  run L$L $S/L$L.basalt
  rm -f $S/L$L.basalt
  if [ "$L" = "$first" ] && ! grep -q "^KLD mean" $S/L$L.txt; then echo "first job failed; abort" >> $S/summary.txt; [ -n "$next" ] && kill $bp 2>/dev/null; wait; rm -f $S/L*.basalt; touch $S/done; exit 1; fi
  [ -n "$next" ] && wait $bp
done
touch $S/done
