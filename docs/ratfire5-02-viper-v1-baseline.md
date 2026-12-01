# RATFIRE Viper V1 baseline: where d1 spends its time (ncu, idle RTX 5090)

Date 2026-11-30. Engine test binary `result-xtt-tests/bin/inkling2_kv_nvfp4_parity --bench` (d1 = `attn_nvfp4_d_kernel<16,1>`; `<32,1>` at 8 rows),
Nsight Compute 2026.3.1.2, `--set full`, one launch each, production stopped during the runs and restarted. Reports:
`results/ratfire5/d{131k_r1,262k_r1,262k_r8}.ncu-repz`; launch times of every d1 launch in the bench: `v1-d1-launch-times.csv`;
the bench lines: `v1-kv-bench-baseline.txt`. The three runs are single launches, cache flushed by ncu: expect 5-15% difference from the bench.

| case | duration | DRAM throughput | issue slots busy | achieved / theoretical occupancy | regs |
|---|---|---|---|---|---|
| 131,072 keys, 1 row | 182.8 us | 63.5% of peak, 1.12 TB/s | 19.4% | 12.7% / 16.7% | 173 |
| 262,144 keys, 1 row | 326.5 us | (not extracted) | 25.6% (smsp active) | 15.2% / 16.7% | 173 |
| 262,144 keys, 8 rows (BM=32) | 402.7 us | 53.0%, 0.94 TB/s | 24.4% | 13.6% / 16.7% | 198 |

Grid (1, 8, 64) x 128 threads, 2 CTAs an SM (registers and shared memory each allow exactly 2).

## What the numbers say
1. Bytes: at 131k keys the payload (K+V, 80 B rows, 8 KV heads) is 167.8 MB; DRAM moved 204.7 MB (1.12 TB/s x 182.8 us), 1.22x the
   payload, which is the 96/80 of three 32 B sectors per 80 B row. Only 72 B of each row is numerics (75% of the sectors fetched).
   ncu reports 20.3 of 32 bytes used per sector on global loads (21.7 at 8 rows). L2 hit rate 38%.
2. The reader is not DRAM-saturated and not issue-bound: DRAM 53-64% of peak, issue slots 19-27%, tensor pipe far from busy.
   Warp stalls per issued instruction (131k, 1 row): barrier 1.97, wait 1.54, long scoreboard 1.06, short scoreboard 0.67,
   math-pipe throttle 0.55. At 8 rows math-pipe throttle rises to 1.17 and barrier falls to 0.23.
3. Memory-level parallelism is small: 8 resident warps an SM, one prefetched chunk (10 KB of K+V) per CTA, and each chunk is
   decode -> QK -> softmax -> decode -> PV between two barriers. Other readers in the same bench reach more of the card on
   the same shape of problem: fp16 full-cache reaches 1.55 TB/s of nominal bytes at 262k, fp8 1.55 TB/s, nvfp4 d1 1.11.
   So 1.5+ TB/s is attainable for this access pattern; d1 gets 63% of peak.

## Consequence for the layout hypothesis
- Compact layout alone removes at most 25% of the DRAM bytes (96 -> 72 B/row in sectors). In a latency/MLP-bound kernel that
  converts into less than 25% of the time. Upper bound on a window: 25% of attention = 3-6% of window time.
- A pipeline with more bytes in flight (deeper ring, loads issued before the barrier chain) is not a layout change and was not
  covered by 0056 (that only fixed the second wave). If d1 reached the 1.5 TB/s the other readers reach on the same bytes, a
  262k visit would drop from about 300 us to about 220 us before any layout change.
- Native narrow MMA operands (V2-V4) remove decode work (K and V decode run every chunk) but decode is not the first-order limit
  at 1 row; at 8 rows the math pipe throttles, so it matters more for wide verification windows.

## Next
Run a no-math variant of the d1 load schedule (same cp.async pattern, same barriers, no decode/MMA) on the bench to separate
the pipeline's load-issue limit from the compute chain, then try ring depth 3-4 with the same bits.

