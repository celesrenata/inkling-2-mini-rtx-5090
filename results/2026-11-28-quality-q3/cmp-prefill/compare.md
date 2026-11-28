# compare nvfp4 (reference) vs nvfp4: FAIL

G1 composite: n=404 delta +2.72 pp, lower bound -0.26 (need >= -5.0) pass
G2 needle: n=128 delta +7.03 pp, lower +0.00 (need >= -10.0), discordant 0/9 (worse/better), exact p_loss 1.000 pass
G2 crossfile: n=120 delta +2.50 pp, lower -1.67 (need >= -10.0), discordant 4/7 (worse/better), exact p_loss 0.887 pass
G2 contradiction: n=72 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 toolcall: n=60 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 codeedit: n=24 delta -4.17 pp, lower -12.50 (need >= -10.0), discordant 1/0 (worse/better), exact p_loss 0.500 FAIL
G3 contradiction: recall lower +0.00 (>= -10.0), FP upper +0.00 (<= +10.0) pass
retention (reported, not gated): n=48 delta +2.08 pp, lower +0.00
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): nvfp4 20 {'crossfile': 4, 'needle': 16}, nvfp4 11 {'codeedit': 1, 'crossfile': 2, 'needle': 8}
  codeedit: all n=24 100.0% vs 95.8%; excluding truncated n=23 100.0% vs 100.0%; finish=length 0 vs 1
  contradiction: all n=72 100.0% vs 100.0%; excluding truncated n=72 100.0% vs 100.0%; finish=length 0 vs 0
  crossfile: all n=120 92.5% vs 95.0%; excluding truncated n=114 96.5% vs 97.4%; finish=length 4 vs 2
  needle: all n=128 85.9% vs 93.0%; excluding truncated n=112 98.2% vs 99.1%; finish=length 16 vs 8
  retention: all n=48 97.9% vs 100.0%; excluding truncated n=48 97.9% vs 100.0%; finish=length 0 vs 0
  toolcall: all n=60 100.0% vs 100.0%; excluding truncated n=60 100.0% vs 100.0%; finish=length 0 vs 0
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): pass
  ctx 32K: KLD 0.00875 top-1 0.9863
  ctx 64K: KLD 0.00829 top-1 0.9867
  ctx 128K: KLD 0.00488 top-1 0.9902
  ctx 256K: KLD 0.00776 top-1 0.9883
  KLD growth 0.89x
validity: items 404/300, fp8 below 70%: none, noise floor reported: False
capacity_refused (excluded): 3
