# KLD ground truth: run plan for the GPU window
Method and estimator math: `kld-ground-truth.md`. **Nothing in this plan has run on a GPU.** Verified on CPU only: `kld-matrix plan`, the 96 selftests (Mac py3.13 with numpy, host py3.14 env, all passed), the CPU compare speed on synthetic rows. The `nix build`, `flock`, engine and `run` lines below were not executed; paths marked "unverified" were read from other plans, not checked on the host.
## Preconditions (the orchestrator owns these, not this plan)
- A GPU window agreed with the user. `qwen27b.service` holds `/run/arcane-gpu/5090.lock`; stopping and restarting it is the orchestrator's decision. This plan never stops, starts or restarts it, and every GPU command runs under `flock --exclusive --nonblock $LOCK` (fails at once if the lock is held).
- The card must be otherwise idle: the earlier smoke run got only 8.7 GiB free and a 32K stream was refused (`quality.md`). The pool lines of step 3 show it.
- Pack `/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt` (unverified today).
- Free disk under `/home/celes/inkling-evidence/`: 21 GiB with `--cleanup` (peak), 208 GiB without. `df` on `/home` showed 462 GiB free on 2026-11-29 (CPU check, ssh as celes); `run` refuses to start below the plan's need.
## 0. Variables (on the host, `ssh root@192.168.133.3`; repo checkout at `$REPO`)
```
DATE=$(date +%F)
OUT=/home/celes/inkling-evidence/kld-truth/$DATE
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
PY=/nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python
IQ=$REPO/tools/inkling2-quality/inkling2-quality
LOCK=/run/arcane-gpu/5090.lock
mkdir -p $OUT
```
`$PY` has numpy and `regex` (the Basalt serve env; selftest ran there). Check: `$PY -c 'import numpy, regex; print("ok")'`.
## 1. Build (CPU, no GPU). One build for every KV mode
```
cd $REPO
K8=$(nix build .#basalt-k8v4 --no-link --print-out-paths)
```
`kivi5` entry (patches 0016..0019, `kv-kivi.md`): `KIVI=$(nix build .#basalt-kivi --no-link --print-out-paths)` has every format of `$K8` plus `--kv kivi5`. To include the `kivi5` label in the matrix, use `$KIVI` instead of `$K8` for `--engine-bin` and `--basalt-root` in step 4, so that one engine binary scores all eight entries (the matrix needs one binary). `kivi5` has never run on a GPU; if its first launch fails, record the error and continue without it with `--pairs` limited to the other labels. Its pool in `plan` is an **estimate**. Run plan for the kivi5 GPU checks: `kv-kivi-run-plan.md`.
`basalt-k8v4` = pin `6035661e` + patches 0001..0006, 0010..0015: `--kv fp16|fp8|int8|nvfp4|k8v4`, `BASALT_NVFP4_WRITER`, reader d1 (`kld-ground-truth.md` section 6). The same `$K8/bin/basalt` runs all seven matrix entries. `$K8` also serves as `--basalt-root` (tokenizer sections are read from the pack; `$K8/tools/tokenizer.py` is unverified, see `quality-run-plan.md` step 3).
## 2. CPU checks (no lock, no GPU)
```
$PY $IQ selftest 2>&1 | tail -3                     # expect: Ran 96 tests ... OK (no skips under $PY)
$PY $IQ calibrate --basalt-root $K8 --model $PACK     # expect approx=False
$PY $IQ kld-matrix plan --depths 32K,64K,128K,256K,500K --seeds 1,2,3
df -h /home/celes
```
`plan` prints one row per (depth, format) with expected pool fit, engine seconds and disk. Expected totals: engine 3.1 h, compare 1.6 h, disk peak 21 GiB with `--cleanup` (all **estimates**; the engine start of 180 s per launch, 35 launches, is a placeholder: measure it in step 4 and rescale).
## 3. GPU preflight: pool per format (about 2 minutes each, under the lock)
```
for kv in fp16 fp8 nvfp4 k8v4; do
  printf 'QUIT\n' | flock --exclusive --nonblock $LOCK env BASALT_NVFP4_READER=d1 \
    $K8/bin/basalt --serve --model $PACK --gpu 0 --max-context 1048576 --kv $kv --ppl-out /dev/null \
    2>&1 | grep -E 'card plan|KV pool|ERR|rror' | tee $OUT/pool-$kv.txt
done
```
Reference (**verified**, `results/2026-11-28-k8v4/cap1m-*.txt`): fp8 524,288, k8v4 616,038, nvfp4 747,110 positions in 10,248 MiB with 27.84 GiB free. fp16 is unmeasured (**estimate** about 262,144). Read the fp16 line: it decides which depths `fp16` can reach. If `--max-context depth+5120` shrinks the pool compared with 1,048,576 (the 34,816-position line in `nvfp4-accuracy-run-plan.md` suggests the pool follows `--max-context` when it is small), rerun the matrix with `--max-context 1048576` for every launch. If the engine start itself fails at the larger value, the failure is recorded in `index.json`.
Stop here if the fp8 pool is below 267,264 positions (card not idle).
## 4. Matrix, one depth at a time (resumable; rerun the same line to resume)
Each line scores 3 seeds x 7 formats (fp16b: 1 seed), compares as it goes, and with `--cleanup` deletes rows after use. The estimates come from `plan` and are **unmeasured**; the first depth gives the real engine start and per-stream seconds.
```
run_kld() {   # a function, so it works the same in bash and zsh
  flock --exclusive --nonblock $LOCK env BASALT_NVFP4_READER=d1 $PY $IQ kld-matrix run \
    --engine-bin $K8/bin/basalt --model $PACK --basalt-root $K8 --out $OUT --seeds 1,2,3 --cleanup "$@"
}
run_kld --depths 32K,64K       2>&1 | tee -a $OUT/run-32k-64k.log      # est. 0.9 h engine + 0.7 h compare, peak 21 GiB
run_kld --depths 128K          2>&1 | tee -a $OUT/run-128k.log          # est. 0.5 h + 0.3 h
run_kld --depths 256K          2>&1 | tee -a $OUT/run-256k.log          # est. 0.7 h + 0.3 h; fp16 borderline (pool estimate 262,144)
run_kld --depths 500K          2>&1 | tee -a $OUT/run-500k.log          # est. 1.0 h + 0.1 h; fp16 expected capacity_refused
```
Comparisons run inline, so the GPU idles during them (about 45 s per stream and pair, measured on the host CPU on synthetic rows). If the window is short, add `--estimators exact,coarse` to cut CPU time (legacy is the cheapest row to drop from the report once the transition is over); to check the rest later, run without `--cleanup` and compare later. Without `--cleanup` the disk need is 208 GiB.
Checks after the first depth (32K) before spending more window:
1. `$OUT/pairs/32768/fp16__fp16b.json`: `exact` all 0.0 (determinism). **Any nonzero value stops the matrix**: the engine is not deterministic across launches and every KL below carries that noise as a floor. Report it; do not continue.
2. `grep -h 'KV pool' $OUT/32768/*/engine.log`: pools as in step 3.
3. `$OUT/32768/fp16/index.json`: `status` `done`, every stream `ok`, `nbytes` = 3072 x 800,244 = 2,458,349,568 per stream. A byte-count error means the engine does not write whole rows as read from the source: stop and report the `EngineError` text (open point, `kld-ground-truth.md` section 7).
4. Sanity of magnitudes: `fp16 vs fp8` exact mean of the order 0.001 to 0.005 at 32K (**estimate** from the 0.00431 wikitext figure; not a gate). `coarse <= exact` in every row; `legacy` close to `coarse`.
Total engine time is **estimated** at 3.1 h plus 1.6 h of inline comparison. A short window can take the depths in the order above (cheapest evidence first) or `--depths 32K,128K` with `--seeds 1,2,3`.
## 5. Report (CPU, no lock)
```
$PY $IQ kld-matrix report --out $OUT --reps 10000 2>&1 | tee $OUT/report.log
```
Writes `$OUT/report.md` and `$OUT/report.json`: per depth and pair the mean of each estimator with its 95% cluster-bootstrap interval, top-1, per-stream exact means; the ratio table `KL(P16||Pcand) / KL(P16||P8)` with verdicts against 1.10; a list of every `capacity_refused` or failed start. About 3 to 5 minutes of CPU.
Optional, with the old harness output for comparison (needs a harness run directory, not part of this plan): `$PY $IQ compare ... --estimator exact` prints legacy, exact and coarse side by side for binary entries.
## 6. Keep the evidence
Copy into the repo (not the rows files): `report.md`, `report.json`, `pairs/`, `*/*/index.json`, `*/*/engine.log`, `pool-*.txt`, the run logs. Rows files were deleted by `--cleanup`; they are 2.3 GiB per stream and do not belong in git. Record the build path `$K8`, `git rev-parse HEAD` of `$REPO`, and `BASALT_NVFP4_READER=d1` next to the results.
## Time and disk estimates
| Part | Estimate | Basis |
|---|---|---|
| engine, whole matrix | 3.1 h | `kld-matrix plan`: prefill 19.0K / 17.1K / 12.1K tok/s at 32K / 64K / 128K (`kv-k8v4.md`), 7.5K and 4.2K tok/s extrapolated at 256K and 500K; 3,072 teacher-forced tokens at 3.7 ms + 5.4 ms x depth/262,144; 180 s engine start per launch (35 launches), unmeasured |
| compare, whole matrix | 1.6 h | 44 pair-depths x about 3 streams x 45 s (measured 23 to 44 s on synthetic rows) |
| report | 5 min | bootstrap, CPU |
| disk, peak with `--cleanup` | 21 GiB | fp16 + fp8 + one candidate, 3 streams each, 2.29 GiB per stream |
| disk, without cleanup | 208 GiB | 35 rows files |
| disk, results kept | below 100 MB | per-row KL arrays in `pairs/*.json` |
Per stream and format: 2.29 GiB written by the engine in one `--ppl-out` file; at a disk speed near 1 GB/s that is a few seconds of the stream time. Whether writing 800 KB per teacher-forced token slows decode is **open**.
## Commands this plan does not use
`score_top` 1 to 256 text rows (the old path), `--engine-arg` flags (none needed; the engine reports what it accepts), anything that touches `qwen27b.service`, `nix-flakes-refactored`, or engine kernels.
