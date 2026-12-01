# RATFIRE Viper: fused gate_up + down experts, bounded before building (2026-12-01)

Hypothesis (task section 11): one kernel per visit for gate_up and down, with per-tile completion counters, removes the handoff
between the two kernels and raises the down's DRAM use (54% of peak in the model). Before writing a kernel the upper bound was
measured with `inkling2_experts_parity --bench` (patch 0071 adds the lines below; viper tests build, NVFP4, U=3
(`BASALT_XT_U=3`), 128 distinct expert blobs so every call reads cold weights, production stopped for the run and restored,
two runs, `results/ratfire5/v7-experts-pair-bench.txt`).

| rows | gate_up + down timed apart | the pair as one unit (PDL overlap in effect) | back-to-back steady state | bytes read | floor at 1.5 TB/s |
|---|---|---|---|---|---|
| 2 | 35.4 / 35.1 us | 32.9 / 31.5 | 29.0 / 29.1 | 72 MB | 47.8 (L2 reuse: not a floor here) |
| 5 | 117.0 / 117.5 | 115.3 / 114.7 | 112.7 / 124.9 | 161 MB | 107.5 |
| 8 | 155.9 / 156.2 | 153.2 / 154.6 | 162.8 / 163.3 | 219 MB | 146.3 |
| 16 | 264.3 / 265.6 | 261.0 / 262.6 | 271.2 / 275.6 | 372 MB | 247.8 |
| 26 | 300.0 / 302.2 | 298.6 / 297.9 | 308.7 / 317.0 | 448 MB | 298.6 |

Reading:
- The existing PDL already overlaps the handoff: the pair as one unit is only 2-3 us (1-3%) under the two kernels timed apart.
- The pair is 3-7% above the 1.5 TB/s floor (5 rows 115 vs 107.5 us, 8 rows 154 vs 146, 16 rows 262 vs 248), and at 26 rows on it.
  1.5 TB/s is already 85% of the card's peak, so the realistic ceiling for any rearrangement of these two kernels is below the
  3-7%, i.e. under 2-3% of expert time, about 1-1.5% of a verification window.
- Inside one call the down is the slower part (5 rows: down 1.18 TB/s against gate_up 1.50 TB/s), consistent with the short K of
  the down (the "whole-K down tile" idea). Bringing the down to 1.5 TB/s would save about 9 us of 115 (8%) in the bench, the same
  ceiling seen from the other side.
- The in-model shortfall (gate_up 77%, down 54% of DRAM peak under ncu) is therefore not the handoff between the two kernels.
  The bench reaches about 1.4-1.5 TB/s on the same kernels; the difference in the model is outside this pair (cache and DRAM
  state left by the neighbouring kernels, call size, the router and quantiser kernels around them), not something a fused kernel
  changes.
Decision: the credible total-window improvement the task requires is not there (about 1% of a window at best, under the 5-12%
run-to-run spread); the fused kernel, its completion counters and the deadlock analysis were not implemented. Closed. The
design that would have been used, for the record: persistent blocks claiming items in dependency order from one atomic counter
(all gate_up items, then the down items); a down item spins on its tile's completion count; the claim order alone rules out the
deadlock the task warns about, because an item only waits for items with a lower index, which were claimed by running blocks;
gate_up and down share SMEM (it depends on U, ROWS, TT and NS, not on K), so one kernel can run both.
