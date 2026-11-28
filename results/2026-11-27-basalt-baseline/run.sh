#!/bin/sh
cd /home/celes/inkling-evidence
$1/bin/basalt-bench --hardware > hardware.txt 2>&1
nvidia-smi --query-gpu=pcie.link.gen.current,clocks.sm,power.draw,power.limit,temperature.gpu --format=csv > clocks-after-hw.txt
for kv in fp8 int8 fp16; do
  $1/bin/basalt-bench --model /home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt -t conv,struct,prose -p 16384,65536,131072 --seed 1 -- --kv $kv --max-context 262144 > bench-kv-$kv.txt 2>&1
  nvidia-smi --query-gpu=clocks.sm,power.draw,temperature.gpu --format=csv > clocks-$kv.txt
done
echo DONE > done.flag
