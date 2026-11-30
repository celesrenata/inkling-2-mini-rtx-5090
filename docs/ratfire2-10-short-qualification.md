# RATFIRE II: short qualification, native vs A1M (2026-11-30 05:40-06:20 PST)

Same harness and configs as doc 09, on the **qualification split** (seed 2000; code-edit buckets 1-2, function-disjoint from development), profile full3 `toolcall` and `codeedit` at 32K and 128K (175 prompts). Native on live production (902 s, no downtime); A1M in one window of 1,400 s (restored, verified). Raw: `results/ratfire2/qual-1/`, gates `results/ratfire2/qual-1/compare-N-vs-A1M`.

| test | native | A1M | discordant (worse/better) | gate |
|---|---|---|---|---|
| toolcall (n=145) | 86.2% | 87.6% | 4/6 | G2 pass; S semantic validity +1.38 pp (CI -2.1..+4.8) **pass** |
| codeedit (n=30) | 100.0% | 90.0% | 3/0 | G2 **FAIL** (-10 pp, lower bound -20, need >= -10); U unintended modification +6.7 pp (CI 0..+13.3) INCONCLUSIVE |
| composite (n=175) | | | | G1 -0.57 pp (lower -4.0) pass |
Harness verdict: **FAIL** (on G2 codeedit).

The three failed edits are genuine (finish=stop, not truncated, about 6.5k tokens each): `frontend_can_single_pass` off-by-one not fixed; `config_check_engine_flags+looping` one of two edits made plus one unintended change; `looping` wrong default not fixed plus one unintended change. All at 32K.
Pooled with the development run (doc 09): code edit native 60/60, A1M 57/60 (-5 pp, 3 discordant all against A1M, exact two-sided p about 0.25). Small numbers, but every discordant code-edit pair goes the same way, and code edits are the production workload.

## Reading
- Tool calls: resolved, no loss (S gate now passes at n=145).
- Code edits: a probable regression from requantizing layers 20-23 MXFP8 -> NVFP4 (A-mse is the only target change in A1M; the int8 drafter KV cannot change greedy target output, and showed 10/10 and 28/30 identical replies). Not established at this n, but enough to stop A1M from replacing native.
- Unaffected alternative not yet measured: the **native pack with the int8 drafter KV** (patch 0042 only). Its target distribution is exactly native. By the measured densities (target 10 KiB + drafter 2.5 KiB a position) its pool would be about 10,597 MiB / 12.5 KiB = 868k positions (estimate; native fp16-drafter pool measured 773,324), i.e. 4 x about 212k, against today's 4 x 163,840.
