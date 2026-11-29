# `--kv kivi5` for Inkling 2 Mini: per-channel 5-bit keys in sealed 128-token groups, NVFP4 values

**Nothing here has run on a GPU.** Patches 0016 to 0022 were compiled on the host (`celes@192.168.133.3`, scratch snapshots under `/tmp`) and checked with `ctest -L cpu` only. The parity binary is built and was never run. Tags: **verified** = read from a file in this repository or from a build log; **estimate** = arithmetic, not measured; **hypothesis** = a prediction the GPU window must confirm. GPU steps: `kv-kivi-run-plan.md`.

## Purpose and the offline result

`nvfp4-review-brief.md` argues that the 0.9% K NMSE of the shipped NVFP4 K writer is a property of E2M1, not of the 10 KiB per position budget. `kv-format-sweep.md` (section 1, offline CPU proxy on one 32K dump, source `results/2026-11-28-kv-sweep/report.md`) ranks `g128b5a/i4s16e|r0` first: KIVI-style per-channel 5-bit asymmetric keys over 128-token groups, 9,984 B/position, a fixed open buffer. Its medians there: rel err 3.798e-02 (0.55x legacy, 2.08x fp8), KL 2.503e-03 (0.065x legacy, 0.95x fp8, 0.95x k8v4), against legacy NVFP4 rel 6.949e-02 and KL 3.841e-02. These are proxy numbers over keys and values with one attention model. They do not establish that the format passes any model-level gate (`kv-format-sweep.md` section 9).

`--kv kivi5` is that K format with the V side of the shipped NVFP4 row (f6 scale rule, no rotation) instead of V int4, so V NMSE stays at the NVFP4 value (8.70e-03 against 1.058e-02 for int4, same report). The int4 variant is `--kv kivi5i4`. Cost: 10,496 B/position instead of 9,984.

## Design decisions (from the plan, as implemented)

