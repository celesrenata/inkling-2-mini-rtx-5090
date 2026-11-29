# compare qwen-screen-full3-s1234 (reference) vs fp8: FAIL

model comparison: decision aid, margins inherited from the KV gates (OPEN: user confirms); no KLD or top-1 across models, G4 not evaluated


G1 composite: n=415 delta +0.96 pp, lower bound -1.95 (need >= -5.0) pass
G2 needle: n=48 delta +0.00 pp, lower -12.50 (need >= -10.0), discordant 3/3 (worse/better), exact p_loss 0.656 FAIL
G2 crossfile: n=120 delta +8.33 pp, lower +3.33 (need >= -10.0), discordant 3/13 (worse/better), exact p_loss 0.998 pass
G2 contradiction: n=72 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 toolcall: n=145 delta -3.45 pp, lower -8.97 (need >= -10.0), discordant 14/9 (worse/better), exact p_loss 0.202 pass
G2 codeedit: n=30 delta -3.33 pp, lower -10.00 (need >= -10.0), discordant 1/0 (worse/better), exact p_loss 0.500 pass
operational split (pairs where neither reply is finish=length; reported, not in verdict): G1 n=409 delta +2.44 pp, lower +0.00 pass
  G2 needle: n=45 delta +6.67 pp, lower +2.22 discordant 0/3 (worse/better) pass
  G2 crossfile: n=118 delta +10.17 pp, lower +5.08 discordant 1/13 (worse/better) pass
  G2 contradiction: n=72 delta +0.00 pp, lower +0.00 discordant 0/0 (worse/better) pass
  G2 toolcall: n=144 delta -2.78 pp, lower -8.33 discordant 13/9 (worse/better) pass
  G2 codeedit: n=30 delta -3.33 pp, lower -10.00 discordant 1/0 (worse/better) pass
T finish=length rate (in verdict): prompts n=399, 0.0% vs 1.0%, delta +1.00 pp, lower +0.25, upper +2.01 (pass if upper <= +2.0, FAIL if lower > +2.0) INCONCLUSIVE
S semantic tool-call validity: n=145 clusters 145, delta -3.45 pp, lower -8.97, upper +2.07 (pass if lower >= -5.0, FAIL if upper < -5.0) INCONCLUSIVE
U unintended modification rate: n/a
A instruction adherence: n=379 clusters 379, delta +15.83 pp, lower +12.66, upper +19.00 (pass if lower >= -5.0, FAIL if upper < -5.0) pass
tri-state: pass / FAIL / INCONCLUSIVE; a non-significant loss is INCONCLUSIVE, never pass; any FAIL fails the verdict, any INCONCLUSIVE among T, S, U, A makes it INCONCLUSIVE
G3 contradiction: recall lower +0.00 (>= -10.0), FP upper +0.00 (<= +10.0) pass
retention (reported, not gated): n=48 delta +0.00 pp, lower -4.17
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): qwen-screen-full3-s1234 0 {}, fp8 6 {'crossfile': 2, 'needle': 3, 'toolcall': 1}
  codeedit: all n=30 100.0% vs 96.7%; excluding truncated n=30 100.0% vs 96.7%; finish=length 0 vs 0
  contradiction: all n=72 100.0% vs 100.0%; excluding truncated n=72 100.0% vs 100.0%; finish=length 0 vs 0
  crossfile: all n=120 89.2% vs 97.5%; excluding truncated n=118 89.0% vs 99.2%; finish=length 0 vs 2
  needle: all n=48 93.8% vs 93.8%; excluding truncated n=45 93.3% vs 100.0%; finish=length 0 vs 3
  retention: all n=48 97.9% vs 97.9%; excluding truncated n=48 97.9% vs 97.9%; finish=length 0 vs 0
  toolcall: all n=145 91.0% vs 87.6%; excluding truncated n=144 91.0% vs 88.2%; finish=length 0 vs 1
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): n/a
validity: items 415/300, fp8 below 70%: none, noise floor reported: False
capacity_refused (excluded): 8
