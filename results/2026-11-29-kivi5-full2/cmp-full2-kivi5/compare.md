# compare fp8 (reference) vs kivi5: FAIL

G1 composite: n=339 delta -2.06 pp, lower bound -4.32 (need >= -5.0) pass
G2 needle: n=57 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 crossfile: n=120 delta -5.83 pp, lower -10.00 (need >= -10.0), discordant 9/2 (worse/better), exact p_loss 0.033 pass
G2 contradiction: n=72 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 toolcall: n=60 delta +1.67 pp, lower -5.00 (need >= -10.0), discordant 3/4 (worse/better), exact p_loss 0.773 pass
G2 codeedit: n=30 delta -3.33 pp, lower -13.33 (need >= -10.0), discordant 2/1 (worse/better), exact p_loss 0.500 FAIL
operational split (pairs where neither reply is finish=length; reported, not in verdict): G1 n=326 delta -1.23 pp, lower -3.14 pass
  G2 needle: n=51 delta +0.00 pp, lower +0.00 discordant 0/0 (worse/better) pass
  G2 crossfile: n=115 delta -5.22 pp, lower -8.70 discordant 6/0 (worse/better) pass
  G2 contradiction: n=72 delta +0.00 pp, lower +0.00 discordant 0/0 (worse/better) pass
  G2 toolcall: n=59 delta +3.39 pp, lower -3.39 discordant 2/4 (worse/better) pass
  G2 codeedit: n=29 delta +0.00 pp, lower -6.90 discordant 1/1 (worse/better) pass
T finish=length rate (PROPOSAL, not in verdict): prompts n=317, 1.3% vs 2.2%, delta +0.95 pp, upper bound +2.52 (need <= +2.0) FAIL
G3 contradiction: recall lower +0.00 (>= -10.0), FP upper +0.00 (<= +10.0) pass
retention (reported, not gated): n=48 delta +2.08 pp, lower +0.00
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): fp8 8 {'crossfile': 2, 'needle': 6}, kivi5 11 {'codeedit': 1, 'crossfile': 3, 'needle': 6, 'toolcall': 1}
  codeedit: all n=30 96.7% vs 93.3%; excluding truncated n=29 96.6% vs 96.6%; finish=length 0 vs 1
  contradiction: all n=72 100.0% vs 100.0%; excluding truncated n=72 100.0% vs 100.0%; finish=length 0 vs 0
  crossfile: all n=120 97.5% vs 91.7%; excluding truncated n=115 99.1% vs 93.9%; finish=length 2 vs 3
  needle: all n=57 89.5% vs 89.5%; excluding truncated n=51 100.0% vs 100.0%; finish=length 6 vs 6
  retention: all n=48 97.9% vs 100.0%; excluding truncated n=48 97.9% vs 100.0%; finish=length 0 vs 0
  toolcall: all n=60 85.0% vs 86.7%; excluding truncated n=59 84.7% vs 88.1%; finish=length 0 vs 1
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): pass
  ctx 32K: KLD 0.00548 top-1 0.9889
  ctx 64K: KLD 0.00782 top-1 0.9876
  ctx 128K: KLD 0.00418 top-1 0.9912
  ctx 256K: KLD 0.00430 top-1 0.9902
  KLD growth 0.79x
  fp8 rerun floor ctx 32K: KLD 0.00000 top-1 1.0000
  fp8 rerun floor ctx 64K: KLD 0.00000 top-1 1.0000
  fp8 rerun floor ctx 128K: KLD 0.00000 top-1 1.0000
  fp8 rerun floor ctx 256K: KLD 0.00000 top-1 1.0000
validity: items 339/300, fp8 below 70%: none, noise floor reported: True
