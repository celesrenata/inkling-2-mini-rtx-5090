# compare fp8 (reference) vs k8v4: FAIL

G1 composite: n=339 delta -2.06 pp, lower bound -5.31 (need >= -5.0) FAIL
G2 needle: n=57 delta +1.75 pp, lower -14.04 (need >= -10.0), discordant 5/6 (worse/better), exact p_loss 0.726 FAIL
G2 crossfile: n=120 delta -1.67 pp, lower -5.83 (need >= -10.0), discordant 5/3 (worse/better), exact p_loss 0.363 pass
G2 contradiction: n=72 delta -1.39 pp, lower -4.17 (need >= -10.0), discordant 1/0 (worse/better), exact p_loss 0.500 pass
G2 toolcall: n=60 delta -8.33 pp, lower -15.00 (need >= -10.0), discordant 6/1 (worse/better), exact p_loss 0.062 FAIL
G2 codeedit: n=30 delta +0.00 pp, lower -6.67 (need >= -10.0), discordant 1/1 (worse/better), exact p_loss 0.750 pass
operational split (pairs where neither reply is finish=length; reported, not in verdict): G1 n=326 delta -3.07 pp, lower -5.03 FAIL
  G2 needle: n=48 delta -4.17 pp, lower -8.33 discordant 2/0 (worse/better) pass
  G2 crossfile: n=116 delta -1.72 pp, lower -4.31 discordant 3/1 (worse/better) pass
  G2 contradiction: n=72 delta -1.39 pp, lower -4.17 discordant 1/0 (worse/better) pass
  G2 toolcall: n=60 delta -8.33 pp, lower -15.00 discordant 6/1 (worse/better) FAIL
  G2 codeedit: n=30 delta +0.00 pp, lower -6.67 discordant 1/1 (worse/better) pass
T finish=length rate (PROPOSAL, not in verdict): prompts n=317, 1.3% vs 0.9%, delta -0.32 pp, upper bound +0.95 (need <= +2.0) pass
G3 contradiction: recall lower +0.00 (>= -10.0), FP upper +0.69 (<= +10.0) pass
retention (reported, not gated): n=48 delta +0.00 pp, lower +0.00
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): fp8 8 {'crossfile': 2, 'needle': 6}, k8v4 5 {'crossfile': 2, 'needle': 3}
  codeedit: all n=30 96.7% vs 96.7%; excluding truncated n=30 96.7% vs 96.7%; finish=length 0 vs 0
  contradiction: all n=72 100.0% vs 98.6%; excluding truncated n=72 100.0% vs 98.6%; finish=length 0 vs 0
  crossfile: all n=120 97.5% vs 95.8%; excluding truncated n=116 99.1% vs 97.4%; finish=length 2 vs 2
  needle: all n=57 89.5% vs 91.2%; excluding truncated n=48 100.0% vs 95.8%; finish=length 6 vs 3
  retention: all n=48 97.9% vs 97.9%; excluding truncated n=48 97.9% vs 97.9%; finish=length 0 vs 0
  toolcall: all n=60 85.0% vs 76.7%; excluding truncated n=60 85.0% vs 76.7%; finish=length 0 vs 0
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): pass
  ctx 32K: KLD 0.00481 top-1 0.9886
  ctx 64K: KLD 0.00743 top-1 0.9893
  ctx 128K: KLD 0.00371 top-1 0.9909
  ctx 256K: KLD 0.00604 top-1 0.9915
  KLD growth 1.25x
  fp8 rerun floor ctx 32K: KLD 0.00000 top-1 1.0000
  fp8 rerun floor ctx 64K: KLD 0.00000 top-1 1.0000
  fp8 rerun floor ctx 128K: KLD 0.00000 top-1 1.0000
  fp8 rerun floor ctx 256K: KLD 0.00000 top-1 1.0000
validity: items 339/300, fp8 below 70%: none, noise floor reported: True
