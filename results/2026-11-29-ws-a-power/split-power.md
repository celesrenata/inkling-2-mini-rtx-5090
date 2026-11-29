# split-power: cluster-variance power for the splits (ESTIMATE)

ESTIMATE, not a measurement and not Qwen data. Normal approximation computed from the archived fp8 vs compressed-KV results (legacy, f6, k8v4; one shared fp8 reference, so the three comparisons are not independent). 924 cluster records pooled. Variance multiplier 1.

Per gate: SE = sqrt(V0 / K) with V0 the per-cluster variance of the paired difference at true effect 0 (ratio estimator), P(pass) = Phi((margin - e) / SE - 1.645) for an adverse true effect e. A gate with no archived discordant item gets the design floor d = 0.04 per item from power.py, marked (floor). Gate S has no archived semantic metric; the toolcall score discordance is a proxy. Code-edit tasks repeat across seeds, so the multi-seed columns overstate independent clusters for code-edit (not modelled).

## Observed cluster variance

| gate | margin pp | archived clusters K | mean items per cluster | V0 | SE at archived K (pp) | ICC | design effect |
|---|---|---|---|---|---|---|---|
| G1 (pooled) | 5 | 876 | 1.38 | 0.3173 | 1.90 | n/a | n/a |
| G2 needle | 10 | 48 | 8.00 | 0.1634 | 5.83 | 0.912 | 7.38 |
| G2 crossfile | 10 | 360 | 1.00 | 0.0806 | 1.50 | n/a | 1.00 |
| G2 contradiction | 10 | 216 | 1.00 | 0.0046 | 0.46 | n/a | 1.00 |
| G2 toolcall | 10 | 180 | 1.00 | 0.0400 (floor) | 1.49 | n/a | n/a |
| G2 codeedit | 10 | 72 | 1.00 | 0.0400 (floor) | 2.36 | n/a | n/a |
| T (truncation) | 2 | 876 | 1.00 | 0.0274 | 0.56 | n/a | 1.00 |
| S (toolcall score proxy) | 5 | 180 | 1.00 | 0.0400 (floor) | 1.49 | n/a | n/a |

## Clusters needed for 80% power to pass at true effect 0, against the full3 cluster count

| gate | clusters needed K80 | clusters in one run | seeds for K80 |
|---|---|---|---|
| G1 (pooled) | 785 | 391 | 2.0 |
| G2 needle | 102 | 19 | 5.4 |
| G2 crossfile | 50 | 120 | 0.4 |
| G2 contradiction | 3 | 72 | 0.0 |
| G2 toolcall | 25 | 150 | 0.2 |
| G2 codeedit | 25 | 30 | 0.8 |
| T (truncation) | 424 | 391 | 1.1 |
| S (toolcall score proxy) | 99 | 150 | 0.7 |

## P(pass) vs true adverse effect, qualification split (10 seeds; one run = full3 counts, all seeds pooled = 10x)

| gate | K (1 seed) | e=0pp | e=1pp | e=2pp | e=3pp | e=5pp | e=8pp | e=10pp | K (10 seeds) | e=0pp | e=1pp | e=2pp | e=3pp | e=5pp | e=8pp | e=10pp |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1 (pooled) | 391 | 0.54 | 0.40 | 0.28 | 0.17 | 0.05 | 0.00 | 0.00 | 3910 | 1.00 | 1.00 | 0.95 | 0.72 | 0.05 | 0.00 | 0.00 |
| G2 needle | 19 | 0.29 | 0.25 | 0.22 | 0.19 | 0.13 | 0.08 | 0.05 | 190 | 0.96 | 0.92 | 0.86 | 0.77 | 0.52 | 0.17 | 0.05 |
| G2 crossfile | 120 | 0.99 | 0.97 | 0.93 | 0.85 | 0.61 | 0.19 | 0.05 | 1200 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.79 | 0.05 |
| G2 contradiction | 72 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.80 | 0.05 | 720 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.05 |
| G2 toolcall | 150 | 1.00 | 1.00 | 1.00 | 1.00 | 0.92 | 0.34 | 0.05 | 1500 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.99 | 0.05 |
| G2 codeedit | 30 | 0.86 | 0.79 | 0.71 | 0.61 | 0.39 | 0.14 | 0.05 | 300 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.53 | 0.05 |
| T (truncation) | 391 | 0.77 | 0.33 | 0.05 | 0.00 | 0.00 | 0.00 | 0.00 | 3910 | 1.00 | 0.98 | 0.05 | 0.00 | 0.00 | 0.00 | 0.00 |
| S (toolcall score proxy) | 150 | 0.92 | 0.79 | 0.58 | 0.34 | 0.05 | 0.00 | 0.00 | 1500 | 1.00 | 1.00 | 1.00 | 0.99 | 0.05 | 0.00 | 0.00 |

## P(pass) vs true adverse effect, holdout split (5 seeds; one run = full3 counts, all seeds pooled = 5x)

| gate | K (1 seed) | e=0pp | e=1pp | e=2pp | e=3pp | e=5pp | e=8pp | e=10pp | K (5 seeds) | e=0pp | e=1pp | e=2pp | e=3pp | e=5pp | e=8pp | e=10pp |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1 (pooled) | 391 | 0.54 | 0.40 | 0.28 | 0.17 | 0.05 | 0.00 | 0.00 | 1955 | 0.99 | 0.93 | 0.76 | 0.47 | 0.05 | 0.00 | 0.00 |
| G2 needle | 19 | 0.29 | 0.25 | 0.22 | 0.19 | 0.13 | 0.08 | 0.05 | 95 | 0.78 | 0.70 | 0.61 | 0.52 | 0.33 | 0.12 | 0.05 |
| G2 crossfile | 120 | 0.99 | 0.97 | 0.93 | 0.85 | 0.61 | 0.19 | 0.05 | 600 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.53 | 0.05 |
| G2 contradiction | 72 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.80 | 0.05 | 360 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.05 |
| G2 toolcall | 150 | 1.00 | 1.00 | 1.00 | 1.00 | 0.92 | 0.34 | 0.05 | 750 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.86 | 0.05 |
| G2 codeedit | 30 | 0.86 | 0.79 | 0.71 | 0.61 | 0.39 | 0.14 | 0.05 | 150 | 1.00 | 1.00 | 1.00 | 1.00 | 0.92 | 0.34 | 0.05 |
| T (truncation) | 391 | 0.77 | 0.33 | 0.05 | 0.00 | 0.00 | 0.00 | 0.00 | 1955 | 1.00 | 0.85 | 0.05 | 0.00 | 0.00 | 0.00 | 0.00 |
| S (toolcall score proxy) | 150 | 0.92 | 0.79 | 0.58 | 0.34 | 0.05 | 0.00 | 0.00 | 750 | 1.00 | 1.00 | 0.99 | 0.86 | 0.05 | 0.00 | 0.00 |

Splits are not repository-disjoint (two repositories); a third repository set is OPEN.
