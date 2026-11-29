# `--kv kivi5`: GPU window run plan (patches 0016 to 0022)

**Nothing in this plan has run on a GPU.** Patches 0016 to 0022 were compiled on the host and checked with `ctest -L cpu` only (`basalt-kivi-tests`: 95 of 95 passed at the last build). Design, evidence and estimates: `kv-kivi.md`. Every number below that is not a pass condition quoted from a file is a **hypothesis** until measured.
**Nothing is run unless the orchestrator opens the window.** This plan never stops, starts or restarts `qwen27b.service`. The orchestrator owns the GPU window; every GPU command runs under `flock --exclusive --nonblock $LOCK`, which fails at once if the lock is held. Write each result to `results/YYYY-MM-DD-kv-kivi/` (`$OUT`), with the exit code appended to each log. Run the steps in order: a failure of step 1 stops the window, because every later step trusts the reader and the seal.

## 0. Variables and builds (CPU, no GPU)
```
LOCK=/run/arcane-gpu/5090.lock
OUT=/home/celes/inkling-evidence/kv-kivi/$(date +%F)     # copy to results/YYYY-MM-DD-kv-kivi/ afterwards
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
BASE=/home/celes/inkling-models/inkling2-bf16-base.kld
PY=/nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python
IQ=$REPO/tools/inkling2-quality/inkling2-quality
mkdir -p $OUT
cd $REPO
KIVI=$(nice -n 19 ionice -c3 nix build --builders "" --max-jobs 1 --cores 4 .#basalt-kivi-tests --no-link --print-out-paths)
```
`$KIVI` holds `bin/basalt`, `bin/basalt-bench` and `bin/inkling2_kv_nvfp4_parity` (the parity binary exists only in `-tests` outputs). It also contains patches 0012 to 0015, so `--kv fp8`, `nvfp4` and `k8v4` run from the same binary; use it for the fp8 side of every comparison below so that only the KV format differs. Pack, base and `$PY` paths are those of `kv-k8v4-run-plan.md` and `kld-ground-truth-run-plan.md` (unverified today). Read the `KV pool` line of every engine log before trusting a long run. Last built output (patch 0020 tree, on the build host): `/nix/store/lqk0987qnbymzn77rv39g6l33whp327i-basalt-inkling2-kivi-tests-0.5.7`; rebuild from the final tree and record the path next to the results.

## 1. Parity (first; a failure stops the window)
```
flock --exclusive --nonblock $LOCK $KIVI/bin/inkling2_kv_nvfp4_parity --kivi --extended 2>&1 | tee $OUT/parity-kivi.txt; echo "exit=${pipestatus[1]}" >> $OUT/parity-kivi.txt
flock --exclusive --nonblock $LOCK $KIVI/bin/inkling2_kv_nvfp4_parity 2>&1 | tee $OUT/parity-default.txt; echo "exit=${pipestatus[1]}" >> $OUT/parity-default.txt
```
(`pipestatus` is zsh; use `PIPESTATUS[0]` in bash.) `--kivi` runs only the kivi5, kivi5i4 and k5v4 checks; the second line is the default run, which includes them after the k8v4 ones and re-checks the earlier formats. `--extended` adds depths 255, 256, 257, 1024 and 8191 to the decode check.
**Rerun after patch 0022.** The 2026-11-29 run of the 0016..0021 build failed one case per format: `kv kivi5 prompt parity: pos0=127` (0.242) and the kivi5i4 twin (0.235), cause and fix in `kv-kivi.md` ("Prompt parity failure"). Rebuild `.#basalt-kivi-tests` from the 0022 tree, rerun this step with `--kivi --extended`, and read the new lines: `prompt parity` at pos0 = 127, 128, 129, 1, 63, 255, 1000, 1023, 4095, 4096, 32768, 131072 (all `max_abs/max_ref <= 4e-3`, `seal_bytes_differ=0`) and four `prompt chunked parity` lines per format (all with `chunked_vs_whole <= 4e-3`, `whole_seal_bytes_differ=0`). Until then every kivi result of steps 3 to 8 is not trusted for prompts that start mid-group (any prompt over 4096 tokens). Nothing of this has run on a GPU.
Pass: exit 0 and, for kivi5, kivi5i4 and k5v4: store bytes and seal bytes equal to the host reference (byte-equal; the seal bit-equality has never been tested, a mismatch is a finding about the seal or the reference, not a gate to loosen); decode lines at depths 127, 128, 129, 1023, 4096, 32768, 131072 with `finite=1 invariant=1 launch_bound=1 batch=1` and `max_abs < 0.002`, `max_rel < 0.05` (gates as in `kv-k8v4-run-plan.md` part 2, **proposals** for kivi); prompt attention `max_abs/max_ref <= 4e-3` plus seal bytes; rollback across 127/128 and the save/restore round trip pass; the resume case (`kv kivi5 resume at 140 ...`: `mounted_output_equal=1 mounted_open_rows_equal=1 control_output_differs=1 control_rows_differ=1`, 0021) passes; the graph check bit-equal. The default run must keep every k8v4 and nvfp4 line as in `parity-k8v4.txt` (`results/2026-11-28-k8v4/`). The fixture needs about 1.2 GB of host memory at depth 131072 and tens of seconds of CPU per deep row (estimates).

