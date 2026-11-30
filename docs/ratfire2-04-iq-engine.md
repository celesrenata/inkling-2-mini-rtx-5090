# RATFIRE II: IQ kernels on the RATFIRE engine, window 2 (2026-11-30 02:38-02:41 PST)

## The combined engine
`patches-ratfire-iq/` rebases `patches-ultra/0101-0104` and `patches-iq/0201-0202` onto the production series (flake attr `basalt-ratfire-iq`, store path `/nix/store/x954bpfm...-basalt-inkling2-ratfire-iq-0.5.7`). Two conflicts, both mechanical (one changed line in `split_spec`, one moved CMake block); see its README. Built off-GPU before the window. The `-tests` build (IQ parity tests, `inkling2_experts_iq_parity`) was still compiling at window time.
Control: the native pack on this engine (`n1b`) matches production N1: byte-identical output in 28 of 30 requests (the other two are the known batch-composition near ties), same throughput. The rebase did not change the native path.

## Window 2 (n1b, g2, g1; 178 s window, restore 7 s, production restored and verified)
Same fixtures as window 1 (greedy, 16 Ki contexts, 3 turns). Aggregate tok/s:
| cell | N1 live | n1b (control) | A-mse | G2 (IQ3_S, native dense) | G1 (IQ3_S, ISTA dense) |
|---|---|---|---|---|---|
| 1x coding | 332 | 332 | 348 | 252 | 284 |
| 1x struct | 313 | 327 | 323 | 295 | 290 |
| 4x coding | 579 | 550 | 592 | 466 | 465 |
| 4x struct | 642 | 638 | 644 | 559 | 578 |
From the engine's done lines (generation phase only; prefill separate), requests with output:
| config | decode tok/s | drafts accepted / offered | prefill tok/s (prompts > 2k) |
|---|---|---|---|
| n1b | 395 | 1,346 / 2,071 = 0.650 | 18,467 |
| A-mse | 433 | 1,510 / 2,251 = 0.671 | 18,421 |
| G2 | 360 | 1,509 / 2,448 = 0.616 | 11,895 |
| G1 | 362 | 1,444 / 2,267 = 0.637 | 11,900 |
Generated text differs between configs, so decode tok/s is indicative; the control row shows run-to-run agreement at this fixture size.

## What this says
1. **GSQ-RCO IQ3_S with the native DSpark drafter works end to end** on the RATFIRE engine: 0 errors in 60 requests, all four cells, 4 concurrent slots. The graft and the rebase are functional.
2. **The native drafter transfers.** Acceptance falls 0.650 to 0.616 (G2) or 0.637 (G1): 2-5% relative. Acceptance is not what limits the IQ packs.
3. **The IQ kernels are the limit, not acceptance.** The packs read about a third fewer expert bytes per token (CPU model: 19.7 vs 29.2 GiB per full pass), yet decode is 9% slower than native (360 vs 395 tok/s) and prefill 36% slower (11.9k vs 18.5k tok/s). The IQ expert path is currently less effective per byte than the native NVFP4 path by roughly 1.5x. That gap is the opportunity: at native efficiency the same bytes would give a decode gain of about a third (upper bound; not measured).
4. **Native dense did not help decode or acceptance** (G2 vs G1: decode equal, acceptance 0.616 vs 0.637, 1x coding worse). Whether it helps quality is a separate question (below).
5. **Early divergence from native under greedy decoding:** G2 and G1 match native byte for byte in 0 and 1 of 30 requests with median first difference at character 9, against 9 of 30 and a median near 100 for A-mse. IQ3_S changes the distribution a lot, consistent with the earlier KLD (0.042 vs 0.007). Divergence is not a quality score, but it means no IQ pack can replace native without the targeted coding checks.
6. **A-mse is the only variant that currently gains:** same kernels, 1.78 GiB freed, throughput equal or slightly higher, acceptance not lower. Its quality is unmeasured.

## IQ kernel resources (this build, `cuobjdump --dump-resource-usage`, no local-memory spills reported)
Gate/up Small (8 entries, chunk 64, 3 stages): IQ2_XXS 165 regs, IQ2_XS 158, IQ3_XXS 167, IQ1_S 233 (18 KB shared), IQ3_S 194, IQ2_S 162 (9.9 KB). Gate/up Mid (16 entries, chunk 128, 2 stages): 128 regs each (capped). Down: IQ4_NL 103/121, Q2_0 88/103. At 194-233 registers a block of 128 threads fits fewer than the native kernels' occupancy; the Mid variants sit at the 128-register cap. These are resource facts, not a profile: effective bandwidth and stall reasons need Nsight Compute on the IQ gate/up and down kernels (next GPU window, `tools/ratfire-ncu-up.sh`).

## Next
- Profile the IQ kernels (bandwidth fraction, stall reasons, per-type time) on G2 in one bounded window.
- Quality screen before more kernel work: KLD of A-mse, G1, G2 against native on the wikitext fixture, then the targeted coding fixtures. Without it the throughput numbers above rank candidates only on speed.
- Offline repacking and contiguous-run staging for the IQ blobs (RATFIRE 0037 lesson) once the profile names the limiter.
