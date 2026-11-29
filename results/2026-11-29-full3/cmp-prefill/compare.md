# compare nvfp4 (reference) vs nvfp4: PASS

G1 composite: n=424 delta +2.12 pp, lower bound -0.46 (need >= -5.0) pass
G2 needle: n=57 delta +5.26 pp, lower -1.75 (need >= -10.0), discordant 1/4 (worse/better), exact p_loss 0.969 pass
G2 crossfile: n=120 delta +0.83 pp, lower -3.33 (need >= -10.0), discordant 4/5 (worse/better), exact p_loss 0.746 pass
G2 contradiction: n=72 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 toolcall: n=145 delta +3.45 pp, lower -2.07 (need >= -10.0), discordant 9/14 (worse/better), exact p_loss 0.895 pass
G2 codeedit: n=30 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
operational split (pairs where neither reply is finish=length; reported, not in verdict): G1 n=418 delta +0.96 pp, lower -1.20 pass
  G2 needle: n=54 delta +0.00 pp, lower -3.70 discordant 1/1 (worse/better) pass
  G2 crossfile: n=117 delta -0.85 pp, lower -4.27 discordant 4/3 (worse/better) pass
  G2 contradiction: n=72 delta +0.00 pp, lower +0.00 discordant 0/0 (worse/better) pass
  G2 toolcall: n=145 delta +3.45 pp, lower -2.07 discordant 9/14 (worse/better) pass
  G2 codeedit: n=30 delta +0.00 pp, lower +0.00 discordant 0/0 (worse/better) pass
T finish=length rate (in verdict): prompts n=402, 1.0% vs 0.0%, delta -1.00 pp, lower -1.74, upper -0.25 (pass if upper <= +2.0, FAIL if lower > +2.0) pass
S semantic tool-call validity: n=145 clusters 145, delta +3.45 pp, lower -2.07, upper +8.97 (pass if lower >= -5.0, FAIL if upper < -5.0) pass
U unintended modification rate: n/a
A instruction adherence: n=382 clusters 382, delta +0.26 pp, lower -0.52, upper +1.05 (pass if lower >= -5.0, FAIL if upper < -5.0) pass
tri-state: pass / FAIL / INCONCLUSIVE; a non-significant loss is INCONCLUSIVE, never pass; any FAIL fails the verdict, any INCONCLUSIVE among T, S, U, A makes it INCONCLUSIVE
G3 contradiction: recall lower +0.00 (>= -10.0), FP upper +0.00 (<= +10.0) pass
retention (reported, not gated): n=48 delta +2.08 pp, lower +0.00
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): nvfp4 6 {'crossfile': 3, 'needle': 3}, nvfp4 0 {}
  codeedit: all n=30 96.7% vs 96.7%; excluding truncated n=30 96.7% vs 96.7%; finish=length 0 vs 0
  contradiction: all n=72 100.0% vs 100.0%; excluding truncated n=72 100.0% vs 100.0%; finish=length 0 vs 0
  crossfile: all n=120 94.2% vs 95.0%; excluding truncated n=117 96.6% vs 95.7%; finish=length 3 vs 0
  needle: all n=57 87.7% vs 93.0%; excluding truncated n=54 92.6% vs 92.6%; finish=length 3 vs 0
  retention: all n=48 97.9% vs 100.0%; excluding truncated n=48 97.9% vs 100.0%; finish=length 0 vs 0
  toolcall: all n=145 84.1% vs 87.6%; excluding truncated n=145 84.1% vs 87.6%; finish=length 0 vs 0
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): pass
  ctx 32K: KLD 0.00875 top-1 0.9863
  ctx 64K: KLD 0.00829 top-1 0.9867
  ctx 128K: KLD 0.00488 top-1 0.9902
  ctx 256K: KLD 0.00776 top-1 0.9883
  KLD growth 0.89x
validity: items 424/300, fp8 below 70%: none, noise floor reported: False, noise floor cited: full2 fp8 rerun 0/339 discordant (results/2026-11-28-quality-full2/cmp-nvfp4-f6/compare.json)
capacity_refused (excluded): 5
