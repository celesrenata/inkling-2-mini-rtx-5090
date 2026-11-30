# RATFIRE 07: MXFP8 wide stages; drafter trace and batch speculation bounds

Date: 2026-11-30 01:00-02:30 PST. GPU time: parity runs about 1 min, 6 profiled A/B cells, 8 traced load cells, 8 bounds cells (about 1-2 min each). Service down during the profiled A/B (about 15 min).

## MXFP8 multi-chunk stages (patch 0040, not adopted)
`Cfg`'s `U` generalized to MXFP8: stage bytes 132 x U, staged width (132 U + 4) rounded to 8, sub-chunk step 132, stage misalignment `(oa + 4 q U) & 7`. `BASALT_XT_MXU=2`: 8- and 16-entry gate/up at two chunks; `=3`: 8-entry gate/up and down at three. Build `basalt-ratfire-mx`.
- Parity at MXU 0/2/3 (U=3 set): identical to MXU 0 line for line; MXFP8 segment and off-card checks bitwise.
- Controlled A/B, two runs each (fresh server, warm-up, captured 4x16Ki struct): MXFP8 expert time per gate_up+down 222.4 / 225.8 us (MXU 0), 216.9 / 212.5 (MXU 2), 214.5 / 218.8 (MXU 3). About 10 ms of 4.4 s of kernel time; aggregate 554/568, 518/559, 577/565 tok/s (noise). Replies 16/16 identical everywhere.
- Verdict: exact, about 4% on the MXFP8 layers, under 0.5% overall. MXFP8 chunks are already 132 contiguous bytes, so the pattern costs less there. Off.

## Drafter trace (patch 0039)
`--draft-log FILE` now also writes `FILE.batch`: `B <epoch ms> <slot> <T> <accepted> <lookup> <match> <chances...>` per batch window. Content-free. Traced cells (`--run-id rftrace`, greedy, 3 turns each, U=3):

| 4 streams | windows | tokens/window | mean T | lookup windows | accepted per offered draft |
|---|---|---|---|---|---|
| coding | 1,810 | 3.00 | 3.83 | 2.4% | 0.71 |
| reasoning | 1,140 | 2.53 | 3.50 | 2.8% | 0.61 |
| struct | 531 | 2.81 | 3.64 | 1.3% | 0.69 |
| toolloop | 1,204 | 2.33 | 3.25 | 1.6% | 0.59 |

- Batch windows never exceeded T=5. Cause: on the chance path (`batch_confident_shares`, `batch_plan.hpp`, after ingine-batch) each slot drafts `kSpecMax = 4` and takes drafts while the joint chance stays above 0.5 x busy share, at least `kSpecMin = 2`. T=3 (the forced minimum) and T=5 (the cap) dominate.
- Solo windows (1 stream): 2.69 tokens/window; windows past row 5 commit 6.5% of tokens.
- Calibration of the drafter's stated chance (given the earlier drafts were kept): chance 0.9+ is kept 95% of the time (6,052 drafts); 0.5-0.8 bins are kept 48-72%; well enough calibrated for the rule.

## Batch speculation bounds (patch 0041, adopted)
`BASALT_BATCH_SPEC_MIN` / `_MAX` (defaults 2 / 4, max 7 = a DSpark block's drafts). The verify window still decides every token; only the drafts offered change. 4x16Ki coding + struct, `--run-id rfspec`, 3 turns:

| min / max | tokens/window | rows/window | tokens/row | coding agg | struct agg | identical vs default |
|---|---|---|---|---|---|---|
| 2 / 4 (default) | 2.98 | 3.76 | 0.795 | 502, (330 outlier), 502 | 620, 625, 632 | - |
| 2 / 7 | 3.32 | 4.30 | 0.771 | 499 | 622 | 23/24 |
| 1 / 7 | 3.18 | 3.85 | 0.825 | 505, 505, 505 | 634, 639, 633 | 24/24 |
| 1 / 4 | 2.86 | 3.34 | 0.856 | 500 | 630 | 24/24 |

Deeper drafts raise tokens per window but rows per window almost as fast: at 4 streams a row costs nearly its share of the window (more distinct experts). Min 1 / max 7 is best on every column but only by 0.5-1.5%; the one differing reply under 2/7 is the known batch-composition near tie. Adopted because it is exact and free.

## Production
`basalt-ratfire-spec` (`/nix/store/nzc8isnirj53n1w087nrd3wzmlcii44v-basalt-inkling2-ratfire-spec-0.5.7` = ratfire + 0036 + 0037 + 0039 + 0041) with `BASALT_XT_U=3 BASALT_BATCH_SPEC_MIN=1 BASALT_BATCH_SPEC_MAX=7` and the checkpoint settings; no draft log. Same runtime drop-in and rollback as before.

## What is left for the drafter
The scheduling knobs are near their optimum: acceptance is about 0.6-0.7 per offered draft and calibrated. More tokens per window now need a better drafter: fine-tuning DSpark on production-like target outputs (self-distillation; the target's outputs and sampling are unchanged), or tree verification. Fine-tuning needs a training setup and hours of GPU time, so it needs a separate decision under the residential policy.
