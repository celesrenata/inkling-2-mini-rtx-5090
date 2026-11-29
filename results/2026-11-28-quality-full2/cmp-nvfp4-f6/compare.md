# compare fp8 (reference) vs nvfp4: PASS

G1 composite: n=339 delta -1.47 pp, lower bound -4.28 (need >= -5.0) pass
G2 needle: n=57 delta +7.02 pp, lower -1.75 (need >= -10.0), discordant 1/5 (worse/better), exact p_loss 0.984 pass
G2 crossfile: n=120 delta -5.00 pp, lower -10.00 (need >= -10.0), discordant 9/3 (worse/better), exact p_loss 0.073 pass
G2 contradiction: n=72 delta -1.39 pp, lower -4.17 (need >= -10.0), discordant 1/0 (worse/better), exact p_loss 0.500 pass
G2 toolcall: n=60 delta -3.33 pp, lower -10.00 (need >= -10.0), discordant 4/2 (worse/better), exact p_loss 0.344 pass
G2 codeedit: n=30 delta +0.00 pp, lower -6.67 (need >= -10.0), discordant 1/1 (worse/better), exact p_loss 0.750 pass
operational split (pairs where neither reply is finish=length; reported, not in verdict): G1 n=325 delta -2.15 pp, lower -4.15 pass
  G2 needle: n=51 delta -1.96 pp, lower -5.88 discordant 1/0 (worse/better) pass
  G2 crossfile: n=115 delta -4.35 pp, lower -8.70 discordant 6/1 (worse/better) pass
  G2 contradiction: n=72 delta -1.39 pp, lower -4.17 discordant 1/0 (worse/better) pass
  G2 toolcall: n=58 delta -1.72 pp, lower -8.62 discordant 3/2 (worse/better) pass
  G2 codeedit: n=29 delta +3.45 pp, lower +0.00 discordant 0/1 (worse/better) pass
T finish=length rate (PROPOSAL, not in verdict): prompts n=317, 1.3% vs 1.9%, delta +0.63 pp, upper bound +2.21 (need <= +2.0) FAIL
G3 contradiction: recall lower +0.00 (>= -10.0), FP upper +0.69 (<= +10.0) pass
retention (reported, not gated): n=48 delta +0.00 pp, lower +0.00
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): fp8 8 {'crossfile': 2, 'needle': 6}, nvfp4 6 {'codeedit': 1, 'crossfile': 3, 'toolcall': 2}
  codeedit: all n=30 96.7% vs 96.7%; excluding truncated n=29 96.6% vs 100.0%; finish=length 0 vs 1
  contradiction: all n=72 100.0% vs 98.6%; excluding truncated n=72 100.0% vs 98.6%; finish=length 0 vs 0
  crossfile: all n=120 97.5% vs 92.5%; excluding truncated n=115 99.1% vs 94.8%; finish=length 2 vs 3
  needle: all n=57 89.5% vs 96.5%; excluding truncated n=51 100.0% vs 98.0%; finish=length 6 vs 0
  retention: all n=48 97.9% vs 97.9%; excluding truncated n=48 97.9% vs 97.9%; finish=length 0 vs 0
  toolcall: all n=60 85.0% vs 81.7%; excluding truncated n=58 86.2% vs 84.5%; finish=length 0 vs 2
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): pass
  ctx 32K: KLD 0.00651 top-1 0.9863
  ctx 64K: KLD 0.00720 top-1 0.9847
  ctx 128K: KLD 0.00513 top-1 0.9902
  ctx 256K: KLD 0.00735 top-1 0.9880
  KLD growth 1.13x
  fp8 rerun floor ctx 32K: KLD 0.00000 top-1 1.0000
  fp8 rerun floor ctx 64K: KLD 0.00000 top-1 1.0000
  fp8 rerun floor ctx 128K: KLD 0.00000 top-1 1.0000
  fp8 rerun floor ctx 256K: KLD 0.00000 top-1 1.0000
validity: items 339/300, fp8 below 70%: none, noise floor reported: True
