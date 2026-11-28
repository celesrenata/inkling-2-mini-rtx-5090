# FP8 prompt attention: run plan for the GPU window
Design and numbers: `prefill-attention.md`. **Nothing in this plan has run on a GPU; every GPU command below is marked "not run".** The owner of the GPU window (the orchestrator) stops and restarts `qwen27b.service`; this plan never does. Paths marked "unverified" were read from docs and scripts, not checked on the host. Acceptance of the feature is gates G1-G4 of `quality.md` (user-confirmed), section 7.
## 0. Variables and builds (CPU only)
```
REPO=<checkout of branch prefill-fp8 on the host>
LOCK=/run/arcane-gpu/5090.lock
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt      # unverified today
KLD=/home/celes/inkling-models/inkling2-bf16-base.kld                 # unverified today
DATE=$(date +%F); OUT=/home/celes/inkling-evidence/prefill-fp8/$DATE; mkdir -p $OUT; cd $OUT
cd $REPO
PRE=$(nice -n 19 ionice -c3 nix build --builders "" --max-jobs 1 --cores 4 .#basalt-prefill       --no-link --print-out-paths)
PRET=$(nice -n 19 ionice -c3 nix build --builders "" --max-jobs 1 --cores 4 .#basalt-prefill-tests --no-link --print-out-paths)
REF=$(nice -n 19 ionice -c3 nix build --builders "" --max-jobs 1 --cores 4 .#basalt-nvfp4kv-readerD1 --no-link --print-out-paths)
```
`$PRE` has the dispatcher: with `BASALT_PROMPT_ATTN` unset or `f16` it must behave as `$REF` (same patches 0001..0006). Built on the host and `ctest -L cpu` passed for `basalt-prefill-tests` (`build-log.md`); the `nix build` lines above as written were not run.
All `BASALT_NVFP4_READER=d1` below applies to `--kv nvfp4`. Every GPU line uses `flock --exclusive --nonblock $LOCK` (fails at once if the lock is held).
## 1. Optional: real-data dump (depends on the `nvfp4-accuracy` workflow's dump build; not merged here)
Build the dump variant from that workflow, run its dump of real Q/K/V for a 32K prompt (command from that workflow's docs), then on the CPU:
```
uv run --with numpy python $REPO/tools/prefill-attention/proto.py --dump $DUMPDIR --out $OUT/proto-real
```
`--dump` reads the `nvfp4_eval.py` format and was tested only on a generated dump. Not run. This answers whether the synthetic error figures hold on real activations; it is not required for acceptance.
## 2. Parity (not run)
```
flock --exclusive --nonblock $LOCK $PRET/bin/inkling2_prompt_parity --attention-only --no-bench 2>&1 | tee $OUT/parity.txt
```
Expect: the f16 lines unchanged from `$REF`'s build, `attn_prompt_fp8` kernel vs its CPU emulation rel L2 <= 2e-3 [est limit; unmeasured on this kernel], rows 37.. and 137.. `same_bits` true, window/INT8/fp16 inputs return false, exit 0. A rel L2 above 2e-2 is a bug (fragment byte order or V^T permutation, both unverified). The rel L2 against the f16 kernel is printed for the record and is not a gate (owner decision, FEAT-001).
## 3. Kernel bench at 32K, 128K, 262K (not run)
```
flock --exclusive --nonblock $LOCK $PRET/bin/inkling2_prompt_parity --attention-only 2>&1 | tee $OUT/kbench.txt
```
Without `--no-bench` the binary runs its f16-versus-fp8 timing loop at 32K, 128K and 256K (2048 rows; 262,144 is the largest length in the tree's loop, so the 262K row is 256K). Record ms per call and the ratio. Reference the arithmetic: 4.22e14 FLOP per full visit at 262K, f16 measured 147 TFLOPS in the engine. Stop and report if fp8 is not faster than f16 at 128K.
## 4. nsys of a 262K prefill, method of `results/2026-11-28-nsys/` (not run)
That directory holds `nsys stats -r cuda_gpu_kern_sum` CSVs and the engine logs; the exact `nsys profile` command line was not saved there (unverified). Same shape: one-shot CLI, random-token prompt of 262,144 ids, `--kv nvfp4`, `--max-new 256`, all experts on the GPU, build with reader d1.
```
for mode in f16 fp8; do
  BASALT_PROMPT_ATTN=$mode BASALT_NVFP4_READER=d1 flock --exclusive --nonblock $LOCK \
    nsys profile -o $OUT/prof-$mode-262144 --force-overwrite true \
    $PRE/bin/basalt --model $PACK --tokens-file p262144.ids --kv nvfp4 --max-context 264192 --max-new 256 2>&1 | grep -v "^T " > $OUT/run-$mode-262144.txt
  nsys stats -r cuda_gpu_kern_sum -f csv $OUT/prof-$mode-262144.nsys-rep > $OUT/kern-$mode-262144_cuda_gpu_kern_sum.csv
done
```
`p262144.ids` format: mirror the existing `p*.ids` in `/home/celes/inkling-evidence/kv/` (as `results/2026-11-27-kv-fp8-vs-nvfp4/sweep.sh`); the nsys run recorded a KV pool of 264,192 positions, hence `--max-context 264192` (unverified for this flag combination). Compare: `attn_prompt_kernel<KvKind 3>` row (22,968,088,563 ns, 512 launches in the baseline CSV) against the `attn_prompt_fp8_kernel` rows; prompt time line in `run-*.txt` (baseline 34.6 s, 7,590 tok/s); `KvKind 1` rows must stay 2,560 launches at about 1.40 s. If the fp8 mode shows 512 launches of the old kernel, the fp8 path fell back: stop.
## 5. basalt-bench, prefill and decode (not run)
Form from `docs/benchmarks.md` and `ultra-context-run-plan.md`, one run each, cold:
```
for mode in f16 fp8; do for kv in nvfp4 fp8; do
  BASALT_PROMPT_ATTN=$mode BASALT_NVFP4_READER=d1 flock --exclusive --nonblock $LOCK $PRE/bin/basalt-bench --model $PACK \
    -t conv,struct,prose -p 16384,65536,131072 --seed 1 -- --kv $kv --max-context 262144 > $OUT/bench-$mode-$kv.txt 2>&1
done; done
```
Read prompt tok/s at each length and the decode lines (decode must be unchanged within noise: the patch touches only prompt attention). Estimates for the prefill gain are in `prefill-attention.md` [est]; this run replaces them.
## 6. Wikitext KLD (not run)
```
for mode in f16 fp8; do for kv in nvfp4 fp8; do
  BASALT_PROMPT_ATTN=$mode BASALT_NVFP4_READER=d1 flock --exclusive --nonblock $LOCK $PRE/bin/basalt-bench --model $PACK --quality 100 \
    --kld-base $KLD -- --kv $kv > $OUT/kld-$mode-$kv.txt 2>&1
done; done
```
`f16` + nvfp4 must reproduce the d1 reference row (KLD mean 0.00665, p99 0.0606, top-1 96.43%, PPL 7.0803; `kv-precision.md`) and `f16` + fp8 the fp8 row (0.00431, 0.0421, 97.05%, 7.0701). If not, the f16 path changed: stop. The fp8 mode's increase over the f16 row is the stage 1 cost at 512 tokens. Qwen's comparable figure is a KL increase of 0.0015 on verify attention (their number).
## 7. Quality harness, full profile, f16 against fp8 prompt attention (not run)
Setup as `quality-run-plan.md` sections 0-3 (`$PY` with `regex`, `calibrate` must say `approx=False`, dry-runs). Both sides use the **same** build `$PRE`, `--kv nvfp4`, `--seed 1234` and `--max-context 267264`; only `BASALT_PROMPT_ATTN` differs (recorded under `env` in each run's metadata through `ENV_KEYS`, so the pairing can be checked).
```
IQ=$REPO/tools/inkling2-quality/inkling2-quality
Q=$OUT/quality
$PY $IQ run --dry-run --profile full --kv nvfp4 --engine-bin $PRE/bin/basalt --model $PACK --basalt-root $PRE --python $PY --max-context 267264 --out $Q/dry-full
for r in f16 fp8 f16-rerun; do
  m=${r%-rerun}
  BASALT_PROMPT_ATTN=$m BASALT_NVFP4_READER=d1 flock --exclusive --nonblock $LOCK $PY $IQ run --profile full --kv nvfp4 \
    --engine-bin $PRE/bin/basalt --model $PACK --basalt-root $PRE --python $PY --max-context 267264 --seed 1234 --out $Q/full-$r
done
$PY $IQ compare $Q/full-f16 $Q/full-fp8 --floor $Q/full-f16-rerun --out $Q/compare-full
```
Each full run is about 35 min (up to 55) by the estimate in `quality.md`. Order: `f16` first so a broken harness shows on the reference, `fp8`, then the rerun that gives the noise floor (without it `compare` returns INCONCLUSIVE).
Pairing, read from `iq/cli.py` and `iq/report.py` (not run): `compare A B` treats A as the reference and B as the candidate. Its only refusals are different `seed`, `max_context`, prompt hashes or item sets; it does **not** check that the two `--kv` differ. The report headings will read `nvfp4 (reference) vs nvfp4`, where the first is `f16` prompt attention and the second `fp8`. Check before trusting: (a) `$PY $IQ compare --help`; (b) the dry run prints identical prompt hashes; (c) `jq .env $Q/full-f16/*.json` (file name unverified) shows `BASALT_PROMPT_ATTN` unset or `f16` on one side and `fp8` on the other. Whether the harness passes the variable through to the engine process is unverified: confirm in `engine.log` that the fp8 run is faster in prompt time or run `env | grep BASALT` inside a smoke run first (`--profile smoke`, 900 s abort).
### Acceptance (gates in `quality.md`)
| Gate | Requirement for fp8 vs f16 prompt attention |
|---|---|
| G1 composite | one-sided 95% lower bound of Delta (fp8 minus f16) over tests 1,2,3,5,6 >= -5.0 pp |
| G2 per test | each of those tests >= -10.0 pp |
| G3 contradiction | recall lower >= -10.0 pp and false-positive upper <= +10.0 pp |
| G4 teacher-forced | test 7 each context 32K..256K: mean KLD <= 0.0100; top-1 >= 95.0%; KLD(256K) <= 2x KLD(32K) |
| Validity | >= 300 pooled G1 items; reference score >= 70% on each gated test; noise-floor rerun given |
`quality.md` words the gates as nvfp4 versus fp8 KV. Applying them to prompt attention reuses the same thresholds: the user-confirmed gates, with the reference side now f16 prompt attention. How `compare` computes G4 KLD between two runs of one kv is not checked here (`iq/tests/kld.py`); read it before trusting G4. Whether the thresholds should be tighter for a change that touches only prompt-time attention is the owner's call and is not made here.
## Stop conditions
- Parity: any `same_bits` false, kernel vs emulation rel L2 > 2e-3 [est], or exit not 0. Do not continue to sections 3-7.
- Any f16-mode output (KLD row, quality items, hashes) differs from `$REF` beyond noise: the default path changed.
- fp8 mode not faster than f16 at 128K (section 3) or the nsys launch count shows a fallback.
- `compare` verdict FAIL or INCONCLUSIVE, or any validity condition unmet. Report which gate; the owner decides about stage 2 (OPEN POINT in `prefill-attention.md`).
- A held lock, `capacity_refused`, or an engine abort: stop and read `engine.log`; do not stop `qwen27b.service` from here.
## Record
Keep `$OUT` whole: parity, bench, nsys CSVs and `.nsys-rep`, KLD files, quality directories with `results.json`, `engine.log`, `compare.json`, `compare.md`; the output of `nvidia-smi --query-gpu=clocks.sm,power.draw,temperature.gpu --format=csv,noheader` before each run (clock state, as in the earlier sweeps).
## What was exercised before this plan was written
| Command | How | Where |
|---|---|---|
| `inkling2-quality selftest` | pass | Mac |
| `nix build .#basalt-prefill-tests` with `ctest -L cpu` | pass, 93/93 | host CPU (`build-log.md`) |
| `cuobjdump --dump-resource-usage` of the parity binary | read | host |
| every command in sections 1-7 | not run | none |