1. **Read rule, a function of position only.** A query at position `p` reads key `j` as its 5-bit code iff `floor(j/128) < floor(p/128)`. Otherwise (same group, always `j <= p`) it reads the fp16 open-buffer row. This is `open_start(p) = (p//128)*128` of `GroupQ` in `kv_sweep_quant.py`, so the kernels reproduce the offline measurement. Every row's result is independent of window width, chunking and batch neighbours, which is what the batch-invariance check needs (depths 127/128/129, T=1..8). A rule based on "committed groups at window start" would make row `p` differ between T=1 and T=8 across a boundary.
2. **Seal rule, and a deviation from the brief.** Group `g` is sealed right after the window or chunk whose rows contain position `128g+127` has been written: groups `[pos0/128, (pos0+rows)/128)`, quantized from the open rows (positions `< pos0` from the ring, `>= pos0` from this call's rows). The sealed bytes are a pure function of the open rows, so rollback needs no undo: a rejected draft row is rewritten by the next window and the group is re-sealed whenever its last row is rewritten. **Deviation:** the brief said to seal only committed rows. A speculative window that crosses a boundary seals provisionally, because its own later rows must read the sealed group (decision 1). The argument that this is safe: a query at `p >= 128(g+1)` exists only in a window whose prepare has just written row `128g+127`, so no query reads a sealed group computed from rows that were later replaced and not rewritten. After commit the sealed bytes equal a clean run's bytes, and `save_cells`/checkpoints never export a group unless all its rows are committed (`floor(n/128)` groups). The parity binary has a rollback check across 127/128 for this (built, not run).
3. **No device counters.** All state derives from `pos[]`, so seal and reader are CUDA-graph capturable and batch segments need no bookkeeping.
4. **Sealed key row, 80 B per head, bit-plane layout.** Bytes `[0,64)`: two low nibbles per byte (channel `2i` low, `2i+1` high, as the NVFP4 row). Bytes `[64,80)`: the 5th bit of channel `c` is bit `c%8` of byte `64 + c/8`. The unpack is a nibble extract plus a bit test and rows stay 16 B aligned. The packed 8-codes-in-5-bytes layout was rejected because it breaks alignment and vector loads.
5. **Group metadata.** Per (group, kv head): 128 channels x `half2{scale, offset}` = 512 B, in a third elastic array per full visit at byte `g*4096 + head*512 + c*4`. As an elastic array its cell is 32 B per position (`4096/128`), so P backed positions cover exactly `floor(P/128)` groups, which is when a group is first needed. `ensure/growth/trim/backed` stay unchanged with `elastic_cell_bytes(i)` indexed `i % 3`.
6. **Quantizer (bitwise CPU = GPU, by construction; never compared on a GPU).** Per channel over the 128 tokens of a group: `lo = fp16_floor(min)` (largest fp16 `<= min`), `s = max(fp16_ceil((max - lo)/31), 2^-24)` (smallest fp16 `>= v`; `max - lo` in fp32, division rounded to nearest), `code = clamp(rint((x - lo)/s), 0, 31)` with `x` the fp16 open value widened to fp32, correctly rounded division, `rint` ties to even. Dequant: `h = half_round(s*code + lo)` as one rounding (`__hfma2`; the CPU reference computes it exactly and rounds to half). This matches `int_blocks(..., asym, "h")` of `kv_sweep_quant.py` except for the final fp16 rounding of the dequantized value (at most 4.9e-4 relative, far below the 5-bit step). The generator `tools/nvfp4-accuracy/gen_kivi_golden.py` asserts that its codes and fp32 sums equal `int_blocks`.
7. **Open buffer.** Per slot and full visit: `[256][8][128]` fp16 = 512 KiB, row slot `p & 255`, fixed (not elastic), zero-filled. That is 4 MiB per slot over 8 visits, twice the brief's 2 MiB: the second half holds the next group so a speculative window (up to 16 rows) crossing a boundary never overwrites the group it still reads. Counted in `visit_cache_bytes` and `session_bytes`.
8. **Prompt path.** `kPromptChunk = 4096`. `attn_prepare` writes the chunk's fp16 keys to a K staging buffer `[4096][8][128]` fp16 (8 MiB per card, counted in `shared_bytes`), with no ring rows (`kivi_ring_from = INT_MAX`). `kivi_seal` reads rows `< pos0` from the ring and rows `>= pos0` from staging, then `kivi_ring_flush` copies the staged rows `>= 128*floor(end/128)` into the ring. This order was fixed in patch 0018: patch 0017 wrote the ring first, and a chunk that completes the group of its first position and ends two groups later reused ring slots before the seal read them (reachable when a prompt continues at an unaligned position). Prompt attention reads keys by decision 1.
9. **Value side.** `--kv kivi5` values are the unrotated 80 B NVFP4 row. The scale rule defaults to f6 (`BASALT_NVFP4_WRITER` unset gives f6; if set, its scale rule is honored and rotation bits are ignored). `kivi_writer_code()` in `kv_format.hpp` does this; `kv_writer_code()` (legacy+r128) is unchanged.
10. **Variants (patch 0020, may be dropped as a whole; nothing in 0016..0019 depends on it).** `--kv kivi5i4`: same K, V int4 symmetric per 16 with E4M3 scale (72 B row: 64 B nibbles + 8 B scales; scale = smallest E4M3 `>= amax/7`, code `rint(x/s)` clamped to +-7), 9,984 B/position. `--kv k5v4`: K `i5s16e` per row, 88 B (80 B bit-plane codes of `q+15` + 8 E4M3 scales, smallest E4M3 `>= amax/15`), rotated r128 as the offline `|r128`, V NVFP4 f6, no groups and no open buffer, 10,752 B/position.
11. **Format ids** for saved cells (`ConversationKv.format`): 7 `kivi5`, 8 `kivi5i4`, 9 `k5v4`.
12. **Capacity.** See the section below. No capacity was measured.

## Prompt parity failure at pos0=127 and its fix (patch 0022)
**Measured on the GPU (2026-11-29, `results/2026-11-29-kivi5/parity-kivi.txt`, build `basalt-kivi-tests` of patches 0016 to 0021):** every check passed except one prompt case per format: `kv kivi5 prompt parity: pos0=127 rows=160 ... max_abs/max_ref=2.422e-01` and `kivi5i4` 2.345e-01 (gate 4e-3), with `seal_bytes_differ=0`. Sealed bytes, decode, rollback, save/restore, resume and graph replay were fine; `k5v4` (no ring) passed.
**Cause (read from code, not yet re-measured on a GPU).** `PromptRunner::chunk` called `kivi_ring_flush` before `attention_prompt`. The flush copies the chunk's rows at positions `>= 128 * floor((pos0 + rows) / 128)` into the 256-slot ring at slot `p & 255`. The attention reads a row's open-group keys below `pos0` from the ring (`unpack_kivi_tile`: `key >= pos0` from staging, else slot `key & 255`). When the chunk spans two group ends, the flushed positions share slots with the first group's rows below `pos0`: pos0=127, rows=160 ends at 287, flush from 256 writes slots 0..30 and overwrites positions 0..30, which row 127 (the only row of group 0 in the chunk) reads. Patch 0017's order (ring first) had the same hazard for the seal; 0018 moved the flush after `kivi_seal` but not after the attention. Only the chunk's first group is affected, and only its rows below `pos0`: one to 127 rows of a chunk, the rest read sealed groups. At pos0=127 that is 31 of 128 keys of one row, hence 0.24 of max. The same pattern at pos0=1023 corrupts 31 of 1024 keys of one row, a smaller error that the 4e-3 gate may or may not have caught (the log passed it); deeper starts shrink further. The parity test ran flush then attention too, so it reproduced the engine order.
**Fix.** `prompt.cpp` calls `kivi_ring_flush` after `attention_prompt` (the seal still runs first, before the attention; the attention reads staging for `key >= pos0`, so it does not need the new ring rows). `check_kivi_prompt` in `kv_nvfp4_parity.cu` uses the same order. Decode, the seal and the ring layout are untouched, so no saved byte changes.
**Test extension (patch 0022, not run on a GPU).** `check_kivi_prompt` now runs single chunks of 160 rows at pos0 = 127, 128, 129, 1, 63, 255, 1000, 1023, 4095, 4096, 32768, 131072, and five multi-chunk sequences (start 0: 100,157,129,1,213; start 127: 33,200,129,258; start 63: 300,77,1,255,127; start 1000: 1,130,257,129; start 4095: 2,129,383), each chunk run as the engine does (seal, attention, flush, ring carried to the next chunk). Output rows are compared with the CPU reference on sampled rows (first and last row of each chunk among them) and with a whole-prompt one-call run from the same start (`chunked_vs_whole`); the seal bytes of both runs are compared with the host. Gate 4e-3 of max for the CPU reference and for chunked-vs-whole (a proposal; the whole-vs-chunked difference is expected to be fp rounding only, not measured). Lines: `kv kivi5 prompt chunked parity: pos0=... chunks=... chunked_vs_whole=...`.
**Severity in the engine (read from `prompt.cpp` and `session.cpp`).** A read of more than 16 tokens (`kChunkRead`; 64 with spill) takes `PromptRunner::read`, which splits `n` rows into `ceil(n / chunk)` chunks of equal size `ceil(n / chunks)` (`chunk` = 4096, 8192 for a wide read). So for a prompt above 4096 tokens the chunk size is generally not a multiple of 128 and every chunk after the first starts mid-group (n=5000: 2 chunks of 2500, the second at pos 2500, 2500 mod 128 = 68). Any chunk of 129 or more rows that starts mid-group spans two group ends and hit the bug: its first row(s) of the first group attended with up to 127 wrong keys, and wrong outputs of the first group's rows feed every later layer's hidden state for those positions, which are then stored in the cache of other layers. Reads that start mid-group also come from a conversation's later turns and a prefix-cache or checkpoint resume at an arbitrary position (`prefill_chunk` with `r.pos > 0`); a read of at most 16 tokens runs as decode windows (ring written first, not affected). A read that starts group-aligned and whose chunk sizes are multiples of 128 (single-chunk prompts from 0 up to 4096 tokens, 128-aligned resumes) was not affected. Effect with 0016 to 0021: wrong attention outputs (not a crash) for one chunk-start group per chunk boundary, a quality error that grows with how early in the context it sits. Any kivi5, kivi5i4 or KLD result produced before 0022 with a prompt over 4096 tokens or a mid-group resume is suspect. No such result exists yet (nothing in this series ran end to end before the 2026-11-29 parity run).

## Byte layouts

| | Sealed K, per head and position | Group metadata | V row | B/position (8 visits x 8 heads) |
|---|---|---|---|---:|
| `kivi5` | 80 B (64 B nibbles + 16 B bit-plane) | 4 B amortized (512 B per group and head) | 80 B NVFP4 f6 (64 B codes + 8 B scales + 8 B pad) | 10,496 |
| `kivi5i4` | as `kivi5` | as `kivi5` | 72 B int4 | 9,984 |
| `k5v4` | 88 B | none | 80 B | 10,752 |
| nvfp4 (reference) | 80 B | none | 80 B | 10,240 |

Fixed costs of `kivi5` and `kivi5i4`: open ring 524,288 B per full visit and slot (4 MiB per slot) and the 8 MiB staging buffer per card. The sealed K array, V array and metadata array are three elastic arrays per full visit. Constants and helpers (`kKiviGroup`, `kKiviKRowBytes`, `kivi_visit_bytes`, `kivi_saved_*`, ...) are in `kv_format.hpp` and are asserted by `inkling2_kv_kivi_ref_test`.

## Reader, seal and graph notes

- `kivi_seal_kernel`: one block per (group, head, segment), 128 threads = channels. Pass 1 min/max over 128 tokens, pass 2 codes, the 5th bits with `__ballot_sync` and the nibble pairing with `__shfl_down_sync`. Launched after `decode_prepare`/`attn_prepare` with an ordinary launch (not PDL). Grid `(ceil(max_seg_rows/128), 8, nseg)`.
- `attn_kivi_kernel<BM, MODE>` (BM 16 or 32; MODE 0 kivi5, 1 kivi5i4, 2 k5v4) is cloned from the k8v4 reader: 64-key chunks, `cp.async` ring of two stages (K slot 5,120 B + metadata slot 512 B + V slot 5,120 B per stage, 21,504 B for MODE 0). A 64-key chunk starts 64-aligned, so it lies in one group. The sealed K slot and metadata are fetched only when some row of the tile reads the chunk sealed. Open chunks are read as `uint4` loads straight from the ring into shared memory. A chunk with both kinds of rows runs QK twice and each row keeps the score of its kind, so each key enters the online softmax once. Split partition, sink, bias, gate and combine are unchanged.
- Decode kernels carry `__maxnreg__(200)` like k8v4.
- `attn_prompt_kernel<KvKind::Kivi>` runs every tile through the near loop: the multi-stage far pipeline is compiled out because a tile's kind depends on the block's rows. It is expected to be slower than the other formats' far path (**hypothesis**, not measured). `KiviI4` shares the Kivi tile code; `K5v4` uses the generic raw-tile path.
- Everything is a function of `pos[]`, so `attention_window` is graph-capturable; the parity binary captures and replays it twice (built, not run). `launch_attention_decode` throws for kivi with int8; `attention_prompt` throws for kivi with a window, another format flag or missing `k_stage`/`k_open`/`k_meta`. Sliding-window rings stay FP8, as under nvfp4. `mn.kv_k` is nulled for kivi full visits (no L2 read-ahead), like k8v4.
- `--kv kivi5`, `kivi5i4` and `k5v4` are accepted in `adapter.cpp`; the adapter has no `--kv` help text to extend.

## What Basalt's checkpoint and parking mechanism does for KV, and the adaptation

Today (read from `session.cpp` at the pin): full-visit cells are saved and restored by position (`save_cells`/`restore_cells`, `cell_format()`), window rings and convolution rings are covered by the `running_state` regions, and a rollback is "positions are overwritten". Nothing undoes a rejected row.

For kivi5 (format 7), per full visit: the K and V cells of `n` positions (the open group's key cells are meaningless), `k_scale` = the metadata of the `floor(n/128)` sealed groups, `v_scale` = the open rows of positions `[128*floor(n/128), n)` as one contiguous ring run. `restore_cells` checks `cells == n` and the exact sizes. `running_state` gains one region per full visit (kivi5 and kivi5i4): the 128 ring slots of the open group of `pos` (`kivi_checkpoint_open_offset/bytes`, 256 KiB per visit, 2 MiB per checkpoint at 8 visits, a fixed size so `running_bytes()` stays the checkpoint size). Capture is valid because the ring rows `[128*floor(pos/128), pos)` are intact while the session is at most 16 rows (`kWindowRows`) past `pos` (the next group's rows go to the other half). Capture time is not the only time that matters: a checkpoint is mounted later (request_restore.cpp `checkpoint_mount`, also for a parked image resumed at an earlier checkpoint), and by then the session can be two or more groups past `pos`, so the ring holds other tokens' keys in those slots. The region puts the open rows back at mount, and the request rewrites cells from `pos` on as before. Live reuse (`resume` = the live conversation's own length) needs nothing: the session is at `resume`. The alternative, clamping `resume` down to a multiple of 128, does not work: the convolution and window rings of a checkpoint belong to its exact position. Rollback stays "overwrite" (decision 2). Covered by `kv_kivi_ref_test` (ring model, resume past two groups) and the parity binary's `check_kivi_resume_earlier` (built, not run).

