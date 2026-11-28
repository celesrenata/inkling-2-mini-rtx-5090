# compare fp8 (reference) vs nvfp4: FAIL

G1 composite: n=404 delta -0.74 pp, lower bound -5.54 (need >= -5.0) FAIL
G2 needle: n=128 delta +0.00 pp, lower -13.28 (need >= -10.0), discordant 9/9 (worse/better), exact p_loss 0.593 FAIL
G2 crossfile: n=120 delta -2.50 pp, lower -6.67 (need >= -10.0), discordant 7/4 (worse/better), exact p_loss 0.274 pass
G2 contradiction: n=72 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 toolcall: n=60 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 codeedit: n=24 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G3 contradiction: recall lower +0.00 (>= -10.0), FP upper +0.00 (<= +10.0) pass
retention (reported, not gated): n=48 delta -2.08 pp, lower -6.25
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): fp8 18 {'crossfile': 2, 'needle': 16}, nvfp4 21 {'crossfile': 5, 'needle': 16}
  codeedit: all n=24 100.0% vs 100.0%; excluding truncated n=24 100.0% vs 100.0%; finish=length 0 vs 0
  contradiction: all n=72 100.0% vs 100.0%; excluding truncated n=72 100.0% vs 100.0%; finish=length 0 vs 0
  crossfile: all n=120 96.7% vs 94.2%; excluding truncated n=113 98.2% vs 98.2%; finish=length 2 vs 5
  needle: all n=128 86.7% vs 86.7%; excluding truncated n=104 99.0% vs 99.0%; finish=length 16 vs 16
  retention: all n=48 97.9% vs 95.8%; excluding truncated n=48 97.9% vs 95.8%; finish=length 0 vs 0
  toolcall: all n=60 100.0% vs 100.0%; excluding truncated n=60 100.0% vs 100.0%; finish=length 0 vs 0
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): pass
  ctx 32K: KLD 0.00623 top-1 0.9883
  ctx 64K: KLD 0.00797 top-1 0.9857
  ctx 128K: KLD 0.00528 top-1 0.9899
  ctx 256K: KLD 0.00956 top-1 0.9909
  KLD growth 1.54x
  fp8 rerun floor ctx 32K: KLD 0.00000 top-1 1.0000
  fp8 rerun floor ctx 64K: KLD 0.00000 top-1 1.0000
  fp8 rerun floor ctx 128K: KLD 0.00000 top-1 1.0000
  fp8 rerun floor ctx 256K: KLD 0.00000 top-1 1.0000
validity: items 404/300, fp8 below 70%: none, noise floor reported: True
capacity_refused (excluded): 3
