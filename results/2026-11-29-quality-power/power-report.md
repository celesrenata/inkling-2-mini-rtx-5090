# Statistical power of the quality gates and the full2 design

SIMULATION, not a measurement. The unit is the prompt (cluster). Observed per-prompt records of three comparisons against the same fp8 run (`2026-11-27-quality-full` legacy NVFP4, `2026-11-28-quality-q3/nvfp4-f6`, `2026-11-28-k8v4/full-k8v4`) are resampled with replacement and the true effect is forced to 0 by flipping the sign of each discordant event with p=0.5. Power = P(the gate passes | true effect 0). The three comparisons share prompts and the fp8 reference, so pooling them treats correlated records as independent; the power numbers are therefore somewhat optimistic about between-prompt variety.

Margins are unchanged: G1 -5 pp (pooled), G2 -10 pp (per test), proposed truncation gate T +2 pp (PROPOSAL, not in the verdict). Design basis for tests with at most one observed discordant item: per-item discordance d = 4% (0 would mean the Jeffreys floor); the floor and d = 2% are reported as sensitivity. Grid search: analytic cluster-robust one-sided 95% bound. Final check: `stats.paired_cluster_bootstrap`.

## Observed discordance

Observed discordance per test (a = fp8 reference, b = compared format; items = paired items)

| comparison | test | items | worse | better | discordant | discordant with finish=length | trunc a | trunc b |
|---|---|---|---|---|---|---|---|---|
| legacy | codeedit | 24 | 0 | 0 | 0 | 0 | 0 | 0 |
| legacy | contradiction | 72 | 0 | 0 | 0 | 0 | 0 | 0 |
| legacy | crossfile | 120 | 8 | 3 | 11 | 5 | 2 | 4 |
| legacy | needle | 128 | 17 | 16 | 33 | 31 | 16 | 16 |
| legacy | toolcall | 60 | 0 | 0 | 0 | 0 | 0 | 0 |
| legacy | retention | 48 | 0 | 0 | 0 | 0 | 0 | 0 |
| f6 | codeedit | 24 | 0 | 0 | 0 | 0 | 0 | 0 |
| f6 | contradiction | 72 | 0 | 0 | 0 | 0 | 0 | 0 |
| f6 | crossfile | 120 | 7 | 4 | 11 | 7 | 2 | 5 |
| f6 | needle | 128 | 9 | 9 | 18 | 16 | 16 | 16 |
| f6 | toolcall | 60 | 0 | 0 | 0 | 0 | 0 | 0 |
| f6 | retention | 48 | 1 | 0 | 1 | 0 | 0 | 0 |
| k8v4 | codeedit | 24 | 0 | 0 | 0 | 0 | 0 | 0 |
| k8v4 | contradiction | 72 | 1 | 0 | 1 | 0 | 0 | 0 |
| k8v4 | crossfile | 120 | 4 | 3 | 7 | 2 | 2 | 1 |
| k8v4 | needle | 128 | 8 | 9 | 17 | 16 | 16 | 16 |
| k8v4 | toolcall | 60 | 0 | 0 | 0 | 0 | 0 | 0 |
| k8v4 | retention | 48 | 0 | 0 | 0 | 0 | 0 | 0 |
| pooled | codeedit | 72 | 0 | 0 | 0 | 0 | 0 | 0 |
| pooled | contradiction | 216 | 1 | 0 | 1 | 0 | 0 | 0 |
| pooled | crossfile | 360 | 19 | 10 | 29 | 14 | 6 | 10 |
| pooled | needle | 384 | 34 | 34 | 68 | 63 | 48 | 48 |
| pooled | toolcall | 180 | 0 | 0 | 0 | 0 | 0 | 0 |
| pooled | retention | 144 | 1 | 0 | 1 | 0 | 0 | 0 |

Per test and context (pooled over the three comparisons)

| test | ctx | prompt records | items | worse | better |
|---|---|---|---|---|---|
| codeedit | 32768 | 48 | 48 | 0 | 0 |
| codeedit | 131072 | 24 | 24 | 0 | 0 |
| contradiction | 32768 | 72 | 72 | 1 | 0 |
| contradiction | 65536 | 72 | 72 | 0 | 0 |
| contradiction | 131072 | 72 | 72 | 0 | 0 |
| crossfile | 32768 | 120 | 120 | 2 | 0 |
| crossfile | 65536 | 120 | 120 | 3 | 4 |
| crossfile | 131072 | 120 | 120 | 14 | 6 |
| needle | 32768 | 18 | 144 | 10 | 3 |
| needle | 65536 | 18 | 144 | 8 | 24 |
| needle | 131072 | 12 | 96 | 16 | 7 |
| toolcall | 32768 | 90 | 90 | 0 | 0 |
| toolcall | 131072 | 90 | 90 | 0 | 0 |
| retention | 32768 | 48 | 144 | 1 | 0 |

