# Decode fusion: GPU A/B run plan for the orchestrator
Background, bit-exactness argument and estimates: `decode-fusion.md` (sections 1 to 9 for bit 1, sections 10 to 18 for bits 2 and 4). **Nothing in bits 2 and 4 has run on a GPU, and nothing below was executed.** Flag forms are copied from the earlier run plans (`ultra-context-run-plan.md`, `quality-run-plan.md`, `nvfp4-accuracy-run-plan.md`, `expert-decode-run-plan.md`, `benchmarks.md`) and from `results/2026-11-28-decode-fuse/`; anything else is marked **unverified**. Every "expect" line is an expectation, never a result.
`BASALT_INK_FUSE` is a bit mask: 1 combine v2 (0201), 2 controller chain fusion (0202), 4 ring-window combine in the attention tail (0203). The masks under test are `0, 1, 2, 4, 6, 7` (`M="0 1 2 4 6 7"`). Mask 0 is the reference. The parity test also covers 5; it is not part of the timing runs.
## Preconditions (need the user's yes)
- A GPU window in which `qwen27b.service` is stopped **by the owner**. We do not stop, start or restart it. Check `nvidia-smi` shows the card free before every step.
- Prefix every GPU command with `flock --exclusive --nonblock $LOCK` (`LOCK=/run/arcane-gpu/5090.lock`).
- One binary for all masks (`$FUSE`, `$FUSET`); the only difference is `BASALT_INK_FUSE`, read once at first use, so set it per process (never `export` it in the shell).
- Quality gates in `quality.md` confirmed by the user before step 3.
- **Fused controller trap**: bit 2 waits with a bounded spin that ends in `__trap()` (about 0.27 s, ESTIMATE, `decode-fusion.md` section 12). A trap kills only the test process's CUDA context. If a step ends in a trap or a hang, stop, keep the output, and do not retry on the shared card.
## 0. Variables (host)
```
REPO=<checkout of this repo at branch decode-fuse2>
FUSE=$(nix build $REPO#basalt-fuse --no-link --print-out-paths)          # CPU build, 0001..0006 + 0201..0203
FUSET=$(nix build $REPO#basalt-fuse-tests --no-link --print-out-paths)   # same, with test binaries; checkPhase ran ctest -L cpu
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt          # unverified today
BASE=/home/celes/inkling-models/inkling2-bf16-base.kld
LOCK=/run/arcane-gpu/5090.lock
M="0 1 2 4 6 7"
OUT=/home/celes/inkling-evidence/decode-fuse2/$(date +%F); mkdir -p $OUT; cd $OUT
```
Builds are CPU only, one at a time, at low priority: `nice -n 19 ionice -c3 nix build --builders "" --max-jobs 1 --cores 4 <attr> --no-link --print-out-paths`. Per-patch attrs exist (`basalt-fuse-0201`, `-0202`, `-0203`, each with `-tests`) if a result needs bisecting to one patch.
## 1. New parity test (`inkling2_decode_fuse_parity`)
```
flock -xn $LOCK $FUSET/bin/inkling2_decode_fuse_parity | tee parity-fuse.txt; echo "exit=${PIPESTATUS[1]}" >> parity-fuse.txt
```
The test sets the mask itself (`decode_fuse_set_mode_for_test`), so it takes no environment variable. It compares masks 1, 4, 5 against 0 on the `attention_decode` matrix (including `out == nullptr` window cases at positions 10, 63, 64, 130, 1100, 5000, 40000, T = 1..8, graph replay, row invariance at mask 5, and a T sequence 3, 8, 11, 3, 8 on one scratch) and masks 1, 2, 4, 5, 6, 7 against 0 on the visit chain (mix_norm, controllers, prepare, attention, post_attn, controllers; fp8 and nvfp4; window and full; T = 1..8 with messages, T = 8 without; each mask eager inside and outside `PdlScope`; graphs at T = 8 and T = 3 launched 8, 3, 8; a busy-kernel stress for masks 2 and 7; row invariance at mask 7).
Pass: exit 0, last line `decode fuse parity: ok`, every `equal=` field is 1 (graph lines too), no `FAIL`, `hash0` and `hash1` identical on each line. Exit 77 or `no CUDA device, skipped` means it did not run: not a pass. Any `equal=0` or trap: stop, keep the file, report the line (it names format, kind, depth, T and mask).
## 2. Existing parity tests per mask
```
for m in $M; do
  BASALT_INK_FUSE=$m BASALT_NVFP4_READER=d1 flock -xn $LOCK $FUSET/bin/inkling2_kv_nvfp4_parity --extended | tee kvnvfp4-ext-f$m.txt; echo "exit=${PIPESTATUS[1]}" >> kvnvfp4-ext-f$m.txt
  BASALT_INK_FUSE=$m flock -xn $LOCK $FUSET/bin/inkling2_kernels_parity | tee kernels-f$m.txt; echo "exit=${PIPESTATUS[1]}" >> kernels-f$m.txt
  BASALT_INK_FUSE=$m flock -xn $LOCK $FUSET/bin/inkling2_kv_int8_parity | tee kvint8-f$m.txt; echo "exit=${PIPESTATUS[1]}" >> kvint8-f$m.txt
done
for t in kvnvfp4-ext kernels kvint8; do for m in 1 2 4 6 7; do
  diff <(grep -o 'hash=[0-9a-f]*' $t-f0.txt) <(grep -o 'hash=[0-9a-f]*' $t-f$m.txt) && echo "$t f$m hash= equal"; done; done
```
Pass: all 18 exits 0 and the `hash=` fields identical between mask 0 and every other mask. `inkling2_kernels_parity` and `inkling2_kv_int8_parity` may print no `hash=` field (unverified); then compare the whole output, byte-identical apart from timing text. `inkling2_kernels_parity` `test_controllers` (`kernels_parity.cpp`, `~`:958-1068) compares `controllers()` with a CPU reference at several shapes; at masks 2, 6 and 7 it exercises the fused controller. The INT8 test checks INT8 keeps v1, so it must be unchanged at every mask.
## 3. End-to-end greedy generation identity at 32K and 262K, per mask
Same binary, prompt, seed, `--kv nvfp4`, `BASALT_NVFP4_READER=d1`. Flags from `ultra-context-run-plan.md` step 1 and `results/2026-11-28-decode-fuse/gen-*.txt`; whether the CLI prints token ids and how greedy decoding is selected is **unverified**: check `basalt --help` first.
```
python3 - <<'PY'
import random
for n in (32768, 262144):
    random.seed(1)
    open(f"p{n}.ids","w").write(",".join(str(random.randrange(1000,150000)) for _ in range(n)))
PY
for n in 32768 262144; do for m in $M; do
  BASALT_INK_FUSE=$m BASALT_NVFP4_READER=d1 flock -xn $LOCK timeout 1800 $FUSE/bin/basalt --model $PACK \
    --tokens "$(cat p$n.ids)" --kv nvfp4 --max-context 267264 --max-new 256 > gen-$n-f$m-0.txt 2>&1
done; done
for n in 32768 262144; do for m in $M; do echo "$n f$m $(grep -v '^basalt' gen-$n-f$m-0.txt | sha256sum)"; done; done
```
Pass: for each prompt, the non-log lines hash identically for every mask. Also the quality suite (`quality-run-plan.md` step 4) once at mask 0 and once each at 2, 4, 7 (`--profile smoke` then `full`, same `--seed 1234` and `--max-context`, `--out $OUT/q-f<mask>`), then `$PY $IQ compare $OUT/q-f0 $OUT/q-f<mask>`: scores identical. Any token difference: stop and report the first differing position.
## 4. nsys, 3 runs per mask, 32768 and 262144
Names follow `results/2026-11-28-decode-fuse/`: `kern-<n>-f<mask>-<i>_cuda_gpu_kern_sum.csv` and `gen-<n>-f<mask>-<i>.txt`, i = 1..3. The exact `nsys profile` options of the earlier run are not recorded (the old plan marks them unverified, and so is this):
```
for n in 32768 262144; do for i in 1 2 3; do
  order="$M"; [ $((i % 2)) -eq 0 ] && order=$(echo $M | tr ' ' '\n' | tac | tr '\n' ' ')    # alternate the order between runs
  for m in $order; do
    BASALT_INK_FUSE=$m BASALT_NVFP4_READER=d1 flock -xn $LOCK nsys profile -o prof-$n-f$m-$i \
      $FUSE/bin/basalt --model $PACK --tokens "$(cat p$n.ids)" --kv nvfp4 --max-context 267264 --max-new 256 > gen-$n-f$m-$i.txt 2>&1
    nsys stats -r cuda_gpu_kern_sum --format csv -o kern-$n-f$m-$i prof-$n-f$m-$i.nsys-rep      # file name gets the _cuda_gpu_kern_sum.csv suffix (unverified)
    nsys stats -r cuda_gpu_trace --format csv -o trace-$n-f$m-$i prof-$n-f$m-$i.nsys-rep
  done
done; done
```
Compare per run, as `profile.md` derives it: **decode-only window time** = decode-only kernels per window, with 242 windows at 32K and 255 at 262K. Reference rows from `profile.md` (single runs): window 9.43 ms at 32K, 12.09 ms at 262K; `results/2026-11-28-decode-fuse/` runs of mask 0: 9.48 / 9.50 / 9.50 ms and 12.19 / 12.07 / 12.02 ms (the spread between runs of the same mode there is 0.02 ms at 32K and 0.17 ms at 262K).
Kernel counts per window expected from the 32K nsys CSV (mask 0): `ctrl_down` 48, `ctrl_up_rows` 48, `ctrl_blend` 48, `attn_combine` 48 (40 ring + 8 full), `attn_mma_kernel` (window rings) 40. Expectation (ESTIMATE, arithmetic in `decode-fusion.md` section 13): mask 2 removes the three controller kernels' 144 launches and adds 48 `ctrl_fused_kernel`; mask 4 removes the 40 ring combines (8 full-visit combines remain). Check these counts in the CSVs first; a mask that does not change the counts did not engage (a silent fallback).
**Gap measurement** from the `cuda_gpu_trace` csv: for the kernels on the main stream sorted by start time, gap = start(next) - end(previous). Report the mean and the median gap per mask over the decode window, and per boundary (`attn_mma_kernel`->`attn_combine`, `ctrl_down`->`ctrl_up_rows`->`ctrl_blend`, `ctrl_fused_kernel`->next). The column names of the trace csv are unverified. PDL overlap makes start times begin early (`decode-fusion.md` section 16), so use the window time as the decision number and the gaps as the explanation. This replaces the 1 to 3 us per boundary ESTIMATE.
Report mean, min, max and standard deviation over the 3 runs per mask and size. With 3 runs a standard deviation is a rough figure; the min to max range is the spread used in step 8.
## 5. `basalt-bench` fixtures per mask
Form from `docs/benchmarks.md:10`, `expert-decode-run-plan.md:65-70`:
```
for m in $M; do
  BASALT_INK_FUSE=$m BASALT_NVFP4_READER=d1 flock -xn $LOCK $FUSE/bin/basalt-bench --model $PACK \
    -t conv,struct,prose -p 16384,65536,131072 --seed 1 -- --kv nvfp4 --max-context 262144 > bench-f$m.txt 2>&1
done
```
Whether `basalt-bench` is in `$FUSE/bin` is unverified (the old plan names `$XT/bin/basalt-bench`); `ls $FUSE/bin` first. Reference at mask 0 and 1 (single runs, `results/2026-11-28-decode-fuse/`, `basalt-bench -t conv,struct,prose --seed 1`): conv 305 / 306, struct 762 / 756, prose 269 / 267 (units as printed there; unverified). Fixtures are one run each, cold: treat differences below the mask 0 to mask 1 difference above as noise.
## 6. Wikitext KLD identity per mask
Form from `results/2026-11-27-kv-fp8-vs-nvfp4/q.sh` and `nvfp4-accuracy-run-plan.md:97-103`:
```
for m in $M; do
  BASALT_INK_FUSE=$m BASALT_NVFP4_READER=d1 flock -xn $LOCK $FUSE/bin/basalt-bench --model $PACK --quality 100 --kld-base $BASE -- --kv nvfp4 > kld-f$m.txt 2>&1
done
for m in 1 2 4 6 7; do diff <(grep -v -i 'ms\|tok/s\|time' kld-f0.txt) <(grep -v -i 'ms\|tok/s\|time' kld-f$m.txt) > /dev/null && echo "f$m identical"; done
```
Expect (unverified until run): PPL, KLD mean, p99 and top-1 identical to the last printed digit for every mask. The timing filter is a guess; read the unfiltered files if a diff shows only timing lines. Reference rows for nvfp4 KV (`kv-precision.md`): PPL 7.0803, KLD mean 0.00665, p99 0.0606, top-1 96.43%. Any difference in the numbers means a numerics change: stop and return the files.
## 7. ncu of the new kernels
Flag forms as in `results/2026-11-28-ncu-decode/` (copy the invocation from the `.txt` headers; unverified here):
```
BASALT_INK_FUSE=2 BASALT_NVFP4_READER=d1 flock -xn $LOCK ncu -k regex:ctrl_fused --launch-skip <as in the recorded run> --launch-count 6 \
  $FUSE/bin/basalt --model $PACK --tokens "$(cat p32768.ids)" --kv nvfp4 --max-context 40000 --max-new 8 > ncu-ctrl_fused-32k.txt 2>&1
BASALT_INK_FUSE=4 BASALT_NVFP4_READER=d1 flock -xn $LOCK ncu -k regex:attn_mma_kernel --launch-skip <as above> --launch-count 6 \
  $FUSE/bin/basalt --model $PACK --tokens "$(cat p32768.ids)" --kv nvfp4 --max-context 40000 --max-new 8 > ncu-attn_mma_tail-32k.txt 2>&1
```
Under ncu a kernel is replayed serially and the spin waits of `ctrl_fused_kernel` need co-resident CTAs: ncu serialises replays, not CTAs of one launch, so this is expected to work, but **unverified**; if it hangs, stop (the trap bound is about 0.27 s, ESTIMATE). Record duration, registers, achieved occupancy and waves per SM for `ctrl_fused_kernel`. Registers should read 96 / 167 / 167 / 176 for `<1,2>`, `<4,4>`, `<2,8>`, `<2,16>` and 135 / 151 for the TAIL `attn_mma_kernel<true,16,..>` / `<true,32,..>` (build results, `decode-fusion.md` section 12). The occupancy (one CTA per SM, about 2 waves for 336 CTAs) is the open question this step answers; ncu "Occupancy" and "Launch Statistics" sections show it. Select the TAIL launches by the kernel name with `TAIL` in the demangled name (`--kernel-name-base demangled`, unverified).
## 8. Default-flip criteria, per-bit keep or drop, rollback
A bit is kept (as a candidate to turn on by default, one bit at a time) only if all hold:
1. Step 1: every `equal=` is 1, exit 0, no trap.
2. Step 2: all exits 0 and `hash=` identical to mask 0.
3. Step 3: token ids identical at 32K and 262K, quality scores identical.
4. Step 6: KLD, PPL and top-1 identical.
5. Step 4: **the decode window time at that mask beats mask 0 by more than the run-to-run spread** at both 32K and 262K (min to max over the 3 runs of both modes do not overlap). A gain inside the spread is not a gain: drop the bit.
6. No regression at 1-row decode (a short prompt, or a setting that forces 1 row; whether the CLI can force 1 row is unverified).
7. Graph lines of step 1 and the end-to-end runs (which use graphs if the engine does) pass.
Bits are judged independently: compare mask 2 and mask 4 each against 0, then mask 6 against the better single bit and mask 7 against 6. Keep a bit only if it helps on its own; drop the one that does not and say so in the report. If mask 2 loses because of the 1-CTA-per-SM occupancy (step 7), the remedy is a lower register count (a separate patch) or dropping the bit; do not tune on the shared card without a new window.
Flipping a default: in `decode_fuse_mode_storage()` (`fuse_combine.cuh`, parsing added by patch 0202) the initializer returns 0 when the variable is unset or empty (`if (v == nullptr || *v == '\0') return 0;`). Make that return the kept mask (for example 6), regenerate the patch that holds the line with `git format-patch --start-number 202` on the `fuse2` branch of the pin copy, and rebuild `basalt-fuse`. Not done here.
**Rollback:** unset `BASALT_INK_FUSE` or set it to 0: `controllers()` launches `ctrl_down`, `ctrl_up_rows`, `ctrl_blend` again and the combine launch is the old kernel on its old grid, with no rebuild. The counters stay allocated and zeroed and are not read. If a default was flipped, set `BASALT_INK_FUSE=0` or revert the patch.
## What this plan does not do
It does not stop or restart `qwen27b.service`, does not touch `nix-flakes-refactored`, and does not run anything on a host without the owner's GPU window.