## Probe result: loads-only and decode-only d1 (patch 0058, `BASALT_ATTN_D_PROBE`, 2026-11-30)
Patch 0058 (measurement only, in `basalt-ratfire-viper-tests` = xtt + 0058, never deployed) adds a device flag set from
`BASALT_ATTN_D_PROBE`: 0 normal; 1 keeps the cp.async ring and every barrier but skips decode, QK, softmax and PV; 2 adds the
K and V decode back (still no MMA, no softmax). Outputs are garbage in 1 and 2. Bench: `inkling2_kv_nvfp4_parity --kivi --bench`
(kivi-only parity so the NVFP4 parity does not stop the run), full-cache d1 "read alone" lines, production stopped, order
0 1 2 0 1 2. Raw: `results/ratfire5/v1-d1-probe-bench.txt`. Times in us (two runs each):

| keys / rows | normal | loads only | loads + decode |
|---|---|---|---|
| 131,072 / 1 | 155, 163 | 122, 121 | 116, 116 |
| 131,072 / 8 | 192, 182 | 127, 129 | 123, 155 |
| 262,144 / 1 | 293, 286 | 243, 247 | 233, 244 |
| 262,144 / 3 | 316, 294 | 247, 245 | 236, 248 |
| 262,144 / 8 | 339, 352 | 251, 238 | 239, 255 |

Reading:
- The load pipeline alone (same cp.async pattern and barriers) reaches 1.36-1.45 TB/s of nominal 80 B bytes, which is
  1.64-1.74 TB/s of 96 B sector traffic: about 93-98% of the 1.76 TB/s DRAM peak. d1's 63% is therefore not a load-issue limit.
- Decode is free: adding both K and V decodes changes nothing within noise (the 155 us outlier is one run).
- The gap to the DRAM floor is the QK, softmax and PV chain, which does not overlap the next chunk's loads well:
  +17% over the floor at 262k/1 row (+50 us), +37% at 8 rows (+95 us), +30% at 131k/8 rows.
- Ceilings at 262k, 1 row: remove the exposed compute -> about 243 us (-17..-19%). A 72 B/row layout alone moves the floor
  to about 182 us if loads scale with bytes (-25% of the floor), but then compute (which is not overlapped) becomes a larger share.

Consequence: V1 layout gains are real but conditional on hiding or shrinking the compute chain; the order of work is
(1) overlap or shrink QK/softmax/PV, (2) compact layout, because with today's exposed compute a smaller byte stream wins less.
Native narrow MMA operands (V2-V4) act on exactly the exposed part. Attention is 13-25% of window time, so removing 17-30%
of it is 2-7% of window time before the layout.

## Compute-only probe (patch 0059, `BASALT_ATTN_D_PROBE=3`)
Probe 3 skips every global load (zeroed ring) and runs decode, QK, softmax and PV unchanged. Same bench, order 0 3 1 0 3 1,
raw `results/ratfire5/v1-d1-probe3-bench.txt`. Zero data: instruction counts are unchanged, data-dependent effects are not tested.
Times in us (two runs):

| keys / rows | normal | loads only (1) | compute only (3) |
|---|---|---|---|
| 131,072 / 1 | 145, 145 | 115, 122 | 54, 48 |
| 131,072 / 8 | 201, 184 | 123, 135 | 56, 62 |
| 262,144 / 1 | 287, 294 | 239, 232 | 98, 88 |
| 262,144 / 3 | 300, 289 | 251, 230 | 90, 90 |
| 262,144 / 8 | 363, 345 | 262, 240 | 103, 98 |

Reading:
- Compute alone is about 40% of the load time at 1 row (90-98 us against 235-240) and about the same at 8 rows (98-103 us).
  The tensor and softmax chain is not heavy.
