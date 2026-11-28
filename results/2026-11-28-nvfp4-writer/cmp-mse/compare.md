# compare fp8 (reference) vs nvfp4: FAIL

G1 composite: n=0 delta +nan pp, lower bound +nan (need >= -5.0) n/a
G3 contradiction: n/a
finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): fp8 0 {}, nvfp4 0 {}
G4 teacher-forced (need mean KLD <= 0.01, top-1 >= 0.95, KLD growth <= 2.0x): FAIL
  ctx 32K: KLD 0.00663 top-1 0.9873
  ctx 128K: KLD 0.00546 top-1 0.9870
  ctx 256K: KLD 0.01022 top-1 0.9889
  KLD growth 1.54x
validity: items 0/300, fp8 below 70%: none, noise floor reported: False
