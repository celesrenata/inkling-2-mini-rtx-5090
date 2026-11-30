# compare nvfp4 (reference) vs nvfp4: INCONCLUSIVE

G1 composite: n=145 delta +0.00 pp, lower bound -4.14 (need >= -5.0) pass
G2 toolcall: n=145 delta +0.00 pp, lower -4.14 (need >= -10.0), discordant 6/6 (worse/better), exact p_loss 0.613 pass
operational split (pairs where neither reply is finish=length; reported, not in verdict): G1 n=145 delta +0.00 pp, lower -4.14 pass
  G2 toolcall: n=145 delta +0.00 pp, lower -4.14 discordant 6/6 (worse/better) pass
T finish=length rate (in verdict): prompts n=145, 0.0% vs 0.0%, delta +0.00 pp, lower +0.00, upper +0.00 (pass if upper <= +2.0, FAIL if lower > +2.0) pass
S semantic tool-call validity: n=145 clusters 145, delta +0.00 pp, lower -4.14, upper +4.14 (pass if lower >= -5.0, FAIL if upper < -5.0) pass
U unintended modification rate: n/a
A instruction adherence: n=145 clusters 145, delta +0.69 pp, lower -2.07, upper +3.45 (pass if lower >= -5.0, FAIL if upper < -5.0) pass
tri-state: pass / FAIL / INCONCLUSIVE; a non-significant loss is INCONCLUSIVE, never pass; any FAIL fails the verdict, any INCONCLUSIVE among T, S, U, A makes it INCONCLUSIVE
G3 contradiction: n/a
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): nvfp4 0 {}, nvfp4 0 {}
  toolcall: all n=145 86.2% vs 86.2%; excluding truncated n=145 86.2% vs 86.2%; finish=length 0 vs 0
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): n/a
validity: items 145/300, fp8 below 70%: none, noise floor reported: False

compared on common tests only; dropped: codeedit
