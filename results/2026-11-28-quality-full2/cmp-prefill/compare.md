# compare nvfp4 (reference) vs nvfp4: FAIL

G1 composite: n=339 delta +0.29 pp, lower bound -2.39 (need >= -5.0) pass
G2 needle: n=57 delta +5.26 pp, lower -1.75 (need >= -10.0), discordant 1/4 (worse/better), exact p_loss 0.969 pass
G2 crossfile: n=120 delta +0.83 pp, lower -3.33 (need >= -10.0), discordant 4/5 (worse/better), exact p_loss 0.746 pass
G2 contradiction: n=72 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 toolcall: n=60 delta -5.00 pp, lower -13.33 (need >= -10.0), discordant 7/4 (worse/better), exact p_loss 0.274 FAIL
G2 codeedit: n=30 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
operational split (pairs where neither reply is finish=length; reported, not in verdict): G1 n=332 delta -1.20 pp, lower -3.33 pass
  G2 needle: n=54 delta +0.00 pp, lower -3.70 discordant 1/1 (worse/better) pass
  G2 crossfile: n=117 delta -0.85 pp, lower -4.27 discordant 4/3 (worse/better) pass
  G2 contradiction: n=72 delta +0.00 pp, lower +0.00 discordant 0/0 (worse/better) pass
  G2 toolcall: n=59 delta -5.08 pp, lower -13.56 discordant 7/4 (worse/better) FAIL
  G2 codeedit: n=30 delta +0.00 pp, lower +0.00 discordant 0/0 (worse/better) pass
T finish=length rate (PROPOSAL, not in verdict): prompts n=317, 1.6% vs 0.0%, delta -1.58 pp, upper bound -0.63 (need <= +2.0) pass
G3 contradiction: recall lower +0.00 (>= -10.0), FP upper +0.00 (<= +10.0) pass
retention (reported, not gated): n=48 delta +2.08 pp, lower +0.00
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): nvfp4 7 {'crossfile': 3, 'needle': 3, 'toolcall': 1}, nvfp4 0 {}
  codeedit: all n=30 96.7% vs 96.7%; excluding truncated n=30 96.7% vs 96.7%; finish=length 0 vs 0
  contradiction: all n=72 100.0% vs 100.0%; excluding truncated n=72 100.0% vs 100.0%; finish=length 0 vs 0
  crossfile: all n=120 94.2% vs 95.0%; excluding truncated n=117 96.6% vs 95.7%; finish=length 3 vs 0
  needle: all n=57 87.7% vs 93.0%; excluding truncated n=54 92.6% vs 92.6%; finish=length 3 vs 0
  retention: all n=48 97.9% vs 100.0%; excluding truncated n=48 97.9% vs 100.0%; finish=length 0 vs 0
  toolcall: all n=60 83.3% vs 78.3%; excluding truncated n=59 84.7% vs 79.7%; finish=length 1 vs 0
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): pass
  ctx 32K: KLD 0.00875 top-1 0.9863
  ctx 64K: KLD 0.00829 top-1 0.9867
  ctx 128K: KLD 0.00488 top-1 0.9902
  ctx 256K: KLD 0.00776 top-1 0.9883
  KLD growth 0.89x
validity: items 339/300, fp8 below 70%: none, noise floor reported: False
