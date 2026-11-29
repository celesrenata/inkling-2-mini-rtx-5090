# compare qwen-screen-full3-s1234 (reference) vs nvfp4: INCONCLUSIVE

model comparison: decision aid, margins inherited from the KV gates (OPEN: user confirms); no KLD or top-1 across models, G4 not evaluated


G1 composite: n=415 delta +0.24 pp, lower bound -2.49 (need >= -5.0) pass
G2 needle: n=48 delta +4.17 pp, lower -2.08 (need >= -10.0), discordant 1/3 (worse/better), exact p_loss 0.938 pass
G2 crossfile: n=120 delta +3.33 pp, lower -2.50 (need >= -10.0), discordant 7/11 (worse/better), exact p_loss 0.881 pass
G2 contradiction: n=72 delta -1.39 pp, lower -4.17 (need >= -10.0), discordant 1/0 (worse/better), exact p_loss 0.500 pass
G2 toolcall: n=145 delta -2.07 pp, lower -7.59 (need >= -10.0), discordant 14/11 (worse/better), exact p_loss 0.345 pass
G2 codeedit: n=30 delta -3.33 pp, lower -10.00 (need >= -10.0), discordant 1/0 (worse/better), exact p_loss 0.500 pass
operational split (pairs where neither reply is finish=length; reported, not in verdict): G1 n=410 delta +1.22 pp, lower -1.48 pass
  G2 needle: n=48 delta +4.17 pp, lower -2.08 discordant 1/3 (worse/better) pass
  G2 crossfile: n=117 delta +5.13 pp, lower +0.00 discordant 5/11 (worse/better) pass
  G2 contradiction: n=72 delta -1.39 pp, lower -4.17 discordant 1/0 (worse/better) pass
  G2 toolcall: n=144 delta -1.39 pp, lower -6.94 discordant 13/11 (worse/better) pass
  G2 codeedit: n=29 delta +0.00 pp, lower +0.00 discordant 0/0 (worse/better) pass
T finish=length rate (in verdict): prompts n=399, 0.0% vs 1.3%, delta +1.25 pp, lower +0.50, upper +2.26 (pass if upper <= +2.0, FAIL if lower > +2.0) INCONCLUSIVE
S semantic tool-call validity: n=145 clusters 145, delta -2.07 pp, lower -7.59, upper +3.45 (pass if lower >= -5.0, FAIL if upper < -5.0) INCONCLUSIVE
U unintended modification rate: n/a
A instruction adherence: n=377 clusters 377, delta +15.92 pp, lower +12.73, upper +19.10 (pass if lower >= -5.0, FAIL if upper < -5.0) pass
tri-state: pass / FAIL / INCONCLUSIVE; a non-significant loss is INCONCLUSIVE, never pass; any FAIL fails the verdict, any INCONCLUSIVE among T, S, U, A makes it INCONCLUSIVE
G3 contradiction: recall lower +0.00 (>= -10.0), FP upper +0.69 (<= +10.0) pass
retention (reported, not gated): n=48 delta +0.00 pp, lower -4.17
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): qwen-screen-full3-s1234 0 {}, nvfp4 5 {'codeedit': 1, 'crossfile': 3, 'toolcall': 1}
  codeedit: all n=30 100.0% vs 96.7%; excluding truncated n=29 100.0% vs 100.0%; finish=length 0 vs 1
  contradiction: all n=72 100.0% vs 98.6%; excluding truncated n=72 100.0% vs 98.6%; finish=length 0 vs 0
  crossfile: all n=120 89.2% vs 92.5%; excluding truncated n=117 89.7% vs 94.9%; finish=length 0 vs 3
  needle: all n=48 93.8% vs 97.9%; excluding truncated n=48 93.8% vs 97.9%; finish=length 0 vs 0
  retention: all n=48 97.9% vs 97.9%; excluding truncated n=48 97.9% vs 97.9%; finish=length 0 vs 0
  toolcall: all n=145 91.0% vs 89.0%; excluding truncated n=144 91.0% vs 89.6%; finish=length 0 vs 1
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): n/a
validity: items 415/300, fp8 below 70%: none, noise floor reported: False
capacity_refused (excluded): 8