## Capacity (estimate)

Formula: positions = pool bytes / bytes per position over the eight full visits, less the per-slot open rings and the staging buffer. Measured references (**verified**, `results/2026-11-28-k8v4/cap1m-*.txt`, 10,248 MiB pool at `--max-context 1048576`): fp8 524,288, k8v4 616,038, nvfp4 747,110 positions. **Estimate** for kivi5: position bytes grow from 10,240 to 10,496 (+2.5%), so about `747,110 x 10,240 / 10,496` = 728,900 positions if the drafter part scales the same way; the fixed 4 MiB per slot and 8 MiB staging reduce it slightly. The same figure is in `kldmatrix.py` `POOL`, marked estimate. For kivi5i4 (9,984 B) the same arithmetic gives more than nvfp4, for k5v4 (10,752 B) fewer, both unmeasured. The `KV pool` line of the engine is the measurement (`kv-kivi-run-plan.md` part 4).

## Tests and what each proves

All built by `.#basalt-kivi-tests`; the cpu tests run in the build.

| Test | Runs | Proves |
|---|---|---|
| `inkling2_kv_kivi_ref_test` (`kv_kivi_ref_test.cpp`, goldens `kv_kivi_golden.inc`, `kv_kivi_variants_golden.inc` from `tools/nvfp4-accuracy/gen_kivi_golden.py` and `gen_kivi_variants_golden.py`) | cpu, in the build (passed) | The host reference: fp16 floor/ceil/rne against numpy; quantizer codes, packed rows, metadata and dequantized values against goldens that the generator asserts equal `kv_sweep_quant.int_blocks`; pack/unpack round trip; byte accounting (80, 4 amortized, 10,496 / 9,984 / 10,752); `open_start` at 127/128/129; sizing helpers and saved-cell ranges; int4 and i5 variants incl. E4M3 ceil codes. It does not exercise any CUDA code. |
| `inkling2_kv_nvfp4_ref_test` and the other 93 existing cpu tests | cpu, in the build (passed) | The patches did not break the existing host code. |
| `inkling2_kv_nvfp4_parity --kivi` | **not run** | Would check on the GPU: key and value store bytes vs the host reference, seal bytes (3 cases), decode vs CPU at depths 127,128,129,1023,4096,32768,131072 x T=1..8 (invariance, padded bound, two batch segments; gates max_abs < 0.002, max_rel < 0.05, proposals), prompt vs CPU (4e-3 of max), rollback across 127/128, save/restore round trip, graph replay, kivi5i4 and k5v4 passes, bench lines. |

