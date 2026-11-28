# Decode fusion: GPU A/B run plan for the orchestrator

Background, bit-exactness argument and estimates: `decode-fusion.md`. **Nothing here has run on a GPU.** The commands below were not executed. Flag forms are copied from `ultra-context-run-plan.md`, `quality-run-plan.md`, `nvfp4-reader-test-plan.md` and `results/2026-11-28-*`; anything else is marked unverified. Every "expect" line is an expectation, never a result.

## Preconditions (need the user's yes)

- A GPU window in which `qwen27b.service` is stopped **by the owner**. We do not stop, start or restart it. Check `nvidia-smi` shows the card free before every step.
- Prefix every GPU command with `flock --exclusive --nonblock $LOCK` (`LOCK=/run/arcane-gpu/5090.lock`).
- Both modes are run from **one binary**; the only difference is the environment variable `BASALT_INK_FUSE` (default 0, read once at the first combine launch, so set it per process).
- Quality gates in `quality.md` confirmed by the user before step 3.

## 0. Variables (host)

```
REPO=<checkout of this repo at branch decode-fuse>
FUSE=$(nix build $REPO#basalt-fuse --no-link --print-out-paths)          # CPU build, 0001..0006 + 0201
FUSET=$(nix build $REPO#basalt-fuse-tests --no-link --print-out-paths)   # same, with test binaries; its checkPhase ran ctest -L cpu
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt          # unverified today
LOCK=/run/arcane-gpu/5090.lock
OUT=/home/celes/inkling-evidence/decode-fuse/$(date +%F); mkdir -p $OUT; cd $OUT
```

Builds are CPU only. Build one attr at a time, at low priority (`nice -n 19 ionice -c3 nix build --builders "" --max-jobs 1 --cores 4 ...`).

## 1. New parity test (`inkling2_decode_fuse_parity`)

```
flock -xn $LOCK $FUSET/bin/inkling2_decode_fuse_parity | tee parity-fuse.txt; echo "exit=${PIPESTATUS[1]}" >> parity-fuse.txt
```

It runs `attention_decode` in mode 0 then mode 1 for each case and compares the fp32 output and the Q8_1 bytes with `memcmp`. The matrix: T = 1..8, fp8 and nvfp4, window-ring visits (1, 2, 3 and 17 live splits) and full visits (depths 63, 64, 65, 1024, 4096, 32768, 65536, 131072), gate and q8 present and absent, a CUDA-graph capture of mode 1 replayed twice against eager mode 0, and row j alone against row j of T=8.

Pass: exit 0, the last line is `decode fuse parity: ok`, every `fmt=... equal=` line has `equal=1` (and every `graph ... equal=` line too), no `FAIL` line. `hash0` and `hash1` must be identical on each line. Exit 77 or `no CUDA device, skipped` means the test did not run; that is not a pass. Any `equal=0`: stop, keep the file, report the line (the case names the format, kind, depth and T).

## 2. Existing parity tests in both modes

```
for m in 0 1; do
  BASALT_INK_FUSE=$m BASALT_NVFP4_READER=d1 flock -xn $LOCK $FUSET/bin/inkling2_kv_nvfp4_parity --extended | tee kvnvfp4-ext-fuse$m.txt; echo "exit=${PIPESTATUS[1]}" >> kvnvfp4-ext-fuse$m.txt
  BASALT_INK_FUSE=$m flock -xn $LOCK $FUSET/bin/inkling2_kernels_parity     | tee kernels-fuse$m.txt; echo "exit=${PIPESTATUS[1]}" >> kernels-fuse$m.txt
  BASALT_INK_FUSE=$m flock -xn $LOCK $FUSET/bin/inkling2_kv_int8_parity     | tee kvint8-fuse$m.txt;  echo "exit=${PIPESTATUS[1]}" >> kvint8-fuse$m.txt
done
for t in kvnvfp4-ext kernels kvint8; do diff <(grep -o 'hash=[0-9a-f]*' $t-fuse0.txt) <(grep -o 'hash=[0-9a-f]*' $t-fuse1.txt) && echo "$t hash= equal"; done
```

Pass: all six exits 0 and the `hash=` fields are identical between mode 0 and mode 1 (the same comparison `kv-precision.md` made between readers). `inkling2_kernels_parity` and `inkling2_kv_int8_parity` may print no `hash=` field (unverified); then compare the whole output, which should be byte-identical apart from timing text. The INT8 test checks that v1 stays in use for INT8, so it must be unchanged.

## 3. End-to-end greedy generation, mode 0 against mode 1

Same binary, same prompt, same seed, `--kv nvfp4`, `BASALT_NVFP4_READER=d1`. Flag form from `ultra-context-run-plan.md` step 1 (`--tokens`, `--kv`, `--max-context`, `--max-new`); whether the CLI prints token ids and how greedy decoding is selected is **unverified**, check `basalt --help` first.

```
python3 - <<'PY'
import random
for n in (32768, 262144):
    random.seed(1)
    open(f"p{n}.ids","w").write(",".join(str(random.randrange(1000,150000)) for _ in range(n)))
PY
for n in 32768 262144; do for m in 0 1; do
  BASALT_INK_FUSE=$m BASALT_NVFP4_READER=d1 flock -xn $LOCK timeout 1800 $FUSE/bin/basalt --model $PACK \
    --tokens "$(cat p$n.ids)" --kv nvfp4 --max-context 267264 --max-new 256 > gen-$n-fuse$m.txt 2>&1
done; done
for n in 32768 262144; do for m in 0 1; do grep -v '^basalt' gen-$n-fuse$m.txt | sha256sum; done; done
```

