# RATFIRE II: quick weight-quality screen (2026-11-30 ~02:50-03:01 PST)

Method: `basalt-bench --quality 100 --kld-base inkling2-bf16-base.kld -- --kv nvfp4` (wikitext, 100 chunks, 25,500 rows, T=1), the same harness as `ultra-context.md`, on the IQ+RATFIRE engine build, NVFP4 KV writer f6 reader d1. The base `.kld` is the official experts dequantized to BF16, so every row is the distance from the official model, and the native row already includes NVFP4 KV noise. No drafter involved (this scores the target). Raw output: `results/ratfire2/quality-1/`. Driver: `tools/ratfire2/quality-window.sh`.

| pack | KLD mean | median | p99 | max | top-1 agreement | PPL (base 7.0633) |
|---|---|---|---|---|---|---|
| N native (control) | 0.00659 | 0.00280 | 0.0567 | 2.27 | 96.47% | 7.0741 |
| A-mse (all-NVFP4 experts, MXFP8 layers 20-23 requantized, native dense) | **0.00817** | 0.00395 | 0.0666 | 2.22 | **96.01%** | 7.0781 |
| G2 (IQ3_S experts, native dense/head) | 0.04056 | 0.01854 | 0.3803 | 4.04 | 91.62% | 7.2676 |
| G1 (IQ3_S experts, ISTA dense/head) | 0.04170 | 0.01928 | 0.3951 | 4.55 | 91.53% | 7.2848 |
The control reproduces the earlier native figures (0.00665, 96.43%), so the harness and engine behave as before.

## Reading
1. **A-mse costs little on this screen:** KLD +24% over native (0.00817 vs 0.00659), top-1 -0.46 pp, PPL +0.004. For 1.78 GiB of VRAM and no kernel change this is the cheapest recovery so far. It is a screen, not a verdict: wikitext KLD says nothing about tool calls or long-context behavior, and layers 20-23 may matter more there than average.
2. **The IQ3_S pack is far from native regardless of dense weights:** KLD 6.2x native, p99 6.7x, top-1 -4.9 pp. Restoring the native dense and output head (G2 vs G1) lowers KLD by only 2.7% (0.0417 to 0.0406). The damage is in the expert quantization, so a native-dense graft is not the lever, and the 110-tensor hybrid does not repair it.
3. This matches the early-divergence result in doc 04 (IQ outputs differ from native by about the 9th character) and the earlier 0.04237 measurement, now on the newer engine with the native drafter pack.
4. Because the native drafter keeps acceptance near 0.62-0.64, speculation is not what degrades IQ3_S; the target distribution is.

## Consequences for the plan
- IQ3_S as a whole-pack replacement is not a viable primary profile on this evidence. The remaining IQ value is selective: a layer-level mix where the IQ layers are the ones that tolerate it. That needs per-layer sensitivity (restore one layer at a time to native and read KLD), which is a cheap screen: the pack builder and this driver already do it, about 2.5 min of GPU per candidate.
- A-mse goes forward to the targeted coding fixtures. A-amax6 (14% higher weight error) was not scored; the mse rule is strictly better in weight space.
- Throughput work on the IQ kernels is worth doing only if a selective mix clears the quality bar, since the full IQ pack does not.

## Time accounting
One window, 644 s with production stopped (four 2.5-3 min jobs, restore 7 s, verified healthy and identity-equal). An earlier launch was refused by the start-limit guard, and one failed preflight triggered a stray restore (a bug, fixed: the restore trap is now armed only after the window directory is valid). That stray restore was one extra production restart (a few seconds of downtime).
