# Ultra-context: GPU run plan for the orchestrator
Background and estimates: `ultra-context.md`. **Nothing here has run on a GPU.** The commands below were not executed. Flag forms are copied from `results/2026-11-27-*/` scripts and `quality-run-plan.md`; anything else is marked unverified.
## Preconditions (need the user's yes)
- A GPU window. `qwen27b.service` holds `/run/arcane-gpu/5090.lock`; stopping and restarting it is the orchestrator's decision. Check `nvidia-smi` shows the card free before every step.
- The IQ/Q2_0 decode kernels (`patches-iq/0201..0202`) have never run on a GPU. Step 2 (GPU parity) is the gate: if it fails, stop before steps 3 to 8.
- Quality gates confirmed (`quality.md`).
## 0. Variables (host)
```
REPO=<checkout of this repo at the iq-decode branch (or main after the merge)>
IQ=$(nix build $REPO#basalt-iq --no-link --print-out-paths)           # carries 0001..0006 + 0101..0104 + 0201..0202
IQT=$(nix build $REPO#basalt-iq-tests --no-link --print-out-paths)    # adds the test binaries incl. inkling2_experts_iq_parity
PACK=/home/celes/inkling-models/Inkling-2-Mini-GSQ-RCO-IQ3_S.basalt
REF=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
KLD=/home/celes/inkling-models/inkling2-bf16-base.kld
OUT=/home/celes/inkling-evidence/iq/$(date +%F); mkdir -p $OUT; cd $OUT
LOCK=/run/arcane-gpu/5090.lock
sha256sum $PACK | grep 83b21e7f70b59c13dfa5f9c451a976aab59947d516df39d41616fcde88aab093
```
Prefix every GPU command with `flock --exclusive --nonblock $LOCK`. All `basalt-iq` runs use the same binary for both packs, so pack differences are not build differences.
## 1. Load test and card-plan / KV-pool readout at 1M (tiny prompt, as in `w.sh`)
```
for kv in fp8 nvfp4; do
  BASALT_NVFP4_READER=d1 flock -xn $LOCK timeout 600 $IQ/bin/basalt --model $PACK \
    --tokens 1,2,3,4,5,6,7,8 --kv $kv --max-context 1048576 --max-new 4 2>&1 | grep -v "^T " > cap1m-ultra-$kv.txt
done
for kv in fp8 nvfp4; do   # baseline with the official pack, same binary
  BASALT_NVFP4_READER=d1 flock -xn $LOCK timeout 600 $IQ/bin/basalt --model $REF \
    --tokens 1,2,3,4,5,6,7,8 --kv $kv --max-context 1048576 --max-new 4 2>&1 | grep -v "^T " > cap1m-ref-$kv.txt
done
```
(`BASALT_NVFP4_READER` only matters for `--kv nvfp4`.) Read from each file: the card plan line (free GiB at start, experts GiB resident, dense GiB resident), the `KV pool` line (MiB and positions). Compare with the estimates: ultra experts about 8.88 GiB, pool about 16,100 to 16,500 MiB, about 825,000 to 846,000 fp8 and about 1,175,000 to 1,205,000 nvfp4 positions; the ref files should reproduce 14.62 GiB, 10,248 MiB, 524,288 and 747,110. If `plan()` or prefill refuses (`mmq::fits`), keep the message and stop. A decode throw after the plan lines is a new bug in the IQ path: keep the message. Stop here if the numbers differ from the baseline by more than the planner's own rounding, and report.
## 2. GPU parity of the new expert kernels, then drafter graft
Parity (binaries are in `$IQT/bin`; flag forms are unverified, the tests take no arguments as far as the source shows; each prints PASSED/FAILED and exits 77 when no device is found):
```
for t in inkling2_experts_iq_parity inkling2_experts_parity inkling2_kernels_parity; do
  flock -xn $LOCK timeout 1800 $IQT/bin/$t > parity-$t.txt 2>&1; echo "$t exit $?" >> parity-summary.txt
done
BASALT_NVFP4_READER=d1 flock -xn $LOCK timeout 1800 $IQT/bin/inkling2_kv_nvfp4_parity > parity-inkling2_kv_nvfp4_parity-d1.txt 2>&1; echo "inkling2_kv_nvfp4_parity d1 exit $?" >> parity-summary.txt
```
The last line is the NVFP4 KV reader parity from `nvfp4-reader-test-plan.md`, run with `BASALT_NVFP4_READER=d1` in the same binary set that carries the IQ kernels (`$IQT` has it from patch 0001).
Stop on any FAILED. `inkling2_experts_iq_parity` bounds (bitwise decode, rows alone vs 40-row call, fin=true vs fin=false+`experts_finish`, 3e-3 of max vs the CPU reference) were set without a GPU run; a failure may be a bound, report the numbers. Also confirm the 24 pack layers load: step 1 does that through `plan()`.
Drafter graft (CPU only, into a **copy** of the pack; `dspark_graft.py` lives in the engine source tree, `$SRC` = a checkout of the patched Basalt, e.g. the unpacked source of `$IQ`'s build; checkpoint path is the official `Inkling-2-Mini` HF directory, unverified on the host):
```
PACK_DS=/home/celes/inkling-models/Inkling-2-Mini-GSQ-RCO-IQ3_S-ds.basalt
cp $PACK $PACK_DS
python3 $SRC/tools/convert/dspark_graft.py --mtp CKPT/mtp.safetensors --config CKPT/config.json --into $PACK_DS --undo-dir $OUT/graft-undo
# undo: python3 $SRC/tools/convert/dspark_graft.py --roll-back --into $PACK_DS --undo-dir $OUT/graft-undo
```
The ISTA Q8_0 DSpark GGUF is not used (no loader). Use `$PACK_DS` instead of `$PACK` in steps 3, 5 and 6 only for speculative runs; keep `$PACK` for the no-drafter comparison. How to enable or disable speculation in `basalt` is unverified (check `basalt --help`).

## 3. Decode fixtures and prefill (`basalt-bench`, copied from `results/2026-11-27-basalt-baseline/run.sh`)
```
for kv in fp8 nvfp4; do
  BASALT_NVFP4_READER=d1 flock -xn $LOCK $IQ/bin/basalt-bench --model $PACK \
    -t conv,struct,prose -p 16384,65536,131072 --seed 1 -- --kv $kv --max-context 262144 > bench-ultra-$kv.txt 2>&1
  BASALT_NVFP4_READER=d1 flock -xn $LOCK $IQ/bin/basalt-bench --model $REF \
    -t conv,struct,prose -p 16384,65536,131072 --seed 1 -- --kv $kv --max-context 262144 > bench-ref-$kv.txt 2>&1
done
```
One run each, cold, as in `benchmarks.md`. Runs on `$PACK` have no drafter, so tokens-per-window and decode tok/s are not comparable to the reference's default speculation; record this in the result. Add a ref run with speculation off only if `basalt --help` lists such a flag (unverified).
## 4. Wikitext KLD (copied from `q.sh`)
```
for kv in fp8 nvfp4; do
  BASALT_NVFP4_READER=d1 flock -xn $LOCK $IQ/bin/basalt-bench --model $PACK --quality 100 \
    --kld-base $KLD -- --kv $kv > kld-ultra-$kv.txt 2>&1
done
```
Reference rows (official pack, patched build): fp8 PPL 7.0701, KLD mean 0.00431, p99 0.0421, top-1 97.05%; nvfp4 PPL 7.0803, KLD mean 0.00665, p99 0.0606, top-1 96.43% (`kv-precision.md`). Note the base `.kld` is the official experts dequantized to BF16, so this KLD measures the distance of the requantized pack from the official one. Expect it to exceed the reference rows; the size of the gap is the finding. No gate exists yet for it; the user sets one.
## 5. A real 1M-context request
Needs the step 1 nvfp4 pool to report at least 1,048,576 positions. Do not run it on fp8 if step 1 shows fewer.
```
python3 - <<'PY'
import random
random.seed(1)
open("p1m.ids","w").write(",".join(str(random.randrange(1000,150000)) for _ in range(1000000)))
PY
```
The file format must match the existing `p*.ids` files used by `results/2026-11-27-kv-fp8-vs-nvfp4/sweep.sh` (in `/home/celes/inkling-evidence/kv/`): open one first and mirror it (format not checked from here; ids range unverified against the tokenizer). Then:
```
BASALT_NVFP4_READER=d1 flock -xn $LOCK timeout 3600 $IQ/bin/basalt --model $PACK --tokens-file p1m.ids \
  --kv nvfp4 --max-context 1048576 --max-new 128 2>&1 | grep -v "^T " > req1m-ultra-nvfp4.txt
nvidia-smi --query-gpu=memory.used --format=csv,noheader >> req1m-ultra-nvfp4.txt
```
Random tokens give degenerate text, so only fit, prompt time, and verify ms per window mean anything, not output quality. For retrieval quality at depth use the quality harness (step 6) with its larger tiers. The prompt time at 1M is unknown; the timeout is a guess.
## 6. Quality harness, full profile, against the official pack
Follow `quality-run-plan.md` (variables, `$PY`, calibrate, dry-run, lock wrapper). Use `$IQ` as `--engine-bin $IQ/bin/basalt --basalt-root $IQ` for **both** packs, and the same `--max-context` and seed everywhere (`compare` refuses mismatches):
```
MAXCTX=267264
IQQ=$REPO/tools/inkling2-quality/inkling2-quality
for kv in nvfp4 fp8; do
  BASALT_NVFP4_READER=d1 flock -xn $LOCK $PY $IQQ run --profile full --kv $kv --engine-bin $IQ/bin/basalt --model $REF  --basalt-root $IQ --python $PY --max-context $MAXCTX --seed 1234 --out $OUT/full-ref-$kv
  BASALT_NVFP4_READER=d1 flock -xn $LOCK $PY $IQQ run --profile full --kv $kv --engine-bin $IQ/bin/basalt --model $PACK --basalt-root $IQ --python $PY --max-context $MAXCTX --seed 1234 --out $OUT/full-ultra-$kv
done
BASALT_NVFP4_READER=d1 flock -xn $LOCK $PY $IQQ run --profile full --kv nvfp4 --engine-bin $IQ/bin/basalt --model $REF --basalt-root $IQ --python $PY --max-context $MAXCTX --seed 1234 --out $OUT/full-ref-nvfp4-rerun
$PY $IQQ compare $OUT/full-ref-nvfp4 $OUT/full-ultra-nvfp4 --floor $OUT/full-ref-nvfp4-rerun --out $OUT/compare-pack-nvfp4
$PY $IQQ compare $OUT/full-ref-fp8   $OUT/full-ultra-fp8   --floor $OUT/full-ref-nvfp4-rerun --out $OUT/compare-pack-fp8
```
`BASALT_NVFP4_READER=d1` is set on every run command so the nvfp4 runs test NVFP4 KV with the d1 reader, as steps 1, 3, 4 and 5 do (it only matters for `--kv nvfp4`; the engine inherits it through `flock`). The harness's `compare` was written for fp8 vs nvfp4 on one pack; that it accepts two packs at the same `kv` is read from `iq/report.py` (it checks seed, max-context and prompt hashes, not the model) but was not run. The noise floor should be the rerun of the same configuration as the reference side; a floor from an fp8 run applied to nvfp4 pairs is a judgment call to state in the result. The profile takes about 35 min per run per `quality.md`'s estimate for the reference, longer for IQ kernels (unknown). The default `MAXCTX=267264` does not exercise 1M; step 5 does.
The 500K and 1M quality tiers of the harness are not defined for this pack; ask before adding them.
## 7. Stop conditions and what to return
Stop at the first refusal, throw or non-zero exit and return the file with the message. Return: the `cap1m-*` plan lines, the `bench-*`, `kld-*` and `req1m-*` files, `compare-pack-*/compare.md`, the pack sha256 and `$IQ` path. Restart `qwen27b.service` when the window ends (orchestrator's step).
## What was and was not exercised
Exercised on the host CPU: the build (`basalt-iq-tests`, `ctest -L cpu`, result in the repo history of this branch), the converter and its unit test. Not exercised: every command above, and every GPU kernel in `patches-iq`.
