# Toolcall power: v2 (60 prompts) against v3 (SIMULATION)

SIMULATION built from the observed results of the RESCORED full2 toolcall comparisons (results/2026-11-28-quality-toolcall/rescored, produced by FEAT-002). Nothing here ran on a GPU and no new model run was made. Regenerate with `python3 -m iq.power toolcall-power`.

Model: each toolcall item is its own cluster. A discordant pair occurs with probability d (observed (worse + better) / 60 of the comparison). At true effect 0 each discordant event is worse or better with p = 0.5. At a true loss of L pp, P(worse) - P(better) = L. The other four accuracy tests keep their full2 prompts: the observed prompt records of the same comparison are resampled with replacement (discordant events sign-flipped at p = 0.5, so no true effect). Gates as in iq/report.py (G1 lower bound >= -5 pp over the pooled items, G2 toolcall lower bound >= -10 pp), analytic cluster-robust bound (4000 simulated datasets per cell, seed 20261129). Chosen v3 n = 150.

## Observed discordance of the toolcall items (rescored)

| comparison | items | worse | better | d = (worse + better) / n |
|---|---|---|---|---|
| fp8 vs k8v4 | 60 | 6 | 1 | 0.117 |
| fp8 vs nvfp4-f6 | 60 | 4 | 2 | 0.100 |
| prefill f16 vs fp8 | 60 | 7 | 4 | 0.183 |
| fp8 vs fp8-rerun | 60 | 0 | 0 | 0.000 |

d ranges from 0.100 to 0.183 over the three real comparisons (the fp8 rerun has d = 0: the two runs gave identical replies). The d values come from 6 runs over the SAME 60 prompts, so each is itself uncertain: with 60 prompts, 6 to 11 discordant items are a Poisson-sized sample and the true d of v3 (new schemas, 150 prompts, 256K items) may be higher or lower. Read the power as a range, not a point.

## true effect 0: P(gate passes) (higher is better)

| comparison | d | n=60 G2 | n=100 G2 | n=150 G2 | n=200 G2 | n=250 G2 | n=60 G1 | n=100 G1 | n=150 G1 | n=200 G1 | n=250 G1 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fp8 vs k8v4 | 0.117 | 0.74 | 0.90 | 0.96 | 0.99 | 1.00 | 0.80 | 0.84 | 0.85 | 0.91 | 0.93 |
| fp8 vs nvfp4-f6 | 0.100 | 0.78 | 0.93 | 0.98 | 1.00 | 1.00 | 0.89 | 0.91 | 0.94 | 0.96 | 0.98 |
| prefill f16 vs fp8 | 0.183 | 0.59 | 0.75 | 0.88 | 0.95 | 0.98 | 0.92 | 0.92 | 0.93 | 0.93 | 0.94 |
| fp8 vs fp8-rerun | 0.000 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## true toolcall loss 5 pp: P(flagged FAIL) = 1 - P(gate passes)

| comparison | d | n=60 G2 | n=100 G2 | n=150 G2 | n=200 G2 | n=250 G2 | n=60 G1 | n=100 G1 | n=150 G1 | n=200 G1 | n=250 G1 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fp8 vs k8v4 | 0.117 | 0.66 | 0.53 | 0.42 | 0.33 | 0.25 | 0.35 | 0.37 | 0.41 | 0.45 | 0.47 |
| fp8 vs nvfp4-f6 | 0.100 | 0.62 | 0.48 | 0.36 | 0.27 | 0.19 | 0.23 | 0.27 | 0.32 | 0.36 | 0.38 |
| prefill f16 vs fp8 | 0.183 | 0.75 | 0.67 | 0.58 | 0.49 | 0.41 | 0.20 | 0.27 | 0.35 | 0.42 | 0.47 |
| fp8 vs fp8-rerun | 0.000 | 0.35 | 0.24 | 0.22 | 0.08 | 0.05 | 0.00 | 0.00 | 0.00 | 0.01 | 0.03 |

## true toolcall loss 10 pp: P(flagged FAIL) = 1 - P(gate passes)

| comparison | d | n=60 G2 | n=100 G2 | n=150 G2 | n=200 G2 | n=250 G2 | n=60 G1 | n=100 G1 | n=150 G1 | n=200 G1 | n=250 G1 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fp8 vs k8v4 | 0.117 | 0.90 | 0.91 | 0.93 | 0.93 | 0.94 | 0.49 | 0.63 | 0.76 | 0.86 | 0.93 |
| fp8 vs nvfp4-f6 | 0.100 | 0.86 | 0.89 | 0.95 | 0.90 | 0.92 | 0.40 | 0.57 | 0.73 | 0.84 | 0.92 |
| prefill f16 vs fp8 | 0.183 | 0.93 | 0.94 | 0.94 | 0.95 | 0.95 | 0.36 | 0.56 | 0.74 | 0.87 | 0.93 |
| fp8 vs fp8-rerun | 0.000 | 0.86 | 0.89 | 0.95 | 0.91 | 0.92 | 0.02 | 0.14 | 0.44 | 0.71 | 0.88 |

Columns: G2 = the toolcall gate (lower bound >= -10 pp); G1 = the composite over needle, crossfile, contradiction, toolcall and codeedit with the toolcall count given. n=60 is the full2 toolcall.
