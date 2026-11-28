# compare fp8 (reference) vs nvfp4: SMOKE: no verdict

G1 composite: n=64 delta -10.94 pp, lower bound -30.77 (need >= -5.0) FAIL
G2 needle: n=32 delta -21.88 pp, lower -71.88 (need >= -10.0), discordant 8/1 (worse/better), exact p_loss 0.020 FAIL
G2 crossfile: n=10 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 contradiction: n=8 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 toolcall: n=8 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 codeedit: n=6 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G3 contradiction: recall lower +0.00 (>= -10.0), FP upper +0.00 (<= +10.0) pass
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): pass
  ctx 32K: {'capacity_refused': True}
validity: items 64/300, fp8 below 70%: none, noise floor reported: False
