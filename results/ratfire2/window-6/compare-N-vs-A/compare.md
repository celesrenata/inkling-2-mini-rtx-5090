# compare nvfp4 (reference) vs nvfp4: INCONCLUSIVE

G1 composite: n=200 delta -1.00 pp, lower bound -3.57 (need >= -5.0) pass
G2 needle: n=30 delta +0.00 pp, lower -6.67 (need >= -10.0), discordant 1/1 (worse/better), exact p_loss 0.750 pass
G2 crossfile: n=80 delta -1.25 pp, lower -5.00 (need >= -10.0), discordant 2/1 (worse/better), exact p_loss 0.500 pass
G2 toolcall: n=60 delta -1.67 pp, lower -8.33 (need >= -10.0), discordant 3/2 (worse/better), exact p_loss 0.500 pass
G2 codeedit: n=30 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
operational split (pairs where neither reply is finish=length; reported, not in verdict): G1 n=200 delta -1.00 pp, lower -3.57 pass
  G2 needle: n=30 delta +0.00 pp, lower -6.67 discordant 1/1 (worse/better) pass
  G2 crossfile: n=80 delta -1.25 pp, lower -5.00 discordant 2/1 (worse/better) pass
  G2 toolcall: n=60 delta -1.67 pp, lower -8.33 discordant 3/2 (worse/better) pass
  G2 codeedit: n=30 delta +0.00 pp, lower +0.00 discordant 0/0 (worse/better) pass
T finish=length rate (in verdict): prompts n=180, 0.0% vs 0.0%, delta +0.00 pp, lower +0.00, upper +0.00 (pass if upper <= +2.0, FAIL if lower > +2.0) pass
S semantic tool-call validity: n=60 clusters 60, delta -1.67 pp, lower -8.33, upper +5.00 (pass if lower >= -5.0, FAIL if upper < -5.0) INCONCLUSIVE
U unintended modification rate: n=30 clusters 30, delta +3.33 pp, lower -6.67, upper +13.33 (pass if upper <= +5.0, FAIL if lower > +5.0) INCONCLUSIVE
A instruction adherence: n=180 clusters 180, delta +1.11 pp, lower -0.56, upper +2.78 (pass if lower >= -5.0, FAIL if upper < -5.0) pass
tri-state: pass / FAIL / INCONCLUSIVE; a non-significant loss is INCONCLUSIVE, never pass; any FAIL fails the verdict, any INCONCLUSIVE among T, S, U, A makes it INCONCLUSIVE
G3 contradiction: n/a
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): nvfp4 0 {}, nvfp4 0 {}
  codeedit: all n=30 100.0% vs 100.0%; excluding truncated n=30 100.0% vs 100.0%; finish=length 0 vs 0
  crossfile: all n=80 98.8% vs 97.5%; excluding truncated n=80 98.8% vs 97.5%; finish=length 0 vs 0
  needle: all n=30 93.3% vs 93.3%; excluding truncated n=30 93.3% vs 93.3%; finish=length 0 vs 0
  toolcall: all n=60 80.0% vs 78.3%; excluding truncated n=60 80.0% vs 78.3%; finish=length 0 vs 0
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): n/a
validity: items 200/300, fp8 below 70%: none, noise floor reported: False
