# compare nvfp4 (reference) vs nvfp4: FAIL

G1 composite: n=110 delta -0.91 pp, lower bound -4.39 (need >= -5.0) pass
G2 needle: n=30 delta -3.33 pp, lower -13.33 (need >= -10.0), discordant 2/1 (worse/better), exact p_loss 0.500 FAIL
G2 crossfile: n=80 delta +0.00 pp, lower -2.50 (need >= -10.0), discordant 1/1 (worse/better), exact p_loss 0.750 pass
operational split (pairs where neither reply is finish=length; reported, not in verdict): G1 n=110 delta -0.91 pp, lower -4.39 pass
  G2 needle: n=30 delta -3.33 pp, lower -13.33 discordant 2/1 (worse/better) FAIL
  G2 crossfile: n=80 delta +0.00 pp, lower -2.50 discordant 1/1 (worse/better) pass
T finish=length rate (in verdict): prompts n=90, 0.0% vs 0.0%, delta +0.00 pp, lower +0.00, upper +0.00 (pass if upper <= +2.0, FAIL if lower > +2.0) pass
S semantic tool-call validity: n/a
U unintended modification rate: n/a
A instruction adherence: n=90 clusters 90, delta -2.22 pp, lower -5.56, upper +0.00 (pass if lower >= -5.0, FAIL if upper < -5.0) INCONCLUSIVE
tri-state: pass / FAIL / INCONCLUSIVE; a non-significant loss is INCONCLUSIVE, never pass; any FAIL fails the verdict, any INCONCLUSIVE among T, S, U, A makes it INCONCLUSIVE
G3 contradiction: n/a
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): nvfp4 0 {}, nvfp4 0 {}
  crossfile: all n=80 98.8% vs 98.8%; excluding truncated n=80 98.8% vs 98.8%; finish=length 0 vs 0
  needle: all n=30 93.3% vs 90.0%; excluding truncated n=30 93.3% vs 90.0%; finish=length 0 vs 0
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): n/a
validity: items 110/300, fp8 below 70%: none, noise floor reported: False

compared on common tests only; dropped: codeedit, toolcall
