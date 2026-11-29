# compare fp8 (reference) vs fp8: INCONCLUSIVE

G1 composite: n=339 delta +0.00 pp, lower bound +0.00 (need >= -5.0) pass
G2 needle: n=57 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 crossfile: n=120 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 contradiction: n=72 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 toolcall: n=60 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
G2 codeedit: n=30 delta +0.00 pp, lower +0.00 (need >= -10.0), discordant 0/0 (worse/better), exact p_loss 1.000 pass
operational split (pairs where neither reply is finish=length; reported, not in verdict): G1 n=331 delta +0.00 pp, lower +0.00 pass
  G2 needle: n=51 delta +0.00 pp, lower +0.00 discordant 0/0 (worse/better) pass
  G2 crossfile: n=118 delta +0.00 pp, lower +0.00 discordant 0/0 (worse/better) pass
  G2 contradiction: n=72 delta +0.00 pp, lower +0.00 discordant 0/0 (worse/better) pass
  G2 toolcall: n=60 delta +0.00 pp, lower +0.00 discordant 0/0 (worse/better) pass
  G2 codeedit: n=30 delta +0.00 pp, lower +0.00 discordant 0/0 (worse/better) pass
T finish=length rate (PROPOSAL, not in verdict): prompts n=317, 1.3% vs 1.3%, delta +0.00 pp, upper bound +0.00 (need <= +2.0) pass
G3 contradiction: recall lower +0.00 (>= -10.0), FP upper +0.00 (<= +10.0) pass
retention (reported, not gated): n=48 delta +0.00 pp, lower +0.00
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): fp8 8 {'crossfile': 2, 'needle': 6}, fp8 8 {'crossfile': 2, 'needle': 6}
  codeedit: all n=30 96.7% vs 96.7%; excluding truncated n=30 96.7% vs 96.7%; finish=length 0 vs 0
  contradiction: all n=72 100.0% vs 100.0%; excluding truncated n=72 100.0% vs 100.0%; finish=length 0 vs 0
  crossfile: all n=120 97.5% vs 97.5%; excluding truncated n=118 99.2% vs 99.2%; finish=length 2 vs 2
  needle: all n=57 89.5% vs 89.5%; excluding truncated n=51 100.0% vs 100.0%; finish=length 6 vs 6
  retention: all n=48 97.9% vs 97.9%; excluding truncated n=48 97.9% vs 97.9%; finish=length 0 vs 0
  toolcall: all n=60 85.0% vs 85.0%; excluding truncated n=60 85.0% vs 85.0%; finish=length 0 vs 0
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): pass
  ctx 32K: KLD 0.00000 top-1 1.0000
  ctx 64K: KLD 0.00000 top-1 1.0000
  ctx 128K: KLD 0.00000 top-1 1.0000
  ctx 256K: KLD 0.00000 top-1 1.0000
  KLD growth infx
validity: items 339/300, fp8 below 70%: none, noise floor reported: False