Pass: for each prompt, the output token ids (the lines that are not engine log lines) hash identically in mode 0 and mode 1. Also run the quality suite as in `quality-run-plan.md` step 4 once with `BASALT_INK_FUSE=0` and once with `=1` (`--profile smoke` then `full`, same `--seed 1234`, same `--max-context`, `--out $OUT/q-fuse0` and `$OUT/q-fuse1`) and `$PY $IQ compare $OUT/q-fuse0 $OUT/q-fuse1`. Pass: scores unchanged (identical, since the outputs should be bit-identical). Any token difference: stop and report the first differing position.

## 4. nsys of both modes

Commands as in `results/2026-11-28-nsys` (the exact `nsys profile` invocation is not recorded in that directory; the report names `prof-<ctx>.nsys-rep` under `/home/celes/inkling-evidence/nsys/`; the options below are unverified):

```
for i in 1 2 3 4 5; do for m in 0 1; do     # alternate order; for i even, swap to 1 0
  BASALT_INK_FUSE=$m BASALT_NVFP4_READER=d1 flock -xn $LOCK nsys profile -o prof-$n-fuse$m-run$i \
    $FUSE/bin/basalt --model $PACK --tokens "$(cat p$n.ids)" --kv nvfp4 --max-context 267264 --max-new 256 > run-$n-fuse$m-$i.txt 2>&1
  nsys stats -r cuda_gpu_kern_sum --format csv prof-$n-fuse$m-run$i.nsys-rep > kern-$n-fuse$m-$i.csv
done; done
```

Run for `n` = 32768 and 262144, N >= 5 runs per mode per size, alternating mode order between runs (0,1 then 1,0 ...) to spread drift. Compare per run:

- `attn_combine_kernel` (mode 0) against `attn_combine_v2_kernel` (mode 1): total ns, calls, average ns per call. The call counts must be equal.
- verify window time (as `profile.md` derives it, decode-only kernels over the window count 242 at 32K, 255 at 262K).

Report mean and spread (min, max, standard deviation) over the N runs. Reference rows from `profile.md` (single runs, not N-run means): combine 0.9 ms per window at 32K, about 2.1 ms at 262K, window 9.43 ms and 12.09 ms. Expectation (ESTIMATE, from `decode-fusion.md` section 6): combine down by a fifth to a third at 32K, about 0.2 to 0.3 ms per window, 2 to 3% of the window. No expectation is held for 262K. The run decides.

## 5. ncu of `attn_combine_v2_kernel`

Flag forms as in `results/2026-11-28-ncu-decode/` (6 decode launches, 32K, d1, nvfp4; copy the invocation from the `.txt` headers, unverified here):

```
BASALT_INK_FUSE=1 BASALT_NVFP4_READER=d1 flock -xn $LOCK ncu -k regex:attn_combine --launch-skip <as in the recorded run> --launch-count 6 \
  $FUSE/bin/basalt --model $PACK --tokens "$(cat p32768.ids)" --kv nvfp4 --max-context 40000 --max-new 8 > ncu-attn_combine_v2-32k.txt 2>&1
```

Record duration, DRAM % of peak, SM %, warps active and registers beside the recorded v1 numbers (7.3 to 10.5 us, 14 to 36%, 3 to 5%, 12 to 14%, 78 registers; `profile.md`). Registers should read 48 (the build's `cuobjdump` figure, a build result). Everything else is an open question. Repeat at 262K, where the recorded run captured nothing (launch-skip beyond the decode launches): choose a smaller `--launch-skip`.

## 6. Default-flip criteria

Flip only if all hold:

1. Step 1: every `equal=` is 1, exit 0.
2. Step 2: all exits 0 and `hash=` identical in both modes.
3. Step 3: token ids identical at 32K and 262K, quality scores unchanged.
4. Step 4: no regression at 1-row decode (a short prompt with `--max-new` large enough for speculation off or rows = 1; whether the CLI can force 1 row is unverified), and the mode-1 window time is no worse than mode 0 beyond the run-to-run spread at 32K and 262K. If the gain is below the spread, do not flip (the change is then not justified).
5. Graph replay: the graph lines of step 1 are equal=1 and the end-to-end runs (which use graphs if the engine does) pass.

The one-line change to flip the default: in `decode_fuse_mode_storage()` (in `fuse_combine.cuh`, patch 0201) the initializer returns `(v != nullptr && std::strcmp(v, "1") == 0) ? 1 : 0`. Replace it with `(v == nullptr || std::strcmp(v, "0") != 0) ? 1 : 0`, regenerate `patches-fuse/0201-*.patch` with `git format-patch --start-number 201`, and rebuild `basalt-fuse`.

**Rollback:** unset `BASALT_INK_FUSE` (or set it to 0). The launch goes back to `attn_combine_kernel` on its old grid with no rebuild. If the default was flipped, set `BASALT_INK_FUSE=0` or revert the patch.

## What this plan does not do

It does not stop or restart `qwen27b.service`, does not touch `nix-flakes-refactored`, and does not run anything on a host without the owner's GPU window.