## 2. Kernel bench, three runs
```
for i in 1 2 3; do flock --exclusive --nonblock $LOCK $KIVI/bin/inkling2_kv_nvfp4_parity --bench 2>&1 | tee $OUT/bench-kernel-$i.txt; done
```
Same line format as `results/2026-11-28-k8v4/bench-kernel-*.txt` (8 rows among widths 1, 3 and 8, depths 8192 to 262144), formats fp8, nvfp4, k8v4, kivi5, kivi5i4 and k5v4. The kivi5 window is placed one row before a group boundary so the timed loop never seals; the seal costs one launch per 128 tokens in production and is not in these lines. The bench caches hold constant codes, zero metadata and a zero ring: timing only. There is no kivi5 depth-0 line (production rings stay FP8). Compare the 262,144 rows with `kv-precision.md` (fp8 654/670/675 us, nvfp4 691/689/731 us, **verified**). Any kivi5 time is a measurement only after this step. Hypothesis: the sealed-chunk decode (nibble, bit test, hfma2) and the two-pass QK of mixed chunks cost more than k8v4; register use is 191 to 192 of the 200 cap (`kv-kivi.md`), so a slow BM32 kernel can mean low occupancy.

## 3. Wikitext KLD with `--kv kivi5`
```
flock --exclusive --nonblock $LOCK $KIVI/bin/basalt-bench --model $PACK --quality 100 --kld-base $BASE -- --kv kivi5 > $OUT/kld-wiki-kivi5.txt 2>&1
flock --exclusive --nonblock $LOCK $KIVI/bin/basalt-bench --model $PACK --quality 100 --kld-base $BASE -- --kv fp8 > $OUT/kld-wiki-fp8.txt 2>&1
```
Compare with fp8 (KLD 0.00431, top-1 97.05%) and nvfp4 (0.00665, 96.43%), **verified** in `kv-precision.md`; the fp8 line re-measures the first on the same binary. Whether the wikitext windows are long enough to exercise the sealed path in a representative way at long context is open. Pass for the build: the run completes with finite KLD. The number is a result. Hypothesis from the offline sweep (KL 0.95x fp8, rel err 2.08x fp8 on the proxy, V NMSE as nvfp4): KLD between fp8 and nvfp4, nearer fp8.

## 4. Capacity at `--max-context 1048576`
```
printf 'QUIT\n' | flock --exclusive --nonblock $LOCK $KIVI/bin/basalt --serve --model $PACK --gpu 0 --max-context 1048576 --kv kivi5 --ppl-out /dev/null 2>&1 | grep -E 'card plan|KV pool|ERR|rror' | tee $OUT/cap1m-kivi5.txt
```
Same shape as `kld-ground-truth-run-plan.md` step 3. Reference (**verified**, `results/2026-11-28-k8v4/cap1m-*.txt`): fp8 524,288, k8v4 616,038, nvfp4 747,110 positions in 10,248 MiB with 27.84 GiB free. **Estimate to test:** about 728,900 positions for kivi5 (`kv-kivi.md`, capacity). The 4 MiB open ring per slot and the 8 MiB staging buffer are fixed costs and should lower it slightly. Repeat with `--kv kivi5i4` and `--kv k5v4` if the window allows (estimates: more than nvfp4 and fewer than nvfp4 respectively). No request needs to run at that depth for this step.

