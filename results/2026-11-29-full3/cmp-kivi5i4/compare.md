# compare fp8 (reference) vs kivi5i4: INCONCLUSIVE

G1 composite: n=295 delta +0.00 pp, lower bound -3.39 (need >= -5.0) pass
G2 crossfile: n=120 delta -3.33 pp, lower -7.50 (need >= -10.0), discordant 7/3 (worse/better), exact p_loss 0.172 pass
G2 toolcall: n=145 delta +2.76 pp, lower -2.76 (need >= -10.0), discordant 10/14 (worse/better), exact p_loss 0.846 pass
G2 codeedit: n=30 delta +0.00 pp, lower -6.67 (need >= -10.0), discordant 1/1 (worse/better), exact p_loss 0.750 pass
operational split (pairs where neither reply is finish=length; reported, not in verdict): G1 n=289 delta +0.00 pp, lower -3.11 pass
  G2 crossfile: n=116 delta -3.45 pp, lower -6.90 discordant 5/1 (worse/better) pass
  G2 toolcall: n=143 delta +2.80 pp, lower -2.80 discordant 9/13 (worse/better) pass
  G2 codeedit: n=30 delta +0.00 pp, lower -6.67 discordant 1/1 (worse/better) pass
T finish=length rate (in verdict): prompts n=295, 1.0% vs 1.0%, delta +0.00 pp, lower -1.36, upper +1.36 (pass if upper <= +2.0, FAIL if lower > +2.0) pass
S semantic tool-call validity: n=145 clusters 145, delta +2.76 pp, lower -2.76, upper +8.28 (pass if lower >= -5.0, FAIL if upper < -5.0) pass
U unintended modification rate: n/a
A instruction adherence: n=289 clusters 289, delta +0.00 pp, lower -0.69, upper +0.69 (pass if lower >= -5.0, FAIL if upper < -5.0) pass
tri-state: pass / FAIL / INCONCLUSIVE; a non-significant loss is INCONCLUSIVE, never pass; any FAIL fails the verdict, any INCONCLUSIVE among T, S, U, A makes it INCONCLUSIVE
G3 contradiction: n/a
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): fp8 3 {'crossfile': 2, 'toolcall': 1}, kivi5i4 3 {'crossfile': 2, 'toolcall': 1}
  codeedit: all n=30 96.7% vs 96.7%; excluding truncated n=30 96.7% vs 96.7%; finish=length 0 vs 0
  crossfile: all n=120 97.5% vs 94.2%; excluding truncated n=116 99.1% vs 95.7%; finish=length 2 vs 2
  toolcall: all n=145 87.6% vs 90.3%; excluding truncated n=143 88.1% vs 90.9%; finish=length 1 vs 1
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): n/a
validity: items 295/300, fp8 below 70%: none, noise floor reported: False, noise floor cited: full2 fp8 rerun 0/339 discordant (results/2026-11-28-quality-full2/cmp-nvfp4-f6/compare.json)
capacity_refused (excluded): 5

compared on common tests only; dropped: contradiction, needle, retention
