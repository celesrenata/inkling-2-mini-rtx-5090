# compare nvfp4 (reference) vs nvfp4: FAIL

G1 composite: n=175 delta -0.57 pp, lower bound -4.00 (need >= -5.0) pass
G2 toolcall: n=145 delta +1.38 pp, lower -2.07 (need >= -10.0), discordant 4/6 (worse/better), exact p_loss 0.828 pass
G2 codeedit: n=30 delta -10.00 pp, lower -20.00 (need >= -10.0), discordant 3/0 (worse/better), exact p_loss 0.125 FAIL
operational split (pairs where neither reply is finish=length; reported, not in verdict): G1 n=175 delta -0.57 pp, lower -4.00 pass
  G2 toolcall: n=145 delta +1.38 pp, lower -2.07 discordant 4/6 (worse/better) pass
  G2 codeedit: n=30 delta -10.00 pp, lower -20.00 discordant 3/0 (worse/better) FAIL
T finish=length rate (in verdict): prompts n=175, 0.0% vs 0.0%, delta +0.00 pp, lower +0.00, upper +0.00 (pass if upper <= +2.0, FAIL if lower > +2.0) pass
S semantic tool-call validity: n=145 clusters 145, delta +1.38 pp, lower -2.07, upper +4.83 (pass if lower >= -5.0, FAIL if upper < -5.0) pass
U unintended modification rate: n=30 clusters 30, delta +6.67 pp, lower +0.00, upper +13.33 (pass if upper <= +5.0, FAIL if lower > +5.0) INCONCLUSIVE
A instruction adherence: n=175 clusters 175, delta +0.00 pp, lower -2.29, upper +2.29 (pass if lower >= -5.0, FAIL if upper < -5.0) pass
tri-state: pass / FAIL / INCONCLUSIVE; a non-significant loss is INCONCLUSIVE, never pass; any FAIL fails the verdict, any INCONCLUSIVE among T, S, U, A makes it INCONCLUSIVE
G3 contradiction: n/a
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): nvfp4 0 {}, nvfp4 0 {}
  codeedit: all n=30 100.0% vs 90.0%; excluding truncated n=30 100.0% vs 90.0%; finish=length 0 vs 0
  toolcall: all n=145 86.2% vs 87.6%; excluding truncated n=145 86.2% vs 87.6%; finish=length 0 vs 0
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): n/a
validity: items 175/300, fp8 below 70%: none, noise floor reported: False
