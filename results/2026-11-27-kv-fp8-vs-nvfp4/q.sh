cd /home/celes/inkling-evidence/kv
/nix/store/8ni0r4a7zsyyajknm7bs654nifwaa84j-basalt-inkling2-0.5.7/bin/basalt-bench --model /home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt --quality 100 --kld-base /home/celes/inkling-models/inkling2-bf16-base.kld -- --kv fp8 > kld-pinned-fp8.txt 2>&1
/nix/store/id4vdd28ca6q6myzg524av1c65528rc6-basalt-inkling2-nvfp4kv-0.5.7/bin/basalt-bench --model /home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt --quality 100 --kld-base /home/celes/inkling-models/inkling2-bf16-base.kld -- --kv fp8 > kld-patched-fp8.txt 2>&1
/nix/store/id4vdd28ca6q6myzg524av1c65528rc6-basalt-inkling2-nvfp4kv-0.5.7/bin/basalt-bench --model /home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt --quality 100 --kld-base /home/celes/inkling-models/inkling2-bf16-base.kld -- --kv nvfp4 > kld-patched-nvfp4.txt 2>&1
echo DONE > q.done
