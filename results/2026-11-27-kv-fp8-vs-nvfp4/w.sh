cd /home/celes/inkling-evidence/kv
N=/nix/store/id4vdd28ca6q6myzg524av1c65528rc6-basalt-inkling2-nvfp4kv-0.5.7
M=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
K=/home/celes/inkling-models/inkling2-bf16-base.kld
echo "tiny" > /dev/null
for kv in fp8 nvfp4; do
  timeout 600 $N/bin/basalt --model $M --tokens 1,2,3,4,5,6,7,8 --kv $kv --max-context 1048576 --max-new 4 2>&1 | grep -v "^T " > cap1m-$kv.txt
done
for kv in k8v4 q4_0; do
  $N/bin/basalt-bench --model $M --quality 100 --kld-base $K -- --kv $kv > kld-patched-$kv.txt 2>&1
done
echo DONE > w.done
