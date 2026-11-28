# Expert decode tuning: GPU run plan for the orchestrator
Background, variants and estimates: `expert-decode.md`. **Nothing here has run on a GPU.** The commands were not executed. Flag forms are copied from `ultra-context-run-plan.md`, `nvfp4-reader-test-plan.md` and `results/2026-11-27-basalt-baseline/run.sh`; anything else is marked unverified.
## Preconditions (need the user's yes)
- A GPU window. `qwen27b.service` holds `/run/arcane-gpu/5090.lock`; stopping and restarting it is the orchestrator's decision. Check `nvidia-smi` shows the card free before every step. Restart the service when the window ends.
- `BASALT_XT_TUNE` is off by default. A variant is only ever selected by the environment of the process that runs it. Order of use: parity (step 1) must pass for a variant before any measurement of it counts.
- The `p16ef` variant uses an L2 cache-hinted `cp.async` that nobody has run on sm_120 (the 8-byte hinted form traps there). It is last in every list. A trap ends the process; run it in its own invocation.
## 0. Variables (host)
```
REPO=<checkout of this repo at the expert-tune branch (or main after the merge)>
XT=$(nix build $REPO#basalt-expert --no-link --print-out-paths)         # carries 0001..0006 + 0201..0202
XTT=$(nix build $REPO#basalt-expert-tests --no-link --print-out-paths)  # adds the GPU test binaries (built, not run, by the nix check)
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
NCU=/nix/store/06y381q4rmrzsabv41h1f1ryx79z7g6x-cuda13.4-nsight_compute-2026.3.1.2/bin/ncu
LOCK=/run/arcane-gpu/5090.lock
OUT=/home/celes/inkling-evidence/expert-decode/$(date +%F); mkdir -p $OUT; cd $OUT
VARIANTS="off fin p16 p16n4 p16r128 fin,p16n4 fin,p16r128"     # p16ef separately, last
```
Prefix every GPU command with `flock --exclusive --nonblock $LOCK` (below `flock -xn $LOCK`).
## 1. Parity (bits of tuned = default), the gate for everything else
```
flock -xn $LOCK $XTT/bin/inkling2_experts_parity > parity-default.log 2>&1          # the existing test, default kernels
flock -xn $LOCK $XTT/bin/inkling2_experts_tune_parity > parity-tune.log 2>&1        # every variant but p16ef, then p16ef last
for v in fin p16 p16n4 p16r128; do                                                  # the existing test through the environment
  BASALT_XT_TUNE=$v flock -xn $LOCK $XTT/bin/inkling2_experts_parity > parity-env-$v.log 2>&1
done
```
`inkling2_experts_tune_parity` takes variant tokens as arguments to run a subset (`... fin p16n4`, `a,b` combines). It prints one line per variant and format: `N of N calls bitwise = the default kernels`, and a `FAIL` line with the differing arrays for any case; the last line is `PASSED (0 failures)`. Its default list ends with `p16ef`; to keep a trap from hiding the others run `inkling2_experts_tune_parity fin p16 p16n4 p16r128 fin,p16n4 fin,p16r128` first and `... p16ef` alone after. Pass: exit 0 and 0 failures. Any FAIL: stop, do not measure that variant, return the log.
The same binary also repeats the existing `experts_parity` (CPU reference, windows alone vs batched, experts off the card) under each variant.
## 2. Micro-benchmark per variant (`--bench`: us per call, GB/s)
```
for v in $VARIANTS; do
  BASALT_XT_TUNE=$v flock -xn $LOCK $XTT/bin/inkling2_experts_parity --bench > bench-$v.txt 2>&1
done
BASALT_XT_TUNE=p16ef flock -xn $LOCK $XTT/bin/inkling2_experts_parity --bench > bench-p16ef.txt 2>&1
```
Rows 1, 4, 8, 64, 256, 320 for NVFP4 and MXFP8, with random routing and one routing. Rows 1, 4 and 8 are the small-pair shapes the variants change (pairs below 128: up to 15 rows at k=8); rows 64 and above are unchanged by design and are the control. `GB/s` is unique expert blob bytes over (gate/up + down) time: compare against 1,792 GB/s peak (5090) as a ratio only; record the `--hardware` output (`basalt-bench --hardware`) beside it.
## 3. ncu on gate_up and down (the metrics of `results/2026-11-28-ncu-decode/`)
The kernel names change shape: `Cfg<40,2304,8,64,3>` becomes `Cfg<40,2304,8,64,3,0>` (default argument) and the tuned ones `...,3,1>`, `...,4,1>`, `8,128,3,1>`, so use a regex and read the template arguments off the output. `dram__bytes_read.sum` is n/a on this driver (it printed `(!) n/a`); the DRAM figure is `dram__throughput.avg.pct_of_peak_sustained_elapsed`.
The decode launches are the last ones of a run whose prompt is 32K random tokens (`profile.md`). Pass 1 counts them, pass 2 profiles the last 6 of each kernel:
```
KV=nvfp4; N_NEW=256
TOK=$(python3 -c "import random; random.seed(1); print(','.join(str(random.randrange(1000, 100000)) for _ in range(32768)))")   # unverified: the ids of the 2026-11-28 run are not recorded; any 32K random prompt of the same length will do
for v in off fin p16 p16n4 p16r128 fin,p16n4; do
  for K in gate_up_kernel down_kernel; do
    BASALT_XT_TUNE=$v BASALT_NVFP4_READER=d1 flock -xn $LOCK $NCU --kernel-name regex:$K --metrics gpu__time_duration.sum --csv \
      $XT/bin/basalt --model $PACK --tokens $TOK --kv $KV --max-context 34816 --max-new $N_NEW > ncu-count-$K-$v.csv 2>&1
    N=$(grep -c '^"[0-9]*","' ncu-count-$K-$v.csv)
    BASALT_XT_TUNE=$v BASALT_NVFP4_READER=d1 flock -xn $LOCK $NCU --kernel-name regex:$K --launch-skip $((N-6)) --launch-count 6 --set full \
      --metrics dram__throughput.avg.pct_of_peak_sustained_elapsed,gpu__time_duration.sum,sm__throughput.avg.pct_of_peak_sustained_elapsed,sm__warps_active.avg.pct_of_peak_sustained_active,launch__registers_per_thread,launch__occupancy_limit_registers,launch__occupancy_limit_shared_mem,launch__occupancy_limit_blocks,launch__grid_size,smsp__inst_executed.sum,l1tex__data_bank_conflicts_pipe_lsu_mem_shared_op_ld.sum \
      $XT/bin/basalt --model $PACK --tokens $TOK --kv $KV --max-context 34816 --max-new $N_NEW > ncu-$K-$v.txt 2>&1
  done
done
```
`--max-context 34816` is the pool the 2026-11-28 run reported (`KV pool: ... 34816 positions`). ncu locks clocks, so durations are a little above the nsys figures; compare variants only against `off` from the same ncu session. Record for each row: duration, DRAM % of peak, SM %, warps active, registers, and the occupancy limits. Baseline to compare against (`profile.md`): gate_up 66 to 82 us, 63 to 66%; down 44 us, 58%, 82/83 registers. Target (estimate, not measured): about 85% DRAM for both, down first.
`launch__occupancy_limit_blocks` and `launch__occupancy_limit_shared_mem` are standard ncu section names used in `nvfp4-reader-test-plan.md`; `launch__occupancy_limit_blocks` is the one not used in this repo before (unverified; drop it if ncu rejects it).
## 4. nsys: the decode window summary
```
for v in off fin p16 p16n4 p16r128 fin,p16n4; do
  BASALT_XT_TUNE=$v BASALT_NVFP4_READER=d1 flock -xn $LOCK nsys profile -o nsys-$v --force-overwrite true \
    $XT/bin/basalt --model $PACK --tokens $TOK --kv nvfp4 --max-context 34816 --max-new 256 > run-$v.txt 2>&1
  nsys stats -r cuda_gpu_kern_sum --format csv nsys-$v.nsys-rep > kern-$v.csv
done
```
(`nsys profile -o` and `nsys stats -r cuda_gpu_kern_sum` are the forms behind `results/2026-11-28-nsys/`; the exact `nsys profile` flags of that run were not recorded: unverified.) From each `kern-*.csv` read `xt::gate_up_kernel` and `xt::down_kernel` total and average time; decode windows = the count of `down_kernel` launches divided by the layer count; the profile of `profile.md` divided decode-only kernels by 242 windows at 32K. The expert part of the window was about 5.3 ms of 9.43 ms.
## 5. `basalt-bench` decode fixtures (copied from `results/2026-11-27-basalt-baseline/run.sh`)
```
for v in $VARIANTS; do
  BASALT_XT_TUNE=$v BASALT_NVFP4_READER=d1 flock -xn $LOCK $XT/bin/basalt-bench --model $PACK \
    -t conv,struct,prose -p 16384,65536,131072 --seed 1 -- --kv nvfp4 --max-context 262144 > bench-fixtures-$v.txt 2>&1
done
```
One run each, cold, as in `benchmarks.md`. Compare decode tok/s per fixture against `off`. The fixtures speculate (DSpark drafter), so run-to-run acceptance noise exists; the generated tokens must still be identical (next step).
## 6. Output identity and wikitext KLD (identical by construction; this checks it)
```
KLD=/home/celes/inkling-models/inkling2-bf16-base.kld
for v in $VARIANTS; do
  BASALT_XT_TUNE=$v BASALT_NVFP4_READER=d1 flock -xn $LOCK $XT/bin/basalt-bench --model $PACK --quality 100 \
    --kld-base $KLD -- --kv nvfp4 > kld-$v.txt 2>&1
done
for v in $VARIANTS; do diff <(grep -v -i "ms\|tok/s\|time\| us" kld-off.txt) <(grep -v -i "ms\|tok/s\|time\| us" kld-$v.txt) && echo "$v identical"; done
```
Pass: every variant prints `identical`, i.e. PPL, KLD mean, p99 and top-1 agree to the last printed digit (the timing lines are filtered out; read the unfiltered files if a diff shows only timing differences). The `--quality 100 --kld-base` form is copied from `ultra-context-run-plan.md` (`q.sh`). Reference rows for nvfp4 KV (`kv-precision.md`): PPL 7.0803, KLD mean 0.00665, p99 0.0606, top-1 96.43%. Any difference in the numbers means a numerics change: stop and return the files.
## 7. Optional: b12x (FlashInfer fused MoE) at this model's shape, not integrated
Only a reference measurement of another implementation on the same card; it changes nothing in this repo. Needs a Python environment with FlashInfer on the host (not installed here: unverified) and the GPU.
```
git clone --depth 1 https://github.com/flashinfer-ai/flashinfer /tmp/flashinfer-main
less /tmp/flashinfer-main/benchmarks/bench_b12x_mxfp4_moe.py      # confirm the flag names below before running
flock -xn $LOCK python3 /tmp/flashinfer-main/benchmarks/bench_b12x_mxfp4_moe.py --help
```
The shape to request, once `--help` confirms the argument names (they were not confirmed from this machine; `<...>` marks names to fill in): hidden size 2304, intermediate size 1152, 128 experts, top-8, tokens 1 to 8 only:
```
for T in 1 2 3 4 5 6 7 8; do
  flock -xn $LOCK python3 /tmp/flashinfer-main/benchmarks/bench_b12x_mxfp4_moe.py <hidden-flag> 2304 <intermediate-flag> 1152 <experts-flag> 128 <topk-flag> 8 <tokens-flag> $T
done > b12x-$(date +%F).txt 2>&1
```
b12x is MXFP4 (4-bit E2M1 with 32-value E8M0 scales) and may run FP4 activations (W4A4), which this task excludes for Basalt; record whether the run used 16-bit activations. Compare its us per call to the `--bench` rows 1 to 8 of step 2 (gate/up + down together); the weights bytes differ (MXFP4 vs NVFP4 blocks), so also report GB/s from its own byte count.
## Return
`parity-*.log`, `bench-*.txt`, `ncu-*.txt` and the count CSVs, `kern-*.csv`, `bench-fixtures-*.txt`, `kld-*.txt` with the diff output, `b12x-*.txt` if run, and the `$XT` store path. Stop at the first parity FAIL, trap, non-zero exit or refusal and return that file with the message.
