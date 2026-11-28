# compare fp8 (reference) vs nvfp4: INCONCLUSIVE

G1 composite: n=0 delta +nan pp, lower bound +nan (need >= -5.0) n/a
G3 contradiction: n/a
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): fp8 0 {}, nvfp4 0 {}
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): pass
  ctx 32K: KLD 0.00623 top-1 0.9883
  ctx 128K: KLD 0.00528 top-1 0.9899
  ctx 256K: KLD 0.00956 top-1 0.9909
  KLD growth 1.54x
validity: items 0/300, fp8 below 70%: none, noise floor reported: False
