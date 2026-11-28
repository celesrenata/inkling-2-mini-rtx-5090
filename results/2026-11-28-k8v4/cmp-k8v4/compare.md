# compare fp8 (reference) vs k8v4: FAIL

G1 composite: n=404 delta -0.25 pp, lower bound -4.96 (need >= -5.0) pass
G2 needle: n=128 delta +0.78 pp, lower -12.50 (need >= -10.0), discordant 8/9 (worse/better), exact p_loss 0.685 FAIL
G2 crossfile: n=120 delta -0.83 pp, lower -4.17 (need >= -10.0), discordant 4/3 (worse/better), exact p_loss 0.500 pass
G2 contradiction: n=72 delta -1.39 pp, lower -4.17 (need >= -10.0), discordant 1/0 (worse/better), exact p_loss 0.500 pass
G2 toolcall: n=60 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 codeedit: n=24 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G3 contradiction: recall lower +0.00 (>= -10.0), FP upper +0.69 (<= +10.0) pass
retention (reported, not gated): n=48 delta +0.00 pp, lower +0.00
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): fp8 18 {'crossfile': 2, 'needle': 16}, k8v4 17 {'crossfile': 1, 'needle': 16}
  codeedit: all n=24 100.0% vs 100.0%; excluding truncated n=24 100.0% vs 100.0%; finish=length 0 vs 0
  contradiction: all n=72 100.0% vs 98.6%; excluding truncated n=72 100.0% vs 98.6%; finish=length 0 vs 0
  crossfile: all n=120 96.7% vs 95.8%; excluding truncated n=117 98.3% vs 97.4%; finish=length 2 vs 1
  needle: all n=128 86.7% vs 87.5%; excluding truncated n=104 99.0% vs 100.0%; finish=length 16 vs 16
  retention: all n=48 97.9% vs 97.9%; excluding truncated n=48 97.9% vs 97.9%; finish=length 0 vs 0
  toolcall: all n=60 100.0% vs 100.0%; excluding truncated n=60 100.0% vs 100.0%; finish=length 0 vs 0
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
validity: items 404/300, fp8 below 70%: none, noise floor reported: True
capacity_refused (excluded): 3