- Normal time is far below loads + compute (about 335): the two overlap, but not fully. Exposed compute over the load floor:
  about 50 us at 1 row (half of the compute) and about 95-100 us at 8 rows (all of it).
- So there is slack: with perfect overlap the kernel would sit at the load floor (about 240 us at 262k), at any row count.
  With a compact layout the floor falls toward 180 us and compute (90-100 us) still fits below it.
- Ranking of the remaining ideas for the d1 reader: (1) overlap compute with loads (ring depth / warp specialisation, same bits):
  up to -17% at 1 row and -30% at 8 rows; (2) compact layout on top: up to a further -25% of the load floor;
  (3) native narrow MMA operands help only the exposed part (smaller at 1 row, up to ~100 us at 8 rows) and are worth most
  once (1) is done and compute is again the exposed term. V2-V4 stay open but are second order for 1-row windows.

## Deeper prefetch: ring5 (patch 0060, `BASALT_ATTN_D_RING5=1`, BM 16 only) - no gain, closed
The hypothesis after the probes: the compute chain is exposed because only one chunk (10 KB) is in flight per CTA. A third
full stage does not fit (BM 16: 52 KB a CTA, two CTAs an SM need <= ~49 KB each; BM 32 has 26 KB of static shared memory and
is already at 93 of 100 KB), so the ring became five 5 KB slots holding K and V separately (25,600 B; total 47.4 KB, still two
CTAs an SM): V of the next chunk and K of the one after are loaded at the top of an iteration, `cp.async.wait_group 1` replaces
`wait_group 0`. Arithmetic, order and chunks unchanged. Checks: all 50 d1 hash lines of `inkling2_kv_nvfp4_parity` identical to
the 2-stage reader (and to the baseline hashes); ncu confirms 25,600 B dynamic shared memory on the BM16 launches.
Bench (production stopped, order 0 1 0 1 0 1, `--kivi --bench`, us, three runs each; raw `results/ratfire5/v1-d1-ring5-bench.txt`):

| keys / rows | 2-stage | ring5 |
|---|---|---|
| 262,144 / 1 | 298, 288, 300 | 283, 311, 288 |
| 131,072 / 1 | 146, 151, 151 | 151, 146, 156 |
| 65,536 / 1 | 79, 74, 83 | 74, 78, 74 |
(BM 32 rows are unchanged code: 3 and 8 rows equal within noise as expected.)
Result: no change beyond run noise (about 5%). More lookahead at BM 16 does not close the 17% gap, so the exposed compute is not a
bytes-in-flight problem. Remaining candidates for the gap are the barrier structure (all four warps run decode, QK,
softmax, PV in lockstep between __syncthreads, with only two CTAs, eight warps, an SM) and the critical-path length of
softmax. Patch 0060 stays as a measured experiment; do not adopt.

## Compact-layout load floor (patches 0061-0063, probes 4 and 5)
Before touching the writer, the load floor of a compact layout was measured: same d1 ring and barriers, loads only (as probe 1),
but the cp.async addresses follow the candidate layout (contents are garbage; the existing buffers are large enough). 72 B of
numerics a row. Order 1 4 5 x3, production stopped, us, three runs each (raw `results/ratfire5/v1-d1-probe45-bench.txt`):

| keys / rows | current 80 B rows (probe 1) | head-major tiles (4) | position-major SoA (5) |
|---|---|---|---|
| 131,072 / 1 | 115, 120, 115 | 105, 108, 98 | 103, 105, 113 |
| 131,072 / 8 | 152, 145, 122 | 121, 105, 105 | 110, 123, 109 |
| 262,144 / 1 | 244, 242, 233 | 194, 189, 194 | 192, 192, 187 |
| 262,144 / 3 | 248, 245, 236 | 199, 205, 194 | 195, 190, 196 |
| 262,144 / 8 | 256, 239, 265 | 234, 225, 216 | 208, 232, 201 |

