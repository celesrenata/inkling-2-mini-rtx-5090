# RATFIRE Stampede P5/P6/P8: expert kernels, decode attention, glue chain (2026-11-30, late)
Private port 18177, production stopped during the runs and restored after. Engine now `basalt-ratfire-pool` = dkv4 + 0048-0054
+ 0057 (`/nix/store/zsxkpa05170qvnk6ld3pxyx8f1g5cabk-basalt-inkling2-ratfire-pool-0.5.7`); experiments 0055/0056 only in
`basalt-ratfire-xtt` / `-xtt-tests`. Not deployed.

## Profile correction (PDL)
The kernels launch with programmatic dependent launch: a dependent starts early and waits in `griddepcontrol.wait`, so its
start-end interval covers its predecessor's tail. The equal-split attribution in `ratfire4-02` therefore over-credited the short
glue kernels. `prof-critical.py --end` gives each instant to the kernel that finishes next (on a dependency chain, the one working).
Verify-window wall time, end-attributed:
| capture | experts gate_up + down | decode attention | dense Q8 | glue | routing |
|---|---|---|---|---|---|
| 1 x 57k | 29.9 + 19.2 = 49.1% | 15.5% | 12.5% | 12.4% | 7.0% |
| 1 x 119k | 26.8 + 16.9 = 43.7% | 21.8% | 12.6% | 11.7% | 6.6% |
| 6 x 57k | 30.7 + 15.4 = 46.1% | 24.6% | 12.3% | 10.5% | 2.4% |
| 6 mixed | 36.2 + 19.6 = 55.8% | 13.0% | 12.3% | 10.8% | 4.1% |
The ranking holds (experts, attention, then glue and dense about level); glue is 10.5-12.4%, not 16.5-17.8%. Its largest single
kernel at six streams was `ctrl_down_wide_kernel` (5.4% / 3.7%); the rest are 1-3% each.

## P5 experts (ncu, `tools/ratfire4/ncu-serve.sh`; `BASALT_STALL_S=0`, patch 0054, keeps ncu's replay from tripping the watchdog)
Single stream, verify windows, cold replay: gate_up 45 us at 1.35 TB/s (77% of DRAM cycles), down 31 us at 0.95 TB/s (54%); about
20 unique experts a visit; 7.9 of 48 warps active an SM (two 40 KB blocks); stalls long-scoreboard, then MIO throttle.
Hypothesis tested: decouple contiguous run length from shared-memory footprint by an offline (load-time) repack of every expert
into 16-row groups (`[row group][128-value chunk][16 rows x 72 B]`, the same bytes moved), so a stage reads U x 1,152 contiguous
bytes per row group and short stages with more blocks become possible. Patch 0055 (`BASALT_XT_TILED=1`, variants `BASALT_XT_TV`
a/b/c), tile kernels and `experts_tile`; parity bitwise identical to the row layout in every check (`inkling2_experts_parity`).
Benchmark over 128 distinct blobs (573 MB, past the L2; `XT_BENCH_BLOBS=128`), gate_up + down us, two runs:
| rows | row layout (U=3) | tiled c (U=1, 3 stages) |
|---|---|---|
| 2 | 36.0 / 35.3 | 29.2 / 29.5 |
| 4 | 97.1 / 93.3 | 91.5 / 91.8 |
| 5 | 120.8 / 119.9 | 117.0 / 117.8 |
| 8 | 174.3 / 173.6 | 170.6 / 171.2 |
| 16 | 276.6 / 275.6 | 268.4 / 267.2 |
| 26 | 320.2 / 311.9 | 306.7 / 305.4 |
2-4% at real window sizes (17% only at 2 rows), i.e. about 1-2% of window time, while adoption needs the prompt's FP4 GEMMs
(`moe_fp4.cu`, `gemm_kernel_256`) ported to the layout and a load-time repack restricted to all-resident single-card loads. Not
adopted; closed. Reading: at 5-8 rows gate_up already streams about 1.5 TB/s in isolation (84% of peak); the in-model gap is the
calls' size (about 20 experts a visit: launch, ramp and tail are 10-20% of a 45 us call) and the down's short K (3 stages). The
access pattern is no longer the limit after U=3.

## P8 decode attention (`attn_nvfp4_d_kernel<16,1>`, the d1 reader)
1 x 119k, ncu: 173 us a full-attention visit at 1.10 TB/s (61% of peak), 512 blocks of 128 threads, 173 registers and 42 KB of
shared memory (2 blocks an SM, 340 resident: 1.5 waves), L2 hit 38%.
Hypothesis tested: the half-empty second wave. Patch 0056 (`BASALT_ATTN_STEAL=1`): as many blocks as the card holds, each taking the
next item (the same split, chunks and order, so the same bits) from a counter; the last block resets it. Parity: every d1 hash
identical (`inkling2_kv_nvfp4_parity`); greedy replies identical in the model (110k). Kernel time 135.4 us (grid 512) vs 137.4 us
(steal, grid 340): no gain. In a bandwidth-bound kernel the second wave's blocks run faster with fewer neighbours, so the waves cost
nothing. Closed. What is left is DRAM efficiency of the 80 B NVFP4 rows (64 B codes + 8 B scales + 8 B padding at a 640 B position
pitch over the KV heads; three 32 B sectors a row): a cache-format question, closed by the brief.

## P6 glue: `ctrl_down_wide_kernel` (patch 0057, adopted into the pool engine)
The batch-window controller down-projection ran (rank / 8) x streams x ceil(rows / 16) blocks of 72 KB shared memory: about 38
blocks, one an SM, 23 us a call for about 18 M FMAs. Every block shape adds the same products in the same order (the kernel's
own design), so the shape is free: `BASALT_CTRL_WIDE` (8x16, 4x16, 8x8, 4x8, 2x16), default now 4x8.
| shape (outputs x rows a block) | 8x16 (was) | 4x16 | 8x8 | 4x8 |
|---|---|---|---|---|
| mean us a call, 6 x 8k fixed text | 23.0 / 22.2 | 11.0 | 13.5 | 9.1 |
Replies of six concurrent greedy conversations under each shape are within the set the baseline itself gives across two runs (batch
composition is timing-dependent, so the baseline is not run-to-run identical); the narrow (<= 16 rows) path is untouched.
Paired end-to-end (A = pool 0048-0054, B = + 0057, order A B B A B A, aggregate tok/s):
| cell | A | B | means |
|---|---|---|---|
| 6 x 16k coding, 2 turns, 2,048 out | 962, 908, 923 | 931, 990, 962 | 931 -> 961 (+3.2%) |
| 6 x 32k hetero, 2 turns, 1,024 out | 515, 543, 561 | 542, 544, 560 | 540 -> 549 (+1.6%) |
Expected from the kernel time: about 3% of a six-stream window. The measured gain has the right sign and size but is inside the
6-9% spread; not established by these runs. No effect on single-stream windows (they use `ctrl_down_kernel`).

## Where this leaves the kernel work
- Experts: at 77% (gate_up) and 54% (down) of DRAM in the model; the remaining loss is call size and the down's short K, not the
  access pattern. Next candidates, not tried: one kernel per visit for gate_up and down (no second launch and ramp; down items start
  as an expert's gate_up items finish, per-expert counters), and a down tile with all of K in one stage for small calls.
- Attention: bounded by the cache rows' DRAM efficiency; no schedule change found.
- Glue: one kernel fixed (0057); the others are 1-3% each.
- The largest lever measured this session stays the drafter (P2: +78% bound for better proposals at the same windows).