## 5. Exact-KLD matrix entry
The `kivi5` label is in `kld-matrix` (`ORDER`, `FORMATS`, pairs (fp16, kivi5) and (fp8, kivi5), `CANDIDATES`, an estimated `POOL`). Use `$KIVI` as the one engine binary; the other labels run unchanged from it. CPU first:
```
$PY $IQ selftest 2>&1 | tail -3
$PY $IQ kld-matrix plan --depths 32K,64K,128K,256K,500K --seeds 1,2,3
```
GPU, one depth at a time as in `kld-ground-truth-run-plan.md` step 4, with `$KIVI`:
```
run_kld() {
  flock --exclusive --nonblock $LOCK env BASALT_NVFP4_READER=d1 $PY $IQ kld-matrix run \
    --engine-bin $KIVI/bin/basalt --model $PACK --basalt-root $KIVI --out $OUT/kld-truth --seeds 1,2,3 --cleanup "$@"
}
run_kld --depths 32K 2>&1 | tee -a $OUT/run-32k.log
$PY $IQ kld-matrix report --out $OUT/kld-truth --reps 10000 2>&1 | tee $OUT/report.log
```
`BASALT_NVFP4_READER=d1` is the matrix' setting for the nvfp4 labels (`kld-ground-truth.md` section 6); kivi5 has its own reader and does not read it (read from code, not tested). Checks after 32K: the pool lines (`grep -h 'KV pool' $OUT/kld-truth/32768/*/engine.log`), `pairs/32768/fp16__fp16b.json` all zero (determinism, **stops the matrix** otherwise), then the ratio row `KL(P16||P_kivi5) / KL(P16||P_8)` against the target 1.10 (`TARGET_RATIO`). Continue with 64K to 500K as the window allows. The `kivi5` pool in `plan` is an estimate; a `capacity_refused` is recorded, not hidden. To run a restricted set of pairs use `--pairs fp16:fp8,fp16:kivi5,fp8:kivi5` (keep `fp16:fp16b`, the determinism pair, in the first run; whether `kld-matrix` then skips unneeded labels was not checked).

## 6. Quality profile `full2` against fp8
Design and counts: `quality-run-plan.md` section 4b. `full2` has 339 gated items and a default max-context of 275,456; both formats and the noise-floor rerun must use the same `--max-context`.
```
MAXCTX2=275456     # 256K + 13,312; the SAME value for every full2 run being compared
$PY $IQ run --dry-run --profile full2 --kv kivi5 --engine-bin $KIVI/bin/basalt --model $PACK --basalt-root $KIVI --python $PY --max-context $MAXCTX2 --out $OUT/dry-full2-kivi5
flock --exclusive --nonblock $LOCK $PY $IQ run --profile full2 --kv fp8   --engine-bin $KIVI/bin/basalt --model $PACK --basalt-root $KIVI --python $PY --max-context $MAXCTX2 --seed 1234 --out $OUT/full2-fp8
flock --exclusive --nonblock $LOCK $PY $IQ run --profile full2 --kv kivi5 --engine-bin $KIVI/bin/basalt --model $PACK --basalt-root $KIVI --python $PY --max-context $MAXCTX2 --seed 1234 --out $OUT/full2-kivi5
flock --exclusive --nonblock $LOCK $PY $IQ run --profile full2 --kv fp8   --engine-bin $KIVI/bin/basalt --model $PACK --basalt-root $KIVI --python $PY --max-context $MAXCTX2 --seed 1234 --out $OUT/full2-fp8-rerun
$PY $IQ compare $OUT/full2-fp8 $OUT/full2-kivi5 --floor $OUT/full2-fp8-rerun --out $OUT/compare-full2-kivi5
```
Estimate (not a measurement): about 2,180 s per KV format, up to twice that at deep context. Pass conditions are the gates G1 to G4 as `compare` prints them (the verdict PASS, FAIL or INCONCLUSIVE, `quality.md`); gate T (truncation-rate, +2.0 pp) is a proposal and not in the verdict. The earlier k8v4 result to keep in mind is `results/2026-11-28-k8v4/cmp-k8v4.log`: it passed G1, G3 and G4 and failed the needle G2 lower bound (-12.50 pp against -10 pp). A full2 comparison of fp8 and kivi5 says nothing about `full` results; do not mix them.

## 7. Decode cost per verify window
As `kv-precision.md` ("Decode cost per verify window"): one-shot CLI, random-token prompt, default speculation, 128 new tokens, at 32,768 / 131,072 / 262,144, with `--kv kivi5` and `--kv fp8` on `$KIVI/bin/basalt`, at least three runs per cell, each under `flock --exclusive --nonblock $LOCK`. References (**verified** single runs without variance): fp8 9.50 / 9.59 / 13.87 ms, nvfp4 9.56 / 9.54 / 14.39 ms. The cost of the prompt reader without the far pipeline (prefill time at 32K and 128K compared with fp8) is a **hypothesis** to read from this step.

## 8. Speculative decode end to end
One speculative-decode run with `--kv kivi5` at depth at least 32K that exercises batch windows, a window crossing a 128-token boundary, rollback of rejected draft rows and CUDA graph replay through the engine. Compare the generated tokens with a `--kv fp8` run on the same prompt only for sanity (they will differ). Pass: no CUDA error, no NaN, the run finishes. A parked and restored conversation (checkpoint of format 7) is exercised only if the orchestrator has a parking run available; it has not been tested outside the parity round trip.

## After the window
Copy `$OUT` to `results/YYYY-MM-DD-kv-kivi/`, add a README with the commands and store paths used, and update `kv-kivi.md` ("Not verified" and the capacity estimate) and `kld-ground-truth.md`. Leave `qwen27b.service` as found.