## Build evidence

Remote `nix build .#basalt-kivi-tests` on `celes@192.168.133.3` (scratch snapshots under `/tmp/kivi-build-*`, `nice -n 19 ionice -c3`, `--builders ""`), from the FEAT findings:

| Patch | ctest -L cpu | New kernels compiled (sm_120a) |
|---|---|---|
| 0016 | 95/95 (k8v4 baseline 94) | none |
| 0017 | 95/95 | `kivi_seal_kernel`, writers in `ops.cu`/`glue.cu` |
| 0018, 0019 | 95/95 | `attn_kivi_kernel<16/32>`, `attn_prompt_kernel<Kivi>`, `kivi_ring_flush_kernel`, parity code |
| 0020 | 95/95 | MODE 1 and 2 instances, `KiviI4`, `K5v4` |
| 0021 | 95/95 | none (host code and parity code only) |
| 0022 | 95/95 | none (host code and parity code only; the parity `.cu` recompiled) |

Registers and local memory (source: `cuobjdump --dump-resource-usage` on the built `inkling2_kv_nvfp4_parity`; the build log has no `ptxas -v`). LOCAL 0 means no local-memory spill in each listed kernel.

| Kernel | REG | STACK | LOCAL | SHARED (static) |
|---|---:|---:|---:|---:|
| `kivi_seal_kernel` | 30 | 0 | 0 | |
| `kivi_ring_flush_kernel` | 12 | | 0 | |
| `attn_prepare_kernel` | 58 | 8 | 0 | |
| `prepare_kernel` | 62 | 8 | 0 | |
| `attn_kivi_kernel<16>` (kivi5, 0018 build) | 192 | 0 | 0 | 22,848 |
| `attn_kivi_kernel<32>` (kivi5, 0018 build) | 191 | 0 | 0 | 27,264 |
| `attn_kivi_kernel<16,1>` / `<32,1>` (kivi5i4) | 190 / 191 | 0 | 0 | 22,848 / 27,264 |
| `attn_kivi_kernel<16,2>` / `<32,2>` (k5v4) | 183 / 198 | 0 | 0 | 22,848 / 27,264 |
| `attn_prompt_kernel<Kivi>` | 168 | 8 | 0 | 1,024 + dynamic |
| `attn_prompt_kernel<KiviI4>` / `<K5v4>` | 168 / 167 | 0 | 0 | |
| k8v4 reader for comparison | 180 and 199 | | 0 | |

