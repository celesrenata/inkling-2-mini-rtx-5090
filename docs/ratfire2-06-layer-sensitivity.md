# RATFIRE II: per-layer sensitivity, hybrid packs and the measured frontier (2026-11-30 ~03:10-03:35 PST)

## Method
Base = the native pack. For layer L, only that layer's 128-expert blob is replaced by the ISTA IQ blob (everything else native, native dense, native drafter). Wikitext KLD against the BF16 base, 20 chunks (5,100 rows), NVFP4 KV, IQ+RATFIRE engine. 25 jobs (native plus 24 layers), one window of 1,397 s with production stopped, restored and verified. Raw: `results/ratfire2/sens-1/`; drivers `tools/ratfire2/sens-window.sh`, `sens-job.sh`.
**First mixed NVFP4+IQ packs: the engine loads and runs them.** Layer-level format mixing needs no format or kernel change.

## Per-layer cost (KLD delta over native 0.00602; noise about +-0.0003)
| layer | ISTA gate/up | visits | delta | MiB saved |
|---|---|---|---:|---:|
| 0 | IQ1_S | 1 | +0.00253 | 329 |
| 1 | IQ1_S | 1 | +0.00315 | 329 |
| 2 | IQ1_S | 1 | +0.00223 | 238 |
| 3 | IQ2_XXS | 1 | +0.00368 | 289 |
| 4 | IQ2_XXS | 1 | +0.00074 | 197 |
| 5 | IQ2_XXS | 1 | +0.00139 | 197 |
| 6 | IQ2_S | 3 | -0.00016 | 157 |
| 7 | IQ2_XXS | 3 | +0.00036 | 197 |
| 8 | IQ3_XXS | 3 | +0.00012 | 116 |
| 9 | IQ3_S | 3 | -0.00009 | 86 |
| 10 | IQ3_S | 3 | +0.00013 | 86 |
| 11 | IQ3_XXS | 3 | +0.00018 | 116 |
| 12 | IQ2_XS | 3 | +0.00179 | 177 |
| 13 | IQ3_XXS | 3 | -0.00026 | 116 |
| 14 | IQ2_XS | 3 | +0.00344 | 177 |
| 15 | IQ3_S | 3 | +0.00073 | 86 |
| 16 | IQ2_S | 3 | +0.00122 | 157 |
| 17 | IQ3_XXS | 3 | +0.00108 | 116 |
| 18 | IQ2_XXS | 3 | +0.00284 | 197 |
| 19 | IQ2_XXS | 1 | +0.00451 | 197 |
| 20 | IQ3_XXS | 1 | +0.00141 | 572 |
| 21 | IQ3_S | 1 | +0.00080 | 542 |
| 22 | IQ3_XXS | 1 | +0.00089 | 572 |
| 23 | IQ2_S | 1 | +0.00195 | 613 |
Findings: (a) the damage is concentrated in the low-bit layers: IQ1_S (0-2), IQ2_XXS at the ends (3, 18, 19) and IQ2_XS (12, 14); the sum of the 24 deltas (0.0347) matches the full IQ pack's measured delta (0.0340), so effects are roughly additive in aggregate. (b) The ISTA allocation protects some layers well: IQ3-class layers in the core (8-11, 13) cost near zero. (c) Layers 20-23 are the large-byte layers (540-610 MiB each) and cost 0.0008-0.0020 each.

## The additive model under-predicted small mixes; measured hybrids (wikitext KLD, 100 chunks)
| pack | non-native layers | saved GiB | extra KV positions (capacity model) | KLD mean | p99 | top-1 | PPL |
|---|---|---|---|---|---|---|---|
| native | | 0 | 0 | 0.00659 | 0.057 | 96.47% | 7.0741 |
| A-mse | 20-23 NVFP4 | 1.78 | 133k | 0.00817 | 0.067 | 96.01% | 7.0781 |
| H1 | 6,8,9,13 IQ; 20-22 NVFP4 | 1.80 | 135k | 0.00981 | 0.087 | 95.65% | 7.0921 |
| H2 | 6-10,13 IQ; 20-23 NVFP4 | 2.5 | 189k | 0.01160 | 0.094 | 95.35% | 7.1038 |
| H3 | 4,6-11,13,21,22 IQ; 20,23 NVFP4 | 3.0 | 227k | 0.01407 | 0.120 | 94.95% | 7.1304 |
| G2 (all IQ) | all 24 IQ | 5.73 | 429k | 0.04056 | 0.380 | 91.62% | 7.2676 |
Predicted vs measured KLD over native for H1/H2/H3: +0.0008/+0.0017/+0.0035 vs +0.0032/+0.0050/+0.0075. The per-layer deltas near zero are noise-level (some negative), so sums of many small terms are unreliable; the 20-chunk screen finds the bad layers but not the cheap ones. Treat `results/ratfire2/pareto-1.md` (the DP over those deltas) as optimistic.
- **A-mse dominates H1** at the same bytes (0.00817 vs 0.00981). Requantizing the four MXFP8 layers to NVFP4 is cheaper in KLD per GiB than IQ in the core layers.
- Marginal cost beyond A-mse: H2 +0.0034 KLD for 0.7 GiB, H3 +0.0059 for 1.2 GiB (about 0.0047 per GiB), against 0.0082 per GiB averaged over the full IQ pack.

## Capacity reading (capacity model: 74,898 positions per GiB; allocator not yet measured)
Four slots at 163,840 = 655,360 today. A-mse alone reaches about 788k; H3 about 882k; the full IQ pack about 1.08M. Reaching the 917,504 and 983,040 profiles with weights alone needs about 3.5 and 4.3 GiB, which on this evidence costs roughly KLD 0.018-0.025 (extrapolated, not measured), 3-4x native. A cheaper route is untested: A-mse (1.78 GiB) plus an FP8 drafter KV cache (about 2 GiB at 1M positions, an unmeasured estimate). It leaves the target distribution untouched, and its cost is drafter acceptance.

## Not done here
No throughput numbers for H1-H3 (mixed IQ layers are visited three times in the core and the IQ kernels are the slow ones, so core IQ layers likely cost decode speed as well; unmeasured). No coding-fixture quality for any hybrid.
