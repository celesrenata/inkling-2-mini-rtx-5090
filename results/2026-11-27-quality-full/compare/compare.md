# compare fp8 (reference) vs nvfp4: FAIL

G1 composite: n=404 delta -1.49 pp, lower bound -7.83 (need >= -5.0) FAIL
G2 needle: n=128 delta -0.78 pp, lower -20.31 (need >= -10.0), discordant 17/16 (worse/better), exact p_loss 0.500 FAIL
G2 crossfile: n=120 delta -4.17 pp, lower -8.33 (need >= -10.0), discordant 8/3 (worse/better), exact p_loss 0.113 pass
G2 contradiction: n=72 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 toolcall: n=60 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 codeedit: n=24 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G3 contradiction: recall lower +0.00 (>= -10.0), FP upper +0.00 (<= +10.0) pass
retention (reported, not gated): n=48 delta +0.00 pp, lower +0.00
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): fp8 18 {'crossfile': 2, 'needle': 16}, nvfp4 20 {'crossfile': 4, 'needle': 16}
  codeedit: all n=24 100.0% vs 100.0%; excluding truncated n=24 100.0% vs 100.0%; finish=length 0 vs 0
  contradiction: all n=72 100.0% vs 100.0%; excluding truncated n=72 100.0% vs 100.0%; finish=length 0 vs 0
  crossfile: all n=120 96.7% vs 92.5%; excluding truncated n=114 98.2% vs 96.5%; finish=length 2 vs 4
  needle: all n=128 86.7% vs 85.9%; excluding truncated n=96 99.0% vs 99.0%; finish=length 16 vs 16
  retention: all n=48 97.9% vs 97.9%; excluding truncated n=48 97.9% vs 97.9%; finish=length 0 vs 0
  toolcall: all n=60 100.0% vs 100.0%; excluding truncated n=60 100.0% vs 100.0%; finish=length 0 vs 0
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): FAIL
  ctx 32K: KLD 0.00636 top-1 0.9883
  ctx 64K: KLD 0.00862 top-1 0.9844
  ctx 128K: KLD 0.00509 top-1 0.9873
  ctx 256K: KLD 0.01002 top-1 0.9886
  KLD growth 1.58x
  fp8 rerun floor ctx 32K: KLD 0.00000 top-1 1.0000
  fp8 rerun floor ctx 64K: KLD 0.00000 top-1 1.0000
  fp8 rerun floor ctx 128K: KLD 0.00000 top-1 1.0000
  fp8 rerun floor ctx 256K: KLD 0.00000 top-1 1.0000
validity: items 404/300, fp8 below 70%: none, noise floor reported: True
capacity_refused (excluded): 3