`git apply --index` of patches 0001..0006 and 0010..0021 in order on a pristine copy of `6035661e`: ok (0001..0006, 0010..0021). Two golden generators ran on the Mac in a numpy venv; the cpu test also passed on the Mac with clang++ at `-O1` and `-O3 -ffp-contract=fast`.

## Not verified

- Every GPU behavior: the seal, writers and readers (hfma2, ballot and shuffle code, 8 B `cp.async` paths for 72/88 B rows, int4 and i5 decode) have never executed. Bit equality of the seal with `kv_kivi_ref.hpp` is untested.
- Parity gates, batch invariance, graph replay, rollback and save/restore on a device: only built.
- All speed numbers (decode, prompt, bench, the far-pipeline loss in the prompt reader), all capacity numbers for kivi formats, the effect of the disabled mix-norm read-ahead, register pressure effect on occupancy.
- Model quality: wikitext KLD, exact KLD, the quality profile. The offline KL of the format is a proxy (section 1 of `kv-format-sweep.md`).
- No `kivi5i4` sealed-key recheck apart from the shared kivi5 checks; no `k5v4` rollback or graph check (no group state; its MODE-2 K decode is not in the graph check).
- Host memory of the parity fixture (about 1.2 GB at depth 131072) and its CPU reference time (tens of seconds) are estimates.