- Head-major tile (4): per KV head and 64 positions, 4,096 B of codes then 512 B of scales in one 4,608 B block.
- Position-major SoA (5): codes `[pos][head][64 B]` and scales `[pos][head][8 B]` in a second array (`cap * 512` B further on).
  Scales are 8 B reads at a 64 B pitch; the 25%-sector-use worry did not materialise (the eight heads' CTAs read neighbouring
  bytes of the same lines at about the same time).
- Both floors fall about 20% at 262k (about -19..-21%), against the 25% byte arithmetic; head-major and position-major are
  indistinguishable here. 8 rows are noisier (-8..-16%).
- Position-major SoA keeps the pool's position-indexed growth, rollback and parking granularity (two ranges a position instead
  of one) so it is the preferred candidate. Projected d1: the normal kernel is about 17% above its floor today; with the floor
  at about 190 us the same exposed compute (about 50 us at 1 row) gives about 240-250 us against about 290 now, -14..-17%
  on a 262k visit at 1 row, if compute stays overlapped as measured. Attention is 13-25% of a window: about 2-4% of the window.
  This is an estimate from probes; the real reader must still decode the same quantised values and keep the same bits.

## SoA d1 reader, real (patches 0064, 0065; `AttnArgs::nvfp4_soa`)
d1 reads codes `[cell][head][64 B]` and scales `[cell][head][8 B]` (second array at `cap * 512` B) into the same 80 B-row smem
ring, so decode, MMA, softmax and the reduction order are untouched; only `issue()` changes (4 x 16 B cp.async for the codes
plus one 8 B zero-filling cp.async for the scales, per row). The parity test repacks its caches (`repack_nvfp4_soa`, bytes moved,
nothing re-quantised) and requires the SoA output to equal the 80 B output bit for bit: depths 32,768 / 65,536 / 131,072,
widths 1, 2, 3, 6, 8, full and window, single and batched: all `bitwise_same=1`; `--extended` 80 of 80 `bitwise_same=1`, none 0.
The existing 50 hash lines are unchanged. (Below 32,768 keys attention_decode uses the other readers, which do not read SoA.)

Bench, 4 runs interleaved in each process, production stopped (`results/ratfire5/v1-d1-soa-bench.txt`), us, "read alone":

| keys / rows | 80 B rows | SoA | change |
|---|---|---|---|
| 262,144 / 1 | 322, 299, 306, 286 | 263, 263, 262, 279 | -12% |
| 262,144 / 3 | 289, 289, 294, 298 | 283, 288, 265, 274 | -5% |
| 262,144 / 8 | 354, 353, 337, 368 | 341, 331, 348, 330 | -4% |
| 131,072 / 1 | 152, 147, 152, 157 | 137, 137, 136, 142 | -9% |
| 131,072 / 3 | 156, 155, 167, 150 | 140, 140, 140, 147 | -10% |
| 131,072 / 8 | 203, 203, 180, 179 | 175, 175, 192, 175 | -6% |
| 65,536 / 1, 3, 8 | 74, 76-86, 94-107 | 73-82, 74-80, 94 | +2%, -5%, -4% |
| 32,768 / 1, 3, 8 | 42-49, 44-52, 57 | 42-66, 43-44, 56-63 | within noise |

Reading: the real reader gets about half of what the loads-only probe predicted (-20%): the exposed compute chain is untouched
and the floor was never the whole story. 5-12% at 131k-262k with 1-3 rows, 4-6% at 8 rows, nothing measurable below 65k.
Attention is 13-25% of a verification window and the typical long-context stream is below 262k: the layout is worth about
1-2% of window time, under the 5-12% run-to-run spread of end-to-end tok/s. Capacity (+10% positions) is a separate, real benefit.
Not adopted: an engine-wide SoA (writer, shallow-path readers, prompt readers, pool, checkpoints, parking, rollback) buys a
1-2% window gain for a large correctness surface. Revisit only together with a change that shrinks or overlaps the compute chain.
