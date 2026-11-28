# Expert decode tuning (BASALT_XT_TUNE)
**Nothing here ran on a GPU.** Every number is one of: read from `results/2026-11-28-ncu-decode/` and `profile.md` (measured earlier, by others), read from `ptxas`/`cuobjdump` of the host build of `basalt-expert-tests` (labelled "build"), computed from those by arithmetic (labelled "arith"), or an estimate (labelled "est."). The performance claims are hypotheses for the GPU run in `expert-decode-run-plan.md`. Patches: `patches-expert/0201..0202` on `patches/0001..0006`; flake attrs `basalt-expert`, `basalt-expert-tests`.
## What is measured (not by this work)
At 32K, 8 rows: experts are about 5.3 ms of a 9.43 ms decode window (`gate_up_kernel` 3.2, `down_kernel` 2.0 per window). ncu (`profile.md`): `gate_up_kernel<40,2304,Cfg<..8,64,3>>` 66 to 82 us, 63 to 66% of DRAM peak, 82 regs, grid 2,592; `down_kernel<40,1152,...>` 44 us, 58% DRAM, 83 regs. Goal: about 85% of DRAM peak for both, down first, exactly the same output bits.
## Code reading
- **Occupancy.** The "2 CTAs/SM" is only the `__launch_bounds__(NT,2)` floor. The default `Cfg<..,8,64,3>` is 20,352 B dynamic + 1,664 B static + 1,024 B reserved = 23,040 B a CTA, so 4 fit in 100 KB (arith). Registers allow 5 (82 regs, 128 threads; the build's `ptxas` says REG 82 for gate_up and 83 for down, which equals the ncu register column, so the tree builds the kernel ncu profiled). 4 CTAs x 4 warps = 16 of 48 warps = 33%, and ncu reports 34%. So occupancy is limited by shared memory, not by the launch bound, and more CTAs would need a smaller stage, not a different bound.
- **Stage composition.** A 3-stage CTA holds 4,608 B of weights and 2,176 B of activations a stage; 32% of the stage is the activation tile (8 entries x 272 B), not weights.
- **Bytes in flight.** Default NVFP4: 4 CTAs x 2 chunks ahead x 64 rows x 72 B = 36 KB of weights in flight a SM (arith). A latency x bandwidth estimate for 1.8 TB/s over 170 SMs at about 1 us latency gives roughly 10 KB a SM (est.), so depth alone is probably not what holds DRAM at 63%. The instruction side is a candidate: the 8-byte pieces issue 576 `cp.async` a chunk a CTA (9 pieces x 64 rows), SM throughput is 14%, but the issue slots on the copy path are shared with decode (est.).
- **Down against gate_up.** Down moves half of gate_up's bytes (1,152 x 2,304 against 2 x 1,152 x 2,304 weights), so at gate_up's rate it would take 33 to 41 us; it takes 44 us. The remaining 3 to 11 us (est.) fits the serial tail in `Finish::finish`: the block that completes a ticket recomputes, for every (row, channel), the experts' sum once for each of 4 convolution taps (3.25 in-window taps on average for 8 rows), each time `k = 8` `__ldcg` loads in a loop over a runtime `k` that the compiler cannot hoist.
- **L2 policy.** `cp_async8` drops the cache policy (the hinted 8-byte form traps on sm_120), so `evict_first_policy()` is created but never applied.
- **16-byte alignment.** The staged chunk of a row starts at `blob + off + row * ROWB + q * CB`. NVFP4: `ROWB` 1,296 (gate/up) or 648 (down), `CB` 72, so a chunk is 8-aligned and 16-aligned every second chunk; the 16-byte piece form needs 5 pieces (80 B) against 9 of 8 B. MXFP8: `ROWB` 2,376 or 1,188, `CB` 132, 4-aligned; 9 pieces (144 B) against 17. Blobs are `native_expert_layout` blobs: `L.bytes` is a multiple of 16 for both formats (`n_ff` and `n_embd` are multiples of 16; the NVFP4 tail is 16 B), and the loan layout aligns experts to 256 B. A 16-aligned piece that starts before the end of a chunk therefore lies inside the blob, so predicated pieces never read past it. A blob not 16-aligned would break this; `expert_read_ahead` already requires `bytes % 16 == 0`.
## Variants
`BASALT_XT_TUNE=<token>[,<token>...]`, read once per process (`expert_tune.hpp`; tests use `expert_tune_override`). Unset, empty or `off` runs the original code. An unknown token warns on stderr and counts as `off`. The variants apply only to calls of fewer than 128 pairs (the single-conversation decode window); wider calls keep the Mid and Wide shapes untouched.
| Token | Change | Why |
|---|---|---|
| `fin` | Down finish: phase 1 forms each row's experts' sum once into shared memory (the loads of a row's slots issued together), phase 2 applies the taps from it. Used for segments of at most 16 rows. | Removes the 4x recomputation and the dependent-load chain in the tail that runs after the weights are done. Down first. |
| `p16` | 16-byte `cp.async.cg` weight pieces, from the 16-aligned byte at or before each chunk, predicated to the chunk. | Halves or better the copy instruction count (NVFP4 9 to 5 pieces a row a chunk, MXFP8 17 to 9), no L1 allocation, same DRAM bytes (L2 to SM traffic +11% NVFP4, +6% MXFP8 from the alignment lead-in, arith). |
| `p16n4` | `p16` with 4 stages. | Deeper pipeline: NVFP4 3 CTAs/SM x 3 chunks ahead = 40.5 KB in flight against 36 KB (arith); MXFP8 stays at 2 CTAs and goes 33 to 49.5 KB. |
| `p16r128` | `p16` with 128-row tiles (NVFP4 3 stages, MXFP8 2). `p16r128` wins over `p16n4`. | The activation tile is read once for twice the weight rows: 2 CTAs/SM, so the weights in flight stay the same as the default (36 KB NVFP4 and 33 KB MXFP8, arith) while the activation share of the stage and of the L2 traffic falls. A shape probe, not a prediction of a win. |
| `p16ef` | `p16` with the L2 `evict_first` hint on the 16-byte copy. | Opt-in, last to try, in its own kernel instantiations so a trap cannot reach other variants. Expected about no DRAM gain (weights are read once). The hinted `cp.async.cg ... L2::cache_hint` form with 16 bytes is untested on sm_120. |
The variants combine as a comma list (`fin,p16n4`). `pick_small` in `experts.cu` maps the `p16*` bits to a `Cfg` and `fin` to `Finish::fast`.
## Ideas evaluated and not built
- **Splitting the 1,152-deep K of down across blocks or lanes.** It changes the association of the fp32 chain `(c0 + c1) + (c2 + c3)` over K, so the bits change. Excluded by the exact-bits constraint.
- **PDL early issue.** Already there: gate_up calls `pdl_launch_dependents` right after its wait, down stages its first `NS - 1` chunks of weights before its `pdl_wait`.
- **Grid shape against 170 SMs.** The grid is `max_tiles(pairs, groups, 8) x 36` = 72 x 36 = 2,592 blocks for 8 rows (`max_tiles` over-allocates tiles: `pairs/TT + min(pairs, groups)` = 8 + 64). About 700 of the blocks are dead tiles that exit after `find_tile`; they run last behind the live blocks and their cost is under about 3 us (est.), not worth the risk of a grid that depends on the plan.
- **Prefetch of the next visit's experts.** `expert_read_ahead` already requests the gate/up bytes (`down_off & ~15`) of the previous window's experts. At about 3.0 MB an expert and 50 experts that is about 150 MB against a 96 MB L2; the unique experts a window were never measured (`profile.md`), so a deeper prefetch has no basis yet.
- **Cheaper MXFP8 decode arithmetic (layers 20 to 23).** The decode of an E4M3 code times a UE8M0 scale goes through f32 and `__floats2bfloat162_rn`. A bf16x2 multiply would drop instructions, but equality with the f32 path on subnormal scales cannot be proven without a GPU. A 65,536-case exhaustive check (all code pairs x the 255 scales, on the GPU) would reopen it; not written.
- **`r128n4`.** 128 rows x 4 stages leaves 1 CTA/SM.
- **W4A4.** Changes numerics. Not allowed.
## Why every variant gives the same bits
The tile arithmetic is independent of the tile shape and of how the weights get to shared memory (`expert_tile.cuh` header): the products are MMA chains over K in a fixed order, and a weight is decoded from the staged bytes into an A fragment.
- `p16*`: only the copy granularity and the staged row stride change. The decode reads the same bytes at `row + lead + (the 8-byte code's) offset`, where `lead` is the chunk start's offset in the 16-aligned piece: NVFP4 `(row & 15) + 8 q` mod 16, MXFP8 `(row & 15) + 4 q` mod 16 (the default's `& 7` rule widened). `decode_row` reads `blk[c]` and two 4-byte words 4-aligned in both forms. Stage size per row (80 and 144 B) covers `lead + CB` at its largest (8 + 72 and 12 + 132). Tile shapes (`n4`, `r128`) are already proven free of effect by the Mid and Wide shapes sharing the kernel (parity test: 64 vs 8 segments against each alone).
- `fin`: for each (row, channel) phase 1 evaluates `x = fma(w[r][q], rows[r][q][c], x)` for `q = 0..k-1` starting at 0, the loads reordered ahead of the fmas but the fmas in slot order; phase 2 takes `x` for `r - j >= r0` from shared memory (the same value the original recomputes) and from the ring otherwise, and runs the original expression of the taps, the sum, the rsqrt, the residual and the ring write unchanged. No operation is added, removed or reordered. The ring write at `pos[r]` has the same potential overlap with reads as the original (a window's slots are none that its rows read before it); the rows are now written after a barrier instead of in parallel with other rows' sums, which cannot change a value the original already made independent of order.
The test `inkling2_experts_tune_parity` checks it on a GPU: bits of `h`, the pairs' rows, `out` and every ring, tuned against default, for pair counts 1 to 160, 255 to 258, 511 to 513 and 1,000 to 1,024 (rows x k with the largest `k <= 8` dividing the count, `rows <= 320`; counts with none, for example 1,003 or the primes 1,009, 1,013, 1,019 and 1,021, are printed as skipped), including rows 1 to 16 at k = 8, NVFP4 and MXFP8, both through `experts_down` and through `experts_down_rows` + `experts_finish`, and then the existing `experts_parity` under each variant. Not run.
## Static resources (build, `cuobjdump --dump-resource-usage` of `inkling2_experts_tune_parity`)
No spills in any instantiation (STACK 0, LOCAL 0). No tuned instantiation is above 128 registers: the `p16` variants use fewer registers than the default (NVFP4 gate_up 82 to 76 or 72, down 83 to 80; MXFP8 gate_up 103 to 91 or 88, down 109 to 95). Blocks/SM by smem: 100 KB per SM, 1 KB reserved a CTA (arith); by registers: 65,536 per SM, per-thread count rounded up to 8 (arith); by threads: 1,536. Weight bytes in flight = CTAs/SM x (NS - 1) x ROWS x CB (est.; a model, not a measurement).
Raw record: `results/2026-11-28-expert-tune-static/` (all 28 `xt::gate_up_kernel` and `xt::down_kernel` instantiations, Mid and Wide included). Small shapes (TT 8):
| kernel | format | Cfg (TT,ROWS,NS,PM) | regs | stack/local | static smem B | dyn smem B | smem a CTA B | CTAs/SM by smem / regs / threads | CTAs/SM | est. weight bytes in flight a SM (KB) |
|---|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| down | NVFP4 | (8,64,3,0) default | 83 | 0/0 | 1664 | 20352 | 23040 | 4 / 5 / 12 | 4 | 36.0 |
| gate_up | NVFP4 | (8,64,3,0) default | 82 | 0/0 | 1664 | 20352 | 23040 | 4 / 5 / 12 | 4 | 36.0 |
| down | NVFP4 | (8,64,3,1) | 80 | 0/0 | 1664 | 21888 | 24576 | 4 / 6 / 12 | 4 | 36.0 |
| gate_up | NVFP4 | (8,64,3,1) | 76 | 0/0 | 1664 | 21888 | 24576 | 4 / 6 / 12 | 4 | 36.0 |
| down | NVFP4 | (8,128,3,1) | 80 | 0/0 | 2176 | 37248 | 40448 | 2 / 3 / 6 | 2 | 36.0 |
| gate_up | NVFP4 | (8,128,3,1) | 76 | 0/0 | 2176 | 37248 | 40448 | 2 / 3 / 6 | 2 | 36.0 |
| down | NVFP4 | (8,64,4,1) | 80 | 0/0 | 1664 | 29184 | 31872 | 3 / 6 / 12 | 3 | 40.5 |
| gate_up | NVFP4 | (8,64,4,1) | 72 | 0/0 | 1664 | 29184 | 31872 | 3 / 7 / 12 | 3 | 40.5 |
| down | NVFP4 | (8,64,3,2) | 80 | 0/0 | 1664 | 21888 | 24576 | 4 / 6 / 12 | 4 | 36.0 |
| gate_up | NVFP4 | (8,64,3,2) | 76 | 0/0 | 1664 | 21888 | 24576 | 4 / 6 / 12 | 4 | 36.0 |
| down | MXFP8 | (8,64,3,0) default | 109 | 0/0 | 1664 | 32640 | 35328 | 2 / 4 / 12 | 2 | 33.0 |
| gate_up | MXFP8 | (8,64,3,0) default | 103 | 0/0 | 1664 | 32640 | 35328 | 2 / 4 / 12 | 2 | 33.0 |
| down | MXFP8 | (8,128,2,1) | 95 | 0/0 | 2176 | 41216 | 44416 | 2 / 2 / 6 | 2 | 33.0 |
| gate_up | MXFP8 | (8,128,2,1) | 91 | 0/0 | 2176 | 41216 | 44416 | 2 / 2 / 6 | 2 | 33.0 |
| down | MXFP8 | (8,64,3,1) | 95 | 0/0 | 1664 | 34176 | 36864 | 2 / 5 / 12 | 2 | 33.0 |
| gate_up | MXFP8 | (8,64,3,1) | 91 | 0/0 | 1664 | 34176 | 36864 | 2 / 5 / 12 | 2 | 33.0 |
| down | MXFP8 | (8,64,4,1) | 95 | 0/0 | 1664 | 45568 | 48256 | 2 / 5 / 12 | 2 | 49.5 |
| gate_up | MXFP8 | (8,64,4,1) | 88 | 0/0 | 1664 | 45568 | 48256 | 2 / 5 / 12 | 2 | 49.5 |
| down | MXFP8 | (8,64,3,2) | 95 | 0/0 | 1664 | 34176 | 36864 | 2 / 5 / 12 | 2 | 33.0 |
| gate_up | MXFP8 | (8,64,3,2) | 91 | 0/0 | 1664 | 34176 | 36864 | 2 / 5 / 12 | 2 | 33.0 |

The default rows (`Cfg<..,8,64,3,0>`) show 82/83 regs for NVFP4, equal to the ncu column of `profile.md`, and 2 CTAs/SM for MXFP8 (35,328 B a CTA). The kernel names in ncu gain a `,0` template argument (`Cfg<40,2304,8,64,3,0>`); use `--kernel-name regex:`. `Mid` and `Wide` shapes are untouched (`Cfg<..,16,128,2,0>`, `<..,32,..,2,0>`, built, not changed). Reading: `p16` alone does not change the CTAs/SM or the bytes in flight (arith), so if it moves DRAM %, the cause is the copy instruction count and L1 allocation, not depth; `p16n4` is the only variant that raises NVFP4 bytes in flight (3 CTAs/SM); `p16r128` halves the CTAs/SM with the same bytes in flight (a shape probe). That is why the variants are separate tokens.
## Merge notes (iq-decode, patches-iq)
`patches-expert/README.md`. Edits are confined to the `Cfg` struct head and the cp.async helpers, `decode_row` (`blk = row + o + ...`), `item_loop` (`wbase` mask, `wdst`, `load_w`, `oa/ob/qa/qb`) and the `down_kernel` prologue copy loop of `expert_tile.cuh`; in `experts.cu` to the includes, `Finish` (new `fast` member and `finish_fast`), the `Tag`/`pick_small` block, the tune functions and the three small-pair branches. A later IQ3_S path that stages its own bytes should keep PM at 0.
## How to read the GPU results
Parity first (`expert-decode-run-plan.md` step 1). Then compare each variant to `off` from the same session on: gate_up and down `gpu__time_duration`, `dram__throughput` percent of peak, `sm__warps_active`, and the decode window's expert share from nsys. A variant is worth enabling by default only with parity passing, KLD identical (step 6) and a repeatable gain; the default stays off until then. If `fin` helps down and `p16*` does not help gate_up, enable only `fin`. The ncu launch ordinals and the 32K random prompt follow `profile.md`; the exact ids of that run were not recorded.

## GPU result, 2026-11-28 (`results/2026-11-28-expert-tune/`)
Build `basalt-expert` / `-tests`, `BASALT_NVFP4_READER=d1`, `--kv nvfp4`. SM clock and power in `clocks.txt`.

Parity: `inkling2_experts_parity` and `inkling2_experts_tune_parity` (fin, p16, p16n4, p16r128, fin+p16n4, fin+p16r128) pass, 0 failures. `p16ef` traps at once ("an illegal instruction was encountered" in `moe_plan`), as the plan warned: the L2-hinted `cp.async` form is not usable on sm_120.

Micro-bench, gate/up + down per call, microseconds, mean of 3 runs, random routing:

| Variant | NVFP4 1 row | 4 rows | 8 rows | 64 rows | MXFP8 1 | 4 | 8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| off | 23.2 | 48.5 | 76.2 | 183.9 | 31.4 | 95.1 | 140.8 |
| fin | 23.1 | 47.9 | 75.4 | 185.0 | 31.4 | 95.6 | 141.8 |
| p16 | 27.4 | 68.6 | 111.4 | 185.7 | 34.0 | 105.1 | 157.1 |
| p16n4 | 27.7 | 71.3 | 112.1 | 184.2 | 33.8 | 103.8 | 156.9 |
| p16r128 | 27.7 | 70.4 | 111.7 | 183.8 | 35.9 | 96.9 | 155.8 |
| fin,p16n4 | 27.0 | 71.2 | 111.8 | 184.5 | 35.1 | 103.4 | 156.2 |
| fin,p16r128 | 29.1 | 70.1 | 111.9 | 184.0 | 35.3 | 98.8 | 149.8 |

The bench repeats calls on the same weights, so its GB/s figures (up to 3,194 GB/s, above DRAM peak) include L2 hits; compare times only. The 16-byte-piece variants are 40 to 50% slower at 4 and 8 rows. `fin` is within noise of `off`.

End to end (`basalt-bench -t conv,struct,prose --seed 1`, two runs each): all variants within run-to-run noise of `off` (conv 307/307, struct 743/742, prose 268/269 tok/s). Wikitext KLD is identical to the last digit for every variant (bit-exact as designed).

Conclusion: none of the B variants helps. The tile design in the pin is already the best of the tried ones; B stays off. The remaining expert headroom (kernels at 63 to 66% of DRAM peak under ncu) is not reached by cp.async piece size, stage count or the finish tail.

Side finding: with NVFP4 KV and reader d1, `conv` decodes at 307 tok/s with 56.4% draft acceptance (draft length 1.83). The fp8 baseline (`results/2026-11-27-basalt-baseline/`, pinned build) gave 356 tok/s at 63.2% (2.29). The short-context drop comes from lower draft acceptance under NVFP4 KV, not from kernel time. Not yet explained; single fixture, two runs.
