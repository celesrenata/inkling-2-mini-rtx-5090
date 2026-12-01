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
