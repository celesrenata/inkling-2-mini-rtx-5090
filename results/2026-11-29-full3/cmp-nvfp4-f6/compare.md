# compare fp8 (reference) vs nvfp4: PASS

G1 composite: n=424 delta -0.24 pp, lower bound -3.01 (need >= -5.0) pass
G2 needle: n=57 delta +7.02 pp, lower -1.75 (need >= -10.0), discordant 1/5 (worse/better), exact p_loss 0.984 pass
G2 crossfile: n=120 delta -5.00 pp, lower -10.00 (need >= -10.0), discordant 9/3 (worse/better), exact p_loss 0.073 pass
G2 contradiction: n=72 delta -1.39 pp, lower -4.17 (need >= -10.0), discordant 1/0 (worse/better), exact p_loss 0.500 pass
G2 toolcall: n=145 delta +1.38 pp, lower -4.14 (need >= -10.0), discordant 10/12 (worse/better), exact p_loss 0.738 pass
G2 codeedit: n=30 delta +0.00 pp, lower -6.67 (need >= -10.0), discordant 1/1 (worse/better), exact p_loss 0.750 pass
operational split (pairs where neither reply is finish=length; reported, not in verdict): G1 n=410 delta -0.98 pp, lower -3.20 pass
  G2 needle: n=51 delta -1.96 pp, lower -5.88 discordant 1/0 (worse/better) pass
  G2 crossfile: n=115 delta -4.35 pp, lower -8.70 discordant 6/1 (worse/better) pass
  G2 contradiction: n=72 delta -1.39 pp, lower -4.17 discordant 1/0 (worse/better) pass
  G2 toolcall: n=143 delta +1.40 pp, lower -3.50 discordant 9/11 (worse/better) pass
  G2 codeedit: n=29 delta +3.45 pp, lower +0.00 discordant 0/1 (worse/better) pass
T finish=length rate (in verdict): prompts n=402, 1.2% vs 1.2%, delta +0.00 pp, lower -1.24, upper +1.24 (pass if upper <= +2.0, FAIL if lower > +2.0) pass
S semantic tool-call validity: n=145 clusters 145, delta +1.38 pp, lower -4.14, upper +6.90 (pass if lower >= -5.0, FAIL if upper < -5.0) pass
U unintended modification rate: n/a
A instruction adherence: n=375 clusters 375, delta +0.00 pp, lower +0.00, upper +0.00 (pass if lower >= -5.0, FAIL if upper < -5.0) pass
tri-state: pass / FAIL / INCONCLUSIVE; a non-significant loss is INCONCLUSIVE, never pass; any FAIL fails the verdict, any INCONCLUSIVE among T, S, U, A makes it INCONCLUSIVE
G3 contradiction: recall lower +0.00 (>= -10.0), FP upper +0.69 (<= +10.0) pass
retention (reported, not gated): n=48 delta +0.00 pp, lower +0.00
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): fp8 9 {'crossfile': 2, 'needle': 6, 'toolcall': 1}, nvfp4 5 {'codeedit': 1, 'crossfile': 3, 'toolcall': 1}
  codeedit: all n=30 96.7% vs 96.7%; excluding truncated n=29 96.6% vs 100.0%; finish=length 0 vs 1
  contradiction: all n=72 100.0% vs 98.6%; excluding truncated n=72 100.0% vs 98.6%; finish=length 0 vs 0
  crossfile: all n=120 97.5% vs 92.5%; excluding truncated n=115 99.1% vs 94.8%; finish=length 2 vs 3
  needle: all n=57 89.5% vs 96.5%; excluding truncated n=51 100.0% vs 98.0%; finish=length 6 vs 0
  retention: all n=48 97.9% vs 97.9%; excluding truncated n=48 97.9% vs 97.9%; finish=length 0 vs 0
  toolcall: all n=145 87.6% vs 89.0%; excluding truncated n=143 88.1% vs 89.5%; finish=length 1 vs 1
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): pass
  ctx 32K: KLD 0.00651 top-1 0.9863
  ctx 64K: KLD 0.00720 top-1 0.9847
  ctx 128K: KLD 0.00513 top-1 0.9902
  ctx 256K: KLD 0.00735 top-1 0.9880
  KLD growth 1.13x
validity: items 424/300, fp8 below 70%: none, noise floor reported: False, noise floor cited: full2 fp8 rerun 0/339 discordant (results/2026-11-28-quality-full2/cmp-nvfp4-f6/compare.json)
capacity_refused (excluded): 5
