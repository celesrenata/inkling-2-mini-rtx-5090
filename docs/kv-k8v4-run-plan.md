# `--kv k8v4` and the writer fix: GPU window run plan (patches 0012 to 0015)
**Nothing in this plan has run on a GPU.** Patches 0012 to 0015 were compiled on the host and checked with `ctest -L cpu` only (both attrs: 94 of 94 passed). Design, evidence and estimates: `kv-k8v4.md`. Every number below that is not a pass condition quoted from a file is a **hypothesis** until measured.
**Nothing is run unless the orchestrator opens the window.** This plan never stops, starts or restarts `qwen27b.service`. The orchestrator owns the GPU window; every GPU command runs under `flock --exclusive --nonblock $LOCK`, which fails at once if the lock is held. Write each result to `results/YYYY-MM-DD-kv-k8v4/` (`$OUT`), with the exit code appended to each log.
## 0. Variables and builds (CPU, no GPU)
```
LOCK=/run/arcane-gpu/5090.lock
OUT=/home/celes/inkling-evidence/kv-k8v4/$(date +%F)     # copy to results/YYYY-MM-DD-kv-k8v4/ afterwards
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
BASE=/home/celes/inkling-models/inkling2-bf16-base.kld
mkdir -p $OUT
cd $REPO
K8=$(nice -n 19 ionice -c3 nix build --builders "" --max-jobs 1 --cores 4 .#basalt-k8v4-tests --no-link --print-out-paths)
WF=$(nice -n 19 ionice -c3 nix build --builders "" --max-jobs 1 --cores 4 .#basalt-nvfp4kv-writerfix-tests --no-link --print-out-paths)
```
Last built store paths: `K8=/nix/store/h5b51nnlmwcqnnh0avqhhgzbahbla5yf-basalt-inkling2-k8v4-tests-0.5.7`, `WF=/nix/store/3x4dgvv6fl6linxvp2c0hfkgw9gzawkf-basalt-inkling2-nvfp4kv-writerfix-tests-0.5.7`. Each holds `bin/basalt`, `bin/basalt-bench` and `bin/inkling2_kv_nvfp4_parity` (the parity binary exists only in `-tests` outputs). Pack and base paths are those of `results/2026-11-27-kv-fp8-vs-nvfp4/q.sh`. Read the `KV pool` line of every engine log before trusting a long run.
## 1. Item 1 re-run on `$WF` (the writer fix)
Pass conditions are written before the run.
1. Parity: `flock --exclusive --nonblock $LOCK env BASALT_NVFP4_READER=d1 $WF/bin/inkling2_kv_nvfp4_parity --all-writers --extended 2>&1 | tee $OUT/parity-writerfix.txt`. Pass: exit 0, and the `check_prepare_paths` lines show prompt-path and decode-path rows equal per mode (K and Q exact, V within the tolerances in `patches/README.md` row 0012). A failure is a finding, not a gate to loosen.
2. Default unchanged: wikitext KLD with the default writer, `flock ... $WF/bin/basalt-bench --model $PACK --quality 100 --kld-base $BASE -- --kv nvfp4`. Pass: `KLD mean 0.00665` and `same top-1 96.43%` (**verified** values of the shipped writer, `kv-precision.md`). Anything else means the fix changed the default path: stop.
3. Nine modes: for `MODE` in `legacy f6 mse legacy+r0 legacy+r16 mse+r0 mse+r16 f6+r0 f6+r16`, one process each, `env BASALT_NVFP4_WRITER=$MODE BASALT_NVFP4_READER=d1 ... --kv nvfp4 > $OUT/kld-wiki-$MODE.txt`, plus `--kv fp8` once. Record KLD mean, p99, top-1. Before the fix the `r0`/`r16` modes gave KLD 0.20 to 0.24 (`nvfp4-accuracy.md`, now known invalid); the expectation that they now land near the other modes is a **hypothesis**.
4. Teacher-forced KLD and the remaining steps of `nvfp4-accuracy-run-plan.md` (sections 3 and 4) if step 3 shows a mode worth testing, with `WRITER_ROOT=$WF`.
## 2. Parity and bench of k8v4 on `$K8`
```
flock --exclusive --nonblock $LOCK $K8/bin/inkling2_kv_nvfp4_parity --k8v4 --extended 2>&1 | tee $OUT/parity-k8v4.txt; echo "exit=${pipestatus[1]}" >> $OUT/parity-k8v4.txt
for i in 1 2 3; do flock --exclusive --nonblock $LOCK $K8/bin/inkling2_kv_nvfp4_parity --bench 2>&1 | tee $OUT/bench-kernel-$i.txt; done
```
(`pipestatus` is zsh; use `PIPESTATUS[0]` in bash.) Bench file naming follows `kv-precision.md` (`bench-kernel-*.txt`).
Pass: exit 0 and every `kv k8v4 parity:` line has `finite=1 invariant=1 launch_bound=1 batch=1`, `max_abs < 0.002`, `max_rel < 0.05`; k8v4 vs fp8 reader `max_rel < 2e-3` (proposed gate, not measured); prompt attention `max_abs/max_ref <= 4e-3`; graph check bit-equal. Record the `hash` values (reproducible across the three runs). The `k8v4` depth-0 bench line reads a ring through the k8v4 reader: not a production case. Compare the bench rows at depth 262,144 with the table in `kv-precision.md` (fp8 654/670/675 us, nvfp4 691/689/731 us, **verified**); any k8v4 time is a measurement only after this step.
If the BM32 kernel's occupancy is the cause of a slow bench, `kv-k8v4.md` records the shared sizes (53,888 B for BM32) and fallback B of the plan (K from global, ring for V only).
## 3. Wikitext KLD with `--kv k8v4`
`flock ... $K8/bin/basalt-bench --model $PACK --quality 100 --kld-base $BASE -- --kv k8v4 > $OUT/kld-wiki-k8v4.txt`, once with `BASALT_NVFP4_WRITER=legacy` (default), once with `f6`, once with `mse`. Compare with fp8 (KLD 0.00431, top-1 97.05%) and nvfp4 (0.00665, 96.43%), **verified** in `kv-precision.md`. Hypothesis from the offline report: logit error equal to fp8 for the keys and a V-only penalty, so KLD between fp8 and nvfp4, nearer fp8. Pass for the build: the run completes with finite KLD; the number is a result.
## 4. Teacher-forced KLD at 32K, 128K, 256K
Command shape of `nvfp4-accuracy-run-plan.md` section 4 (`run --profile full --tests kld --context 32K,128K,256K ... --max-context $MAXCTX`, `MAXCTX=267264`, same value for every run compared), with `--kv k8v4` and `--engine-bin $K8/bin/basalt`, writer `legacy` and `f6` (V only). Baselines (**verified**, `results/2026-11-27-quality-full/compare/compare.md`): nvfp4 against fp8 KLD 0.00636 / 0.00862 / 0.00509 / 0.01002 and top-1 0.9883 / 0.9844 / 0.9873 / 0.9886 at 32K / 64K / 128K / 256K. Hypothesis: k8v4 is below the nvfp4 values at every context.
## 5. Capacity
`flock ... $K8/bin/basalt ... --kv k8v4 --max-context 1048576`, read the `KV pool` line. Reference (**verified**, `kv-precision.md`): fp8 524,288 and nvfp4 747,110 positions in a 10,248 MiB pool. Estimate to test: about 645K for k8v4. No request needs to run at that depth for this step.
## 6. Decode cost per verify window
As `kv-precision.md` ("Decode cost per verify window"): one-shot CLI, random-token prompt, default speculation, 128 new tokens, at 32,768 / 131,072 / 262,144. k8v4 against fp8 (9.50 / 9.59 / 13.87 ms) and nvfp4 (9.56 / 9.54 / 14.39 ms), **verified** single runs without variance. Take at least three runs per cell this time. The cost of the disabled mix-norm read-ahead for k8v4 full visits is a **hypothesis** to read from this step.
## 7. Speculative decode end to end
One speculative-decode run with `--kv k8v4` at depth at least 32K that exercises batch windows and CUDA graph replay through the engine; compare the generated tokens with a `--kv fp8` run on the same prompt only for sanity (they will differ). Pass: no CUDA error, no NaN, the run finishes.
## After the window
Copy `$OUT` to `results/YYYY-MM-DD-kv-k8v4/`, add a README with the commands and store paths used, update `kv-k8v4.md` and `nvfp4-accuracy.md` (replace the invalid `r0`/`r16` GPU rows, restate the `f6` conclusion from the re-run). Leave `qwen27b.service` as found.
