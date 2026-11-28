cd /home/celes/inkling-evidence/kv
N=/nix/store/id4vdd28ca6q6myzg524av1c65528rc6-basalt-inkling2-nvfp4kv-0.5.7
M=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
for d in 32768 131072 262144 524288; do
 f=p\$d.ids; [ \$d = 32768 ] && f=p32k.ids
 for kv in fp8 nvfp4; do
  nvidia-smi --query-gpu=clocks.sm,power.draw,temperature.gpu --format=csv,noheader > pre-\$kv-\$d.txt
  timeout 1200 \$N/bin/basalt --model \$M --tokens-file \$f --kv \$kv --max-context \$((d+2048)) --max-new 128 2>&1 | grep -v "^T " > sweep-\$kv-\$d.txt
  nvidia-smi --query-gpu=memory.used --format=csv,noheader >> sweep-\$kv-\$d.txt
 done
done
echo DONE > s.done
