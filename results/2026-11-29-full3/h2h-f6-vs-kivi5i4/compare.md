# compare nvfp4 (reference) vs kivi5i4: INCONCLUSIVE

G1 composite: n=295 delta +1.36 pp, lower bound -1.36 (need >= -5.0) pass
G2 crossfile: n=120 delta +1.67 pp, lower -2.50 (need >= -10.0), discordant 4/6 (worse/better), exact p_loss 0.828 pass
G2 toolcall: n=145 delta +1.38 pp, lower -3.45 (need >= -10.0), discordant 8/10 (worse/better), exact p_loss 0.760 pass
G2 codeedit: n=30 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
operational split (pairs where neither reply is finish=length; reported, not in verdict): G1 n=287 delta +0.70 pp, lower -2.09 pass
  G2 crossfile: n=115 delta +0.00 pp, lower -3.48 discordant 3/3 (worse/better) pass
  G2 toolcall: n=143 delta +1.40 pp, lower -3.50 discordant 7/9 (worse/better) pass
  G2 codeedit: n=29 delta +0.00 pp, lower +0.00 discordant 0/0 (worse/better) pass
T finish=length rate (in verdict): prompts n=295, 1.7% vs 1.0%, delta -0.68 pp, lower -2.37, upper +1.02 (pass if upper <= +2.0, FAIL if lower > +2.0) pass
S semantic tool-call validity: n=145 clusters 145, delta +1.38 pp, lower -3.45, upper +6.21 (pass if lower >= -5.0, FAIL if upper < -5.0) pass
U unintended modification rate: n/a
A instruction adherence: n=286 clusters 286, delta +0.00 pp, lower -0.70, upper +0.70 (pass if lower >= -5.0, FAIL if upper < -5.0) pass
tri-state: pass / FAIL / INCONCLUSIVE; a non-significant loss is INCONCLUSIVE, never pass; any FAIL fails the verdict, any INCONCLUSIVE among T, S, U, A makes it INCONCLUSIVE
G3 contradiction: n/a
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): nvfp4 5 {'codeedit': 1, 'crossfile': 3, 'toolcall': 1}, kivi5i4 3 {'crossfile': 2, 'toolcall': 1}
  codeedit: all n=30 96.7% vs 96.7%; excluding truncated n=29 100.0% vs 100.0%; finish=length 1 vs 0
  crossfile: all n=120 92.5% vs 94.2%; excluding truncated n=115 95.7% vs 95.7%; finish=length 3 vs 2
  toolcall: all n=145 89.0% vs 90.3%; excluding truncated n=143 89.5% vs 90.9%; finish=length 1 vs 1
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): n/a
validity: items 295/300, fp8 below 70%: none, noise floor reported: False, noise floor cited: head-to-head, reported only
capacity_refused (excluded): 5

compared on common tests only; dropped: contradiction, needle, retention
