# Reproduction of results/2026-11-28-nvfp4-writer/offline/report.md

Run: `kv_sweep.py --formats legacy/legacy|r128,mse/mse|r128,f6/f6|r128,fp8/fp8|r0,fp8/legacy|r0` on all 8 visits of the same dump, `--report`. Medians over all visits, queries and heads. Old values from the "Summary over all visits" table of the existing report; new values from the sweep tool before the full sweep (and identical in the final report.md, which contains these formats).

| format (old name = new name) | K NMSE old / new | rel med old / new | KL med old / new | rel p95 old / new |
|---|---|---|---|---|
| legacy = legacy/legacy|r128 | 9.053e-03 / 9.053e-03 | 6.949e-02 / 6.949e-02 | 3.841e-02 / 3.841e-02 | 2.040e-01 / 2.040e-01 |
| mse = mse/mse|r128 | 6.614e-03 / 6.614e-03 | 5.714e-02 / 5.714e-02 | 2.453e-02 / 2.453e-02 | 1.637e-01 / 1.637e-01 |
| f6 = f6/f6|r128 | 7.562e-03 / 7.562e-03 | 6.210e-02 / 6.210e-02 | 3.041e-02 / 3.041e-02 | 1.810e-01 / 1.810e-01 |
| fp8 = fp8/fp8|r0 | 7.034e-04 / 7.034e-04 | 1.825e-02 / 1.825e-02 | 2.647e-03 / 2.647e-03 | 5.284e-02 / 5.284e-02 |
| k8v4 = fp8/legacy|r0 | 7.034e-04 / 7.034e-04 | 3.559e-02 / 3.559e-02 | 2.647e-03 / 2.647e-03 | 8.838e-02 / 8.838e-02 |

Per visit rel err (old per-visit table vs new): visit 0 legacy 4.030e-02 / 4.030e-02, visit 7 legacy 1.176e-01 / 1.176e-01 (from the visit-0,7 partial run first).
Differences: none at the printed precision. (The old report's KL is pooled over visits and has no per-visit KL table, so the partial 0,7 run was compared on rel err only.)
