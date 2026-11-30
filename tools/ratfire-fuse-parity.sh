#!/usr/bin/env bash
# Stop production, run the decode-fusion parity tests of a -tests build (masks 0 1 2 3), start production again.
# Usage: ratfire-fuse-parity.sh <tests-store-path> <outdir>
set -u
T=$1; OUT=$2; LOCK=/run/arcane-gpu/5090.lock
mkdir -p "$OUT"; cd "$OUT"
systemctl stop inkling2-rtx
t0=$(date +%s)
"$T/bin/inkling2_decode_fuse_parity" > parity-fuse.txt 2>&1; echo "exit=$?" >> parity-fuse.txt
for m in 0 1 2 3; do
  BASALT_INK_FUSE=$m BASALT_NVFP4_READER=d1 timeout 600 "$T/bin/inkling2_kv_nvfp4_parity" > kvnvfp4-f$m.txt 2>&1; echo "exit=$?" >> kvnvfp4-f$m.txt
  BASALT_INK_FUSE=$m timeout 600 "$T/bin/inkling2_kernels_parity" > kernels-f$m.txt 2>&1; echo "exit=$?" >> kernels-f$m.txt
done
echo "gpu seconds $(( $(date +%s) - t0 ))" > duration.txt
systemctl reset-failed inkling2-rtx 2>/dev/null; systemctl start --no-block inkling2-rtx
for t in kvnvfp4 kernels; do for m in 1 2 3; do
  if diff <(grep -v -iE 'ms|us\b|time|tok/s|GB/s' $t-f0.txt) <(grep -v -iE 'ms|us\b|time|tok/s|GB/s' $t-f$m.txt) > /dev/null; then echo "$t f$m: identical to f0"; else echo "$t f$m: DIFFERS from f0"; fi
done; done
tail -2 parity-fuse.txt; grep -h "exit=" *.txt | sort | uniq -c; cat duration.txt