## Cap rule

Discordant needle items that involve a finish=length reply on either side: 63 of 68 (93%); per comparison legacy 31/33, f6 16/18, k8v4 16/17. Threshold 50%: TRIGGERED.

Decision: `full2` raises `max_tokens` for needle and crossfile from 6144 to 12288 and the profile `max_context_headroom` to 13312 (full keeps 9216). A worst-case reply of 12288 tokens decodes in 27 s at 450 tok/s (the speed in `profiles.py`; unmeasured at depth).

## Chosen design

k=3: smallest counts with power >= 0.8 for G1, each G2 and T; 2290 s worst-format estimate vs 9000 s target.

Needles per prompt k = 3 (alternatives: k=3: 2290 s, met=True, k=2: 2290 s, met=True).
Scenario used to choose counts: B (cap raised, truncated clusters take their non-truncated outcome).

| test | 32K | 64K | 128K | 256K | prompts | items | scale vs full |
|---|---|---|---|---|---|---|---|
| needle | 6 | 6 | 4 | 3 | 19 | 57 | 1 |
| crossfile | 40 | 40 | 40 |  | 120 | 120 | 1 |
| contradiction | 24 | 24 | 24 |  | 72 | 72 | 1 |
| toolcall | 30 |  | 30 |  | 60 | 60 | 1 |
| codeedit | 20 |  | 10 |  | 30 | 30 | 1.25 |

256K needle has no observed data (refused at the old headroom); it is simulated from the 128K records. Retention (16 at 32K) and kld (4 contexts) stay as in `full`.

## Power

| gate | scenario A analytic | scenario A bootstrap | scenario B analytic | scenario B bootstrap |
|---|---|---|---|---|
| G1 (pooled, -5 pp) | 0.81 | 0.78 | 1.00 | 1.00 |
| G2 needle (-10 pp) | 0.30 | 0.28 | 1.00 | 1.00 |
| G2 crossfile (-10 pp) | 0.98 | 0.99 | 1.00 | 1.00 |
| G2 contradiction (-10 pp) | 0.97 | 0.96 | 0.96 | 0.97 |
| G2 toolcall (-10 pp) | 0.98 | 0.96 | 0.97 | 0.96 |
| G2 codeedit (-10 pp) | 0.89 | 0.89 | 0.88 | 0.87 |
| joint (G1 and all G2) | 0.25 | 0.23 | 0.83 | 0.82 |
| T (+2 pp, proposal) | 0.68 | 0.71 | 1.00 | 1.00 |

Bootstrap check: 400 simulated datasets x 1000 reps. Analytic: 2000 simulated datasets. Scenario A: cap unchanged, truncated clusters as observed. Scenario B: cap raised, truncated clusters take their non-truncated outcome (concordant), so T has no truncation events to detect and passes trivially; residual truncation at 12,288 tokens is unmeasured.

## Zero-discordance tests

Tests with at most one observed discordant item use a Jeffreys-style floor d = 0.5 / pooled pairs (per item, random sign). The harder generators are expected to discriminate more, so d = 2% and 4% are shown as sensitivity.

| test | floor d | G2 power at floor | G2 power at d=2% | G2 power at d=4% | G1 power at d=2% | G1 power at d=4% |
|---|---|---|---|---|---|---|
| contradiction | 0.23% | 1.00 | 1.00 | 0.97 | 1.00 | 1.00 |
| toolcall | 0.28% | 1.00 | 1.00 | 0.98 | 1.00 | 1.00 |
| codeedit | 0.69% | 0.99 | 0.97 | 0.88 | 1.00 | 1.00 |

## Cost (estimate)

Seconds per KV format from the constants in `profiles.py` (prefill 18,800 tok/s, decode 450 tok/s, 0.5 s per request, 30 s per engine start) and each format's measured mean completion tokens per prompt. Deep-context speeds are unmeasured. With the cap raised, a worst-case add-on assumes every prompt that truncated at 6,144 in the old runs now runs to 12,288.

| KV format | total s | needle | crossfile | contradiction | toolcall | codeedit | retention | kld | truncation add-on |
|---|---|---|---|---|---|---|---|---|---|
| fp8 | 2261 | 219 | 836 | 423 | 311 | 181 | 51 | 53 | 127 |
| legacy | 2290 | 241 | 837 | 423 | 311 | 187 | 51 | 53 | 127 |
| f6 | 2218 | 216 | 793 | 423 | 311 | 184 | 51 | 53 | 127 |
| k8v4 | 2269 | 228 | 821 | 423 | 311 | 196 | 50 | 53 | 127 |

Worst format 2290 s vs target 9000 s (2.5 h): within target. `full` for comparison: 2,350 s fp8 / 2,309 s f6 / 2,405 s k8v4 measured on 452 requests.
