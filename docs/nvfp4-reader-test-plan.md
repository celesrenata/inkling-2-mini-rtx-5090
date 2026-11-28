# NVFP4 reader patches A, B, C, D1, D2, D3, X1: GPU test plan
**Nothing in this document has been run on a GPU.** Patches 0003 (A), 0004 (B), 0005 (C), 0006 (D1), 0007 (D2), 0008 (D3) and 0009 (X1) were only compiled and checked with `ctest -L cpu` (no CUDA device in the nix sandbox) and reviewed by reading. No parity result, bit-equality result or timing exists for them. Every statement below about expected behavior comes from reading the code and the patch descriptions. The orchestrator runs all GPU tests, in a controlled window the user has agreed to. This plan does not start, stop or restart `qwen27b.service`, and the person following it must arrange the window and the service state themselves.

## What the patches are
| Patch | Flake attrs (`packages.x86_64-linux.`) | Reader modes added | Compiled default |
|---|---|---|---|
| 0001+0002 (PR #702, baseline) | `basalt-nvfp4kv`, `basalt-nvfp4kv-tests` | none (legacy reader only, no switch) | legacy |
| 0003, reader A (exact `prmt` E2M1 decode) | `basalt-nvfp4kv-readerA`, `basalt-nvfp4kv-readerA-tests` | `legacy`, `a` | `a` |
| 0004, reader B (cp.async staged raw ring, cumulative on A) | `basalt-nvfp4kv-readerB`, `basalt-nvfp4kv-readerB-tests` | adds `b2`, `b3` | `b2` |
| 0005, reader C (KH=32 staged variant on the `half_kv` launch, cumulative on B) | `basalt-nvfp4kv-readerC`, `basalt-nvfp4kv-readerC-tests` | adds `c` | `c` |
| 0006, reader D1 (new sm_120a unit `attn_nvfp4_d.cu`, kernel `attn_nvfp4_d_kernel<BM,1>`: quad softmax with the exact xor tree, hoisted K fragments, 80 B-pitch ring) | `basalt-nvfp4kv-readerD1`, `basalt-nvfp4kv-readerD1-tests` | adds `d1` | `d1` |
| 0007, reader D2 (hardware E2M1 decode `cvt.rn.f16x2.e2m1x2`, VER 2) | `basalt-nvfp4kv-readerD2`, `basalt-nvfp4kv-readerD2-tests` | adds `d2` | `d2` |
| 0008, reader D3 (residency rewrite, VER 3; see "Resource gate result") | `basalt-nvfp4kv-readerD3`, `basalt-nvfp4kv-readerD3-tests` | adds `d3` | `d3` |
| 0009, reader X1 (**experimental**, VER 4: Q quantised to NVFP4, QK on `mma.kind::mxf4nvf4.block_scale`; changes numerics) | `basalt-nvfp4kv-readerX1`, `basalt-nvfp4kv-readerX1-tests` | adds `x1` | `d3` (x1 is never a default) |
| pristine pin (fp8/fp16/int8 reference, no NVFP4) | `basalt`, `basalt-tests` | none | none |

All attrs exist and evaluate (`nix eval .#packages.x86_64-linux.<attr>.name`). Because each build contains every earlier mode, **one `readerX1-tests` binary can run all nine modes** (`legacy a b2 b3 c d1 d2 d3 x1`) by setting an environment variable; `readerC-tests` still runs the first five. The older builds are only needed to confirm that a patch alone (not just its mode inside C) behaves the same.

### Switching a patch off
There is no compile-time switch. Each patch is selected at run time by `BASALT_NVFP4_READER`, read once per process on the host (`std::getenv`, so CUDA graph capture sees one fixed kernel):

| `BASALT_NVFP4_READER` | Meaning |
|---|---|
| `legacy` | patch 0001+0002 reader, byte for byte (`attn_mma_kernel<false,BM,64,true,0>`) |
| `a` | A only: exact `prmt` decode, old data path |
| `b2` | B with a 2-stage ring (KH=64) |
| `b3` | B with a 3-stage ring (KH=64, 1 block per SM) |
| `c` | C: KH=32 staged kernel (RD=4) on the `half_kv` launch, `b2` on every other launch |
| `d1` | D1: `attn_nvfp4_d_kernel<BM,1>` on every NVFP4 launch (ignores `half_kv`); bit-identical numerics by contract |
| `d2` | D2: d1 with the hardware E2M1 decode (VER 2); bit-identical by contract, decode proven only by the selftest on a GPU |
| `d3` | D3: residency rewrite (VER 3); BM16 / BM24 / BM32 by rows per launch (`max_seg_rows*kGroup`: <=16, <=24, else); bit-identical by contract |
| `x1` | X1 (VER 4), **experimental**: QK in NVFP4 on `mma.kind::mxf4nvf4`; **not bit-identical, its `hash=` is not compared** |

Unset or unknown values silently select the compiled default of that build (`a`, `b2`, `c`, `d1`, `d2`, `d3`, `d3` in A, B, C, D1, D2, D3, X1). A mode that a build does not contain (for example `d3` in `$OUT_D2`) therefore runs that build's default, not `d3`: do not read such a run as a test of the mode. So "patch off" means `BASALT_NVFP4_READER=legacy`, and "C off, B on" means `BASALT_NVFP4_READER=b2`. To drop a patch from the source instead, remove it from `patches/` (the flake applies every file up to the `patchSet` prefix). The decode self-test and the `hash=` field are in the parity binary from 0003 on and cannot be turned off.

## Preconditions (orchestrator)
- GPU idle window, with `qwen27b.service` handled by the orchestrator. The raw binaries need no `INKLING2_ALLOW_GPU`; they initialise CUDA directly. Exit codes: 0 ok, 77 no CUDA device (skip), 1 any failed check, 2 bad usage.
- Build on the host (as in `docs/build-log.md`), once, before the window:
```
nix build --builders "" --max-jobs 1 --cores 4 --no-link --print-out-paths \
  github:celesrenata/inkling-2-mini-rtx-5090#basalt-nvfp4kv-readerX1-tests
```
  (or `.#...` from a checkout; wrap in `nice -n 19 ionice -c3`). Repeat for `basalt-nvfp4kv-readerD3-tests`, `-readerD2-tests`, `-readerD1-tests`, `-readerC-tests`, `-readerA-tests`, `-readerB-tests` and `basalt-nvfp4kv-tests` as needed. The `readerX1-tests` binary contains every mode, so it alone covers the loops below; the other builds only confirm that a patch alone behaves like its mode inside X1. The store paths at the time of writing are in the table at the end.
- Shell setup for the commands below:
```
OUT_BASE=$(nix build --builders "" --no-link --print-out-paths .#basalt-nvfp4kv-tests)
OUT_A=$(nix build --builders "" --no-link --print-out-paths .#basalt-nvfp4kv-readerA-tests)
OUT_B=$(nix build --builders "" --no-link --print-out-paths .#basalt-nvfp4kv-readerB-tests)
OUT_C=$(nix build --builders "" --no-link --print-out-paths .#basalt-nvfp4kv-readerC-tests)
OUT_D1=$(nix build --builders "" --no-link --print-out-paths .#basalt-nvfp4kv-readerD1-tests)
OUT_D2=$(nix build --builders "" --no-link --print-out-paths .#basalt-nvfp4kv-readerD2-tests)
OUT_D3=$(nix build --builders "" --no-link --print-out-paths .#basalt-nvfp4kv-readerD3-tests)
OUT_X1=$(nix build --builders "" --no-link --print-out-paths .#basalt-nvfp4kv-readerX1-tests)   # all nine modes
mkdir -p results && cd results
```
  The binary is `$OUT_X/bin/inkling2_kv_nvfp4_parity`. It takes the flags `--bench` and (from 0006) `--extended`.

## Baselines
1. **Current `basalt-nvfp4kv`** (`$OUT_BASE`). Run once: `$OUT_BASE/bin/inkling2_kv_nvfp4_parity | tee parity-base.txt` and `--bench > bench-base-$i.txt` three times. Its parity lines have **no** `hash=` field and there is no self-test line. Compare `max_abs`, `max_rel`, `finite`, `invariant`, `launch_bound`, `batch` against the patched runs; the numeric fields must match to the printed digits if the outputs are bit-identical.
2. **Pinned fp8.** The pristine pin (`basalt-tests`) does not contain `inkling2_kv_nvfp4_parity` (it comes from patch 0001), so the fp8 baseline is the `fp8` rows of the `--bench` output of the baseline binary above. FP8, FP16 and INT8 launches only reach `RD==0` code in patches A, B, C, so their rows in the A/B/C binaries serve as a noise check: if `fp8` rows move between binaries by more than run-to-run noise, the machine state changed, not the code.
3. **Legacy mode inside each patched build** (`BASALT_NVFP4_READER=legacy`), which separates a patch's effect from a build or machine-state difference.

## Parity, per patch (cumulative)
Command per mode (from one binary; exit status checked):
```
for m in legacy a b2 b3 c d1 d2 d3; do
  BASALT_NVFP4_READER=$m $OUT_X1/bin/inkling2_kv_nvfp4_parity | tee parity-X1-$m.txt; echo "exit=${PIPESTATUS[0]}" >> parity-X1-$m.txt
done
# experimental, reported separately (hash not compared):
BASALT_NVFP4_READER=x1 $OUT_X1/bin/inkling2_kv_nvfp4_parity | tee parity-X1-x1.txt; echo "exit=${PIPESTATUS[0]}" >> parity-X1-x1.txt
```
(`PIPESTATUS` is the bash form; in zsh use `pipestatus[1]`.) The older per-build loops stay valid for `$OUT_C` with `for m in legacy a b2 b3 c`.
Patch-alone runs (no env var, compiled default; expect the mode in the table above):
```
$OUT_A/bin/inkling2_kv_nvfp4_parity | tee parity-A.txt        # default a
$OUT_B/bin/inkling2_kv_nvfp4_parity | tee parity-B.txt        # default b2
for m in legacy a; do BASALT_NVFP4_READER=$m $OUT_A/bin/inkling2_kv_nvfp4_parity | tee parity-A-$m.txt; done
for m in legacy a b2 b3; do BASALT_NVFP4_READER=$m $OUT_B/bin/inkling2_kv_nvfp4_parity | tee parity-B-$m.txt; done
$OUT_D1/bin/inkling2_kv_nvfp4_parity | tee parity-D1.txt      # default d1
$OUT_D2/bin/inkling2_kv_nvfp4_parity | tee parity-D2.txt      # default d2
$OUT_D3/bin/inkling2_kv_nvfp4_parity | tee parity-D3.txt      # default d3
$OUT_X1/bin/inkling2_kv_nvfp4_parity | tee parity-X1.txt      # default d3, NOT x1
```
Note: the env var is a runtime switch on a process, so a mode that is not in a build (for example `c` in `$OUT_B`, or `d3` in `$OUT_D2`) falls back to that build's default. Do not read such a run as a test of that mode.

### Output format (patch A onward)
```
kv_nvfp4_parity: rows=... width=... row_bytes=... mismatches=0 max_abs=... max_rel(|x|>=1e-2)=...
kv nvfp4 decode selftest: words=<N> mismatches=0
kv nvfp4 parity: depth=<D> T=<W> full|window max_abs=... max_rel(|ref|>=1e-2)=... finite=1 invariant=1 launch_bound=1 batch=<1|-1> hash=<16 hex digits>
```
The baseline prints the same lines without the selftest line and without `hash=`.

Builds from 0007 (D2) on print one more line before the first `kv_nvfp4_parity:`/`kv nvfp4 parity:` case, and builds from 0008 (D3) print a second:
```
kv nvfp4 d decode selftest: ... mismatches=0         (0007: cvt.rn.f16x2.e2m1x2 decode against the prmt decode, word for word; expected words= count is printed by the binary)
kv nvfp4 d fragment selftest: rows=65536 mismatches=0   (0008: d3 fragment-order decode of K, 65,536 rows)
```
Both must read `mismatches=0` and a non-zero value fails the binary (exit 1). The exact text of the first line is whatever `nvfp4_d_decode_selftest()` prints; compare it only for `mismatches=0`. The open risk of D2 is cvt decode of `-0` and NaN scale words, which only this line covers. Under `BASALT_NVFP4_READER=x1` every parity line starts with `mode=x1 EXPERIMENTAL`; both selftests still run and must give `mismatches=0`.

#### `--extended` (from 0006)
```
for m in legacy a b2 b3 c d1 d2 d3; do
  BASALT_NVFP4_READER=$m $OUT_X1/bin/inkling2_kv_nvfp4_parity --extended | tee parity-ext-$m.txt
done
BASALT_NVFP4_READER=x1 $OUT_X1/bin/inkling2_kv_nvfp4_parity --extended | tee parity-ext-x1.txt
```
`--extended` adds widths {4, 5, 7, 9, 10} and depths {1027, 4101, 33003} to the case list; the default output is unchanged. It exists because d3 has a 24-row (BM24) launch class and widths 9 and 10 (rows 9..10 with the group factor) take the generic BM32 path. Which cases take which BM class is argued from the code, not shown by a run; use the ncu kernel names below to confirm. Coverage still excludes depths 262144 and above in the parity cases (only `--bench` reaches 262144).

### Invariants to check, per run
| Check | Expected | Source |
|---|---|---|
| exit status | 0 | `ok &=` chain in `check_attention_nvfp4`; 77 means no device |
| `kv_nvfp4_parity:` writer line | `mismatches=0` | unchanged from 0001 |
| selftest line (A onward) | `words=` equals 4*256*65536 + 2^20 = 68157440 and `mismatches=0` | `decode8_nvfp4_h2_prmt` against `decode8_nvfp4_h2`, compared as 32-bit words |
| every `kv nvfp4 parity:` line | `finite=1 invariant=1 launch_bound=1`, `batch=1` for T>=2, `batch=-1` for T=1 | batch invariance and launch-bound independence of a row's bits |
| `max_rel(|ref|>=1e-2)` | about 7e-4 (the baseline value; the test fails at 0.05), `max_abs` below 0.002 | CPU reference |
| `hash=` | identical, case by case, in all eight modes (`legacy`, `a`, `b2`, `b3`, `c`, `d1`, `d2`, `d3`) and in every build's `legacy`/default run; **`x1` is excluded** (it changes numerics) and reported on its own | outputs are bit-identical by construction: the decoded fp16 words, the mma operand order (z=64, 64-key chunks, same k order), the softmax xor-tree sum and the chunk-to-split partition are unchanged (`plan.md` section 1). Argued by reading, `softmax_tree_check` (mismatches=0 on 10^6 rows) and the selftests; not run |
| `x1` lines | `mode=x1 EXPERIMENTAL`, `finite=1 invariant=1 launch_bound=1 batch` ok, `max_rel` below 0.5; `hash=` printed but never compared; `max_abs` gate dropped | the numbers (`max_rel`, `max_abs`) are the deliverable: the Q quantisation error has never been measured |
| the two d selftest lines | `mismatches=0` | see above |
| numeric fields vs baseline | `max_abs`, `max_rel` equal the baseline's to the printed digits (all eight modes; not `x1`) | same reason |

A `hash=` difference between modes, or any `invariant`/`launch_bound`/`batch` flag of 0, is a defect in the newer mode, not noise. The hash covers the output bits of the whole case, so a single differing value shows up.

### Coverage (read from the code; the default parity list was not extended, `--extended` adds the cases listed above)
Patch 0003 added the self-test and `hash=` only. `check_attention_nvfp4` still runs:
- depths `{1024, 4096, 32768, 65536, 131072}`, cache capacity `131072 + rows`,
- widths T `{1, 2, 3, 6, 8}`,
- each case for the full cache and for the window ring.

It does **not** run odd depths, T=4,5,7, or depths 262144 to 524288. The plan had asked for these (odd depths such as 1027, 4101, 33003, 262147, T=1..8, depth up to 524288) and they were not done. If the orchestrator wants that coverage it needs a further edit to `kv_nvfp4_parity.cu` (the `depths` and `widths` arrays and `cap`); that edit has not been made, and nothing here claims the partial-chunk behaviour of the staged readers was exercised beyond what those five depths and five widths hit. Whether the five depths and five widths reach partial chunks of the staged readers is not established; the depths are all multiples of 64 and the row offsets come from the test's position table, which this plan did not audit.

Which mode each case should take (by reading `launch_attention_decode`; to be confirmed from the `hash=`-equal runs, not assumed):
- `c` takes the KH=32 kernel (RD=4) only on a `half_kv` launch (more tiles than 64-key block slots and more than 4096 keys). Depths 1024 and 4096 therefore take `b2` under mode `c`. Larger depths may take RD=4 depending on the tile count, so the T values matter. If every case turned out to take `b2`, the `c` runs would not test RD=4; the orchestrator can check this with `ncu` (kernel name `attn_mma_kernel<false,32,32,true,4>` or `<false,16,32,true,4>`) in the same window.

## Bench, per patch
Per mode, three runs each (keep all three):
```
for m in legacy a b2 b3 c d1 d2 d3 x1; do for i in 1 2 3; do
  BASALT_NVFP4_READER=$m $OUT_X1/bin/inkling2_kv_nvfp4_parity --bench > bench-X1-$m-$i.txt
done; done
for i in 1 2 3; do $OUT_BASE/bin/inkling2_kv_nvfp4_parity --bench > bench-base-$i.txt; done
for i in 1 2 3; do $OUT_A/bin/inkling2_kv_nvfp4_parity --bench > bench-A-$i.txt; done   # default a
for i in 1 2 3; do $OUT_B/bin/inkling2_kv_nvfp4_parity --bench > bench-B-$i.txt; done   # default b2
```
`--bench` runs the parity checks first, then the timing, so the parity invariants above apply to bench runs too (check the exit status). Alternate the modes between repetitions if the window allows (legacy, a, b2, c, d1, d2, d3, x1, b3, then again), so thermal state and clocks do not bias one mode.

Bench output format is **unchanged** by 0003 to 0009:
```
kv nvfp4 bench: device=<name> SMs=<n>
kv bench: full cache  nvfp4  <rows> rows: <us> us a window's attention, <GB/s> GB/s of one row's K and V
kv bench: depth <D>   nvfp4  <rows> rows: <us> us the read alone,    <GB/s> GB/s of one row's K and V
kv bench: window ring ...
kv_nvfp4_parity bench: rows=4096 us/call=... GB/s=...
```
Formats `fp16`, `fp8`, `int8`, `nvfp4`; depths 0 (window ring), 8192, 32768, 65536, 131072, 262144; rows 1, 3, 8. The line to read is `kv bench: depth 262144 nvfp4 <rows> rows: ... us the read alone`, and the same at 131072 and 65536; compare against `fp8` at the same depth and rows. Use the median of three runs per mode and report all three. The GB/s figure is derived from `us` and the bytes of K and V of one row, so it is not an independent measurement.

Bench expectation: none of the speed claims have been measured. The plan's arithmetic estimates (not measurements) say the NVFP4 read is about 31% of the roofline and `b2`/`c` could raise it; treat these as hypotheses.

### End-to-end (after kernel results)
`--kv nvfp4` runs of the engine from the plain attrs (`basalt-nvfp4kv-readerC`, with `BASALT_NVFP4_READER=<mode>`; the same with `basalt-nvfp4kv-readerD3` / `-readerX1` for the d modes), using the KLD command in `docs/kv-precision.md`. Because outputs of the eight bit-identical modes should be identical, KLD must equal the legacy NVFP4 run exactly (0.00665 recorded there). `x1` will differ: its KLD is a new measurement and no estimate of it exists. The plain attr contains the same kernels; the `-tests` attr is only needed for the parity binary.

## Which variants are worth GPU time first
Reasons come from the code and patch descriptions, not measurements.
1. **`legacy` and `a`**, in the same `readerC-tests` binary, first. `legacy` anchors every comparison and shows that the A/B/C code did not change the baseline path (its `hash=` and numeric fields must equal `$OUT_BASE`). `a` is cheap to check and isolates the decode change: it has no data-path change, so a parity failure here points at the new `prmt` decode (the self-test line is the quickest test). Its speed gain alone is probably small, since decode ALU is only part of the cost.
2. **`b2`**. It removes the per-thread divergent scale load and the `__shfl_sync` pair, keeps the next chunk's load in flight for a whole iteration, and moves Q to registers. It fits two blocks per SM by the shared-memory count (29824 B static + 18432 B dynamic per block, plus the 1024 B reserved, is under the 51200 B per block that two blocks per SM allow on sm_120) and has no spills (REG 180, STACK 0 in `cuobjdump`). It applies to every NVFP4 launch, so it is the broadest candidate.
3. **`c`**. It differs from `b2` only on `half_kv` launches, where the fp8 reader already picks KH=32 (REG 168, STACK 0, 32896 B per block, three blocks per SM by the shared-memory count). It tests the occupancy hypothesis (a 512-block grid fits about one wave at 3 blocks per SM instead of about 1.5 at 2), which can only be confirmed with `ncu`. Run it after `b2` so the difference between the two isolates the KH=32 form.
4. **`b3`** last, or skipped. It needs 57472 B of shared memory per block, so one block per SM (`__launch_bounds__(128,1)`, REG 182), which cuts the occupancy `b2` gets. It is the least likely to win and is kept for completeness.

5. **`d1`, `d2`, `d3`**, after `b2` and `c`. Reasoning only: d1 and d2 keep the b2 skeleton (2 blocks per SM) and cut instructions and bank conflicts (est.), so the orchestrator can attribute those savings without a residency change. d3 is the only mode meant to change residency, but it reached 4 blocks per SM only for the BM16 class (see the gate result). The profiled workload (8 rows x group 3 = M 24) is BM24, which got 3 blocks per SM, so the 1.5-wave tail is not removed there by design (est.). Run `d3` anyway: its barrier count (3 per chunk against 4) and BM16 launches are the possible gains; its static instruction count per chunk is *higher* than d2's.
6. **`x1`** last, separately. It is the only mode whose numbers are an error measurement as much as a timing, and it reaches 4 blocks per SM in all three classes (127/127/128 regs).

## Resource gate result (plan item 14, d3)
Gate: at most 128 registers, 0 spills, at most 24,576 B of shared memory per block (4 blocks per SM). Result from `ptxas`/`cuobjdump` on the host build, nothing run on a GPU: BM16 passes (127 regs). BM24 and BM32 **fail** at 128 registers (spills of 136 B and 212 B at the cap, 64 B and 176 B with the PV loop not unrolled), so they take the documented fallback `__maxnreg__(168)` with 0 spills and 3 blocks per SM (510 block slots on 170 SMs against 512 blocks, a small tail remains). Full table: `docs/nvfp4-reader-d-resources.md`. If the GPU window shows d3 slower than d2 on the profiled launch, this is the first suspect, together with the higher static instruction count per chunk.

## ncu recipe per mode (two passes; to be run by the orchestrator, never run here)
Kernel names: `attn_mma_kernel` for `legacy a b2 b3 c`; `attn_nvfp4_d_kernel` for `d1 d2 d3 x1` (template arguments `<BM,VER>`: `d1`=`<16|32,1>`, `d2`=`<16|32,2>`, `d3`=`<16|24|32,3>`, `x1`=`<16|24|32,4>`). The bench ends with nvfp4, depth 262144, 8 rows, so the last matching launches are the target (as in `results/2026-11-27-ncu/t-b2.csv`). Pass 1 counts the matching launches; pass 2 profiles the 4th from last (b2 reference: 2033 launches, profiled ordinal 2029, 233,843,136 executed instructions, 1.51 waves, 16.7% theoretical occupancy, 32.5% DRAM throughput). For d modes the launch count differs from 2033 and is read from pass 1. Set `OUT` to the `-tests` output that contains the mode (`$OUT_X1` for all).
```
NCU=/nix/store/06y381q4rmrzsabv41h1f1ryx79z7g6x-cuda13.4-nsight_compute-2026.3.1.2/bin/ncu
OUT=$OUT_X1
M=d3                  # one of: b2 c d1 d2 d3 x1
case $M in b2|c|legacy|a|b3) REGEX=attn_mma_kernel ;; *) REGEX=attn_nvfp4_d_kernel ;; esac
BASALT_NVFP4_READER=$M $NCU --kernel-name regex:$REGEX --metrics gpu__time_duration.sum --csv \
  $OUT/bin/inkling2_kv_nvfp4_parity --bench > t-$M.csv
N=$(grep -c '^"[0-9]*","' t-$M.csv)            # matching launches
BASALT_NVFP4_READER=$M $NCU --kernel-name regex:$REGEX --launch-skip $((N-4)) --launch-count 1 --set full \
  --metrics smsp__inst_executed.sum,dram__bytes_read.sum,l1tex__data_bank_conflicts_pipe_lsu_mem_shared_op_st.sum,l1tex__data_bank_conflicts_pipe_lsu_mem_shared_op_ld.sum,launch__occupancy_limit_registers,launch__occupancy_limit_shared_mem \
  $OUT/bin/inkling2_kv_nvfp4_parity --bench > ncu-$M.txt
```
The same four modes with the variable spelled out (each is the block above with `M` set; the `bash -n` syntax check of this recipe passed on the mac, nothing executed):
```
M=d1 REGEX=attn_nvfp4_d_kernel   # expect <16,1> or <32,1>
M=d2 REGEX=attn_nvfp4_d_kernel   # expect <16,2> or <32,2>
M=d3 REGEX=attn_nvfp4_d_kernel   # expect <24,3> on the profiled 8-row x 3 launch
M=x1 REGEX=attn_nvfp4_d_kernel   # expect <24,4> on the profiled launch
```
Checks on the chosen row: grid `(1, 8, 64)` and duration above 250 us (the same launch class as b2). Record `Executed Instructions`, `Waves Per SM`, `Theoretical Occupancy`, `Achieved Occupancy` and DRAM throughput against b2 (233,843,136; 1.51 waves; 16.7%; 32.5%), plus the bank-conflict counters (b2 had 43% shared-memory bank conflicts; the `bank_model.py` model predicts d1 conflict-free for decode stores, ring reads and score reads, est.). Targets (est., from `plan.md`, none measured): d1 about 470 to 540 us, d2 about 440 to 510 us, d3 about 280 to 380 us if the tail were gone (it is not for BM24, so expect the high end or worse), x1 about 240 to 320 us. `launch__occupancy_limit_registers` should read 2 for d1/d2 and 3 for d3 BM24 / BM32 and 4 for BM16 and for every x1 class.

## Resource lines recorded at build time (not GPU results)
From `cuobjdump --dump-resource-usage` in the host builds (recorded in the commit messages): A, `attn_mma_kernel<false,32,64,true,0>` and `<...,1>`: REG 143, STACK 0, SHARED 38528. B, RD2: BM32 REG 180, SHARED 29824 + 18432 dynamic; BM16 REG 132, SHARED 24128; RD3 BM32 REG 182, BM16 REG 128; no spills. C, RD4: BM32 REG 168, SHARED 19072 + 13824 dynamic; BM16 REG 96, SHARED 14400; no spills. D1/D2 `attn_nvfp4_d_kernel<16|32,1|2>`: REG 173 / 198, SHARED 22848 / 27264 + 20480 dynamic. D3 `<16,3>` REG 127, `<24,3>` and `<32,3>` REG 168 (fallback), SHARED 1024 + dynamic 19,776 / 21,984 / 24,192 B. X1 `<16|24|32,4>` REG 127 / 127 / 128. All 0 spills, STACK 0. Details and arithmetic: `docs/nvfp4-reader-d-resources.md`; raw records `results/2026-11-27-nvfp4-reader-d-static/{d1,d2,d3,x1}.txt`.

## Build and CPU-test status
Host `esnixi` (`celes@192.168.133.3`), `nice -n 19 ionice -c3`, `--builders ""`, `--max-jobs 1 --cores 4`. `-tests` attrs run `ctest -L cpu` inside the build (the same exclusions as `docs/build-log.md`: `platform_cpu_test` and `model_layering`).

| Attr | Store path | Build | ctest -L cpu |
|---|---|---|---|
| `basalt-nvfp4kv` | `/nix/store/id4vdd28ca6q6myzg524av1c65528rc6-basalt-inkling2-nvfp4kv-0.5.7` | built | n/a |
| `basalt-nvfp4kv-tests` | `/nix/store/9pnwn32avyhx466nadbm2b13k5ms8b2x-basalt-inkling2-nvfp4kv-tests-0.5.7` | built | 100% of 93, 1 skipped |
| `basalt-nvfp4kv-readerA` | `/nix/store/3l2pmf944f16aa4zsmng09n3md2pn7wy-basalt-inkling2-nvfp4kv-readerA-0.5.7` | built | n/a |
| `basalt-nvfp4kv-readerA-tests` | `/nix/store/ys6a7ml9jhsbaix8gln6san6nbb9zc38-basalt-inkling2-nvfp4kv-readerA-tests-0.5.7` | built | 100% of 93 |
| `basalt-nvfp4kv-readerB` | `/nix/store/kwwisfp2f01mabak438irxbmna8ir32p-basalt-inkling2-nvfp4kv-readerB-0.5.7` | built (517 s) | n/a |
| `basalt-nvfp4kv-readerB-tests` | `/nix/store/r950ppr1hfj50av3cmlyxvy9m6q8bv1q-basalt-inkling2-nvfp4kv-readerB-tests-0.5.7` | built | 100% of 93 |
| `basalt-nvfp4kv-readerC` | `/nix/store/zb800km1idhhid14rxl8xp4n4fcb4331-basalt-inkling2-nvfp4kv-readerC-0.5.7` | built (521 s) | n/a |
| `basalt-nvfp4kv-readerC-tests` | `/nix/store/sx0yiz4y5crbr4yaaknhsla9wlbny8zv-basalt-inkling2-nvfp4kv-readerC-tests-0.5.7` | built | 100% of 93 |
| `basalt-nvfp4kv-readerD1` | `/nix/store/l7p41c1m1y7v4a0kky4hnqazkl3a4hij-basalt-inkling2-nvfp4kv-readerD1-0.5.7` | built | n/a |
| `basalt-nvfp4kv-readerD1-tests` | `/nix/store/g01mj9zx580gz6liwhdgabvis313fvsm-basalt-inkling2-nvfp4kv-readerD1-tests-0.5.7` | built | 100% of 93, 1 skipped |
| `basalt-nvfp4kv-readerD2` | `/nix/store/l17v2lybxlyd3i0qgfzcvhy33n5xj62b-basalt-inkling2-nvfp4kv-readerD2-0.5.7` | built | n/a |
| `basalt-nvfp4kv-readerD2-tests` | `/nix/store/1xl1b8x5qh3kb35ag6cm0avk7iyj7nky-basalt-inkling2-nvfp4kv-readerD2-tests-0.5.7` | built | 100% of 93, 1 skipped |
| `basalt-nvfp4kv-readerD3` | `/nix/store/iwdd6bkqvlxp4r43qyqri91mirvm2ybh-basalt-inkling2-nvfp4kv-readerD3-0.5.7` | built | n/a |
| `basalt-nvfp4kv-readerD3-tests` | `/nix/store/5z7gyljpxd64whcpdcjbs15smyjxarfh-basalt-inkling2-nvfp4kv-readerD3-tests-0.5.7` | built | 100% of 93, 1 skipped |
| `basalt-nvfp4kv-readerX1` | `/nix/store/6rznyi4in7y57m213mky6vvqxp4i7f9k-basalt-inkling2-nvfp4kv-readerX1-0.5.7` | built | n/a |
| `basalt-nvfp4kv-readerX1-tests` | `/nix/store/xrxihmmflm7z7f34vxh29aq25ni1fb6n-basalt-inkling2-nvfp4kv-readerX1-tests-0.5.7` | built | 100% of 93, 1 skipped |
| `basalt-tests` (pristine pin) | `/nix/store/mnjy1kk1dwm0kidhllpjv3xvxmr9vrpp-basalt-inkling2-tests-0.5.7` | built | 100% of 93, 1 skipped |

`inkling2_kv_nvfp4_parity` exists in the `bin/` of each of the `-tests` outputs above (store paths as recorded by the authoring builds; a rebuild on another machine may differ) (checked with `ls`, not run). It is not in the pristine pin's `basalt-tests`.