## First GPU result, 2026-11-29 (`results/2026-11-29-kivi5/`)
Build `basalt-kivi-tests` (`/nix/store/chkzlhf2...`), official pack.

**Parity: FAIL in one case.** `inkling2_kv_nvfp4_parity --kivi --extended`: value and writer rows, seal (groups differing from host 0), decode parity at every depth and T=1..8, rollback across a group boundary, save/restore, resume-earlier and graph replay all pass. Prompt attention for a chunk starting mid-group fails: `pos0=127 rows=160 max_abs/max_ref=0.242` (kivi5) and 0.235 (kivi5i4), gate 4e-3, with `seal_bytes_differ=0`. k5v4 passes everything. Because parity failed, the `--bench` mode did not run (no kernel timing), and the exact-KLD matrix and full2 were skipped. A fix is in progress (workflow kivi5-prompt-parity-fix).

The measurements below ran anyway. Their prompts start at position 0, so they may not hit the failing case; treat them as provisional until the fix lands and they are repeated.

| | fp8 | kivi5 (K g128b5a, V f6) | kivi5i4 (V int4) | k5v4 |
|---|---:|---:|---:|---:|
| positions at `--max-context 1048576` | 524,288 (10,248 MiB) | 704,512 (9,816 MiB) | 728,056 (9,806 MiB) | 688,120 (9,744 MiB) |
| wikitext KLD mean | 0.00431 | **0.00485** | 0.00512 | 0.00514 |
| wikitext top-1 | 97.05% | 96.92% | 97.06% | 96.96% |
| verify ms/window 32K / 131K / 262K (random prompt) | 9.42 / 9.37 / 13.72 | **8.70 / 8.41 / 11.54** | | |
| fixtures conv / struct / prose tok/s | | 304 / 728 / 274 | | |
| prefill 16K / 64K / 128K tok/s | | 20,532 / 15,913 / 10,772 | | |

For reference, k8v4 was 0.00505 wikitext KLD at 616,038 positions and NVFP4 0.00665 at 747,110. kivi5 has the lowest wikitext KLD of any compressed format so far, at 34% more positions than fp8, and its decode window is 16% faster than fp8 at 262K. The pools are about 4% smaller than the 10,248 MiB of the other formats (open buffers and group metadata are counted outside the pool); not yet explained in detail.
