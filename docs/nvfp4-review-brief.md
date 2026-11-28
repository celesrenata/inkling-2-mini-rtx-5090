# Brief for an outside reviewer: NVFP4 attention-KV accuracy on Inkling 2 Mini

Self-contained. Every number below was measured on our hardware unless marked "estimate". Raw evidence is in `results/` of https://github.com/celesrenata/inkling-2-mini-rtx-5090.

## The question
Most published models lose very little from NVFP4 (and we do lose little on tasks). But on logit-level metrics our NVFP4 attention KV cache is clearly worse than FP8, and it fails our pre-registered gates. Is this an intrinsic property of 4-bit keys on this architecture, a weakness of the quantizer, or an artefact of how we measure? What would close the gap to FP8 at about 10 KiB per position?

## Setup
- Model: Thinking Machines Inkling 2 Mini, official release. Weights are trained natively in low precision: routed experts NVFP4 in layers 0-19, MXFP8 in layers 20-23, dense projections Q8. We do not change weights.
- Engine: Basalt (github.com/jesdga95/basalt @ 6035661e) plus our patches. One RTX 5090 (SM120, 32 GB). Engine is deterministic: an FP8-vs-FP8 rerun gives KLD exactly 0.
- Architecture facts that matter here (verified against the HF config and code):
  - Hidden 2304, 24 physical layers: 6 prelude, 12 core executed 3 times, 6 coda = 48 layer visits.
  - Only **8 of the 48 visits are full attention**; the other 40 are sliding-window (1024) and stay FP8 in every test below. NVFP4 applies only to those 8 visits.
  - 24 query heads, 8 KV heads (GQA 3:1), head dim 128.
  - Keys are RMS-normalised and clipped to norm <= 16*sqrt(2) = 22.63 (per-element rms <= 2.0). Values are RMS-normalised to 1.
  - Query and relative-bias terms of full-attention layers are scaled by `tau(p) = 1 + 0.1 ln(max((p+1)/8192, 1))`, so a key error is amplified x1.14 at 32K and x1.35 at 256K.
  - Learned per-head attention sink (a logit in the softmax denominator only, no BOS cache entry), learned relative bias near the diagonal, output gate, attention-residual mixing, 3x shared core loop.
  - The DSpark drafter keeps its own KV in fp16 regardless of the target's KV format.

## The NVFP4 KV format as implemented (Basalt PR #702)
- Per head row of 128 values: 8 blocks of 16. Block scale = E4M3 round-to-nearest-even of `amax/6` (floor 6*2^-9, saturating). Elements = E2M1 round-to-nearest-even of `clamp(v/s, -6, 6)`.
- **No second-level (per-row or per-tensor FP32) scale**: global scale 1. Range is not the limiter (values are normalised); precision is.
- K is rotated with a normalised 128-point Walsh-Hadamard transform at write time (Q rotated to match). V is not rotated.
- Row = 64 B codes + 8 B scales + 8 B pad = 80 B. 10 KiB per position over the 8 full visits (FP8: 16 KiB).
- Same quantizer in prefill and decode. No special treatment of first or most recent tokens: everything in the full-attention cache is NVFP4, including the current window's own keys.
- The decode reader dequantizes to FP16 and runs FP16 MMA (output bit-identical across our faster reader variants).

## Measurements

### Short-context logit divergence (wikitext-2, 100 chunks of 512 tokens, vs a "BF16" base)
The base is the official weights dequantized to BF16 (no true BF16 checkpoint exists), run through llama.cpp. So this KLD measures engine plus KV error, not weight quantization.

| KV format | bytes/position | KLD mean | top-1 agree | worst-row KLD |
|---|---:|---:|---:|---:|
| FP8 E4M3 | 16 KiB | 0.00431 | 97.05% | 0.50 |
| k8v4 (FP8 K, NVFP4 V) | 13 KiB | 0.00505 | 96.97% | 0.75 |
| NVFP4, scale rule "four over six" (f6) | 10 KiB | 0.00643 | 96.46% | 1.55 |
| NVFP4, shipped | 10 KiB | 0.00665 | 96.43% | 1.08 |
| NVFP4, shipped scale, no K rotation | 10 KiB | 0.00636 | 96.51% | 1.92 |

Note: every key here is within 512 positions, inside the relative-bias "near" range.

### Long-context logit divergence vs the FP8-KV engine (teacher-forced, same token stream, real code corpus)
| KV format | 32K | 64K | 128K | 256K | top-1 vs FP8 |
|---|---:|---:|---:|---:|---:|
| NVFP4 shipped | 0.00636 | 0.00862 | 0.00509 | 0.01002 | 98.4-98.9% |
| NVFP4 f6 | 0.00623 | 0.00797 | 0.00528 | 0.00956 | 98.6-99.1% |
| k8v4 | 0.00481 | 0.00743 | 0.00371 | 0.00604 | 98.9-99.2% |

### Offline per-attention analysis (real K/V/Q dumped from a 32K coding prompt, all 8 full visits, 63 query positions x 24 heads, CPU)
Reference fp16. Median over samples.

| Format | K NMSE | V NMSE | rel. attention-output error | attention-logit KL |
|---|---:|---:|---:|---:|
| FP8 | 7.0e-4 | 7.0e-4 | 0.018 | 0.0026 |
| k8v4 | 7.0e-4 | 8.7e-3 | 0.036 | 0.0026 |
| NVFP4 best scale search (mse) | 6.6e-3 | 6.7e-3 | 0.057 | 0.024 |
| NVFP4 shipped | 9.1e-3 | 8.7e-3 | 0.069 | 0.038 |
| NVFP4 with fp16 block scales | 8.9e-3 | 8.5e-3 | 0.069 | 0.037 |
| NVFP4 + 4 outliers per row in FP8 | 7.8e-3 | 7.0e-3 | 0.063 | 0.032 |
| NVFP4 + V rotation (128 or 16) | 9.1e-3 | 9.1e-3 | 0.070 | 0.038 |

Per-visit: the last full-attention visit (visit 7) has about 1.6x the error of the others in every format. Per-head spread about 2.5x (best head 0.042, worst 0.111 relative error).

### Task suite (404 paired items, 32K-256K, greedy, no LLM judge)
Needle retrieval with distractors, cross-file questions, contradiction detection, tool-call format, code edits scored by unit tests, instruction retention.
- NVFP4 vs FP8: composite -1.49 pp (shipped) / -0.74 pp (f6); no individual test shows a significant loss. Contradiction, tool calls, code edits identical. Fails the pre-registered gate (composite one-sided 95% lower bound >= -5 pp) by bound width: -7.83 / -5.54.
- k8v4 vs FP8: composite -0.25 pp, bound -4.96: passes.

### Reference point from another engine (different model, different data, not directly comparable)
The mkyt Qwen3.8-27B engine on the same GPU uses the same NVFP4 KV rule (amax/6, 16-wide blocks, global scale 1, no rotation). It reports KL 0.0401 NVFP4 vs 0.0369 FP8 (x1.09 relative, +0.0032 absolute), and -11 of 400 on a tool-call benchmark. Most of Qwen3.8's layers are linear attention, so fewer layers depend on the KV cache. Inkling: x1.54 relative but +0.0023 absolute.

## What we conclude so far
1. **The keys carry the error.** k8v4 gives exactly FP8's attention-logit KL; all of NVFP4's logit error comes from K. V error costs output error but not logits.
2. **It is not a scale-precision problem.** FP16 block scales gain 1%. Scale search gains 10-23%. A second-level scale cannot help because range is not the issue.
3. **It looks intrinsic to E2M1 on these keys at block 16**: K NMSE about 9e-3 is what 4-bit E2M1 typically gives on near-Gaussian data, 13x FP8's. Inkling then has several amplifiers: tau scaling (x1.35 at 256K), the key-norm clip at 22.6 making logits large (sharp softmax), learned sinks, and errors from the 8 full visits propagating through attention-residual mixing and the 3x core loop.
4. **On tasks the loss is small and not significant.** The "failure" is the pre-registered gate's interval width at 404 items and a KLD threshold we set at 0.0100 (shipped NVFP4: 0.01002 at 256K).
5. Hadamard rotation of K at 128 points does not help on wikitext (slightly worse than no rotation) and is neutral offline.

## Measurement caveats the reviewer should know
- The "BF16" base is the dequantized official model run in llama.cpp, not a true BF16 model. Both FP8 and NVFP4 are scored against the same base, so differences are valid; absolute values are not comparable to other models' published KLDs.
- No FP16-KV wikitext KLD was taken, so we do not know how much of FP8's 0.00431 is KV error vs engine arithmetic.
- No confidence intervals on wikitext KLD (single runs, deterministic engine).
- Teacher-forced depth KLD uses 3,072 scored rows per depth.
- Draft acceptance under NVFP4 looked lower (conv fixture 55% vs 63%), but an investigation found the range across fp16/fp8/int8 KV on the same build is wider than the NVFP4 gap; treated as sampling noise until a controlled test is run.

## What has not been tried
- Per-channel key quantization (KIVI / KVQuant style): scale per channel over a group of tokens, instead of per token over 16 channels. Needs a different layout and a calibration or streaming scale.
- Smaller key blocks (8) or MXFP4 vs NVFP4 for keys.
- A recent-token tail in FP8 for the full-attention cache (most attention mass is near), or FP8 keys only for the most sensitive visit (visit 7) or heads.
- Learned or calibrated rotations (SpinQuant-style) instead of plain Hadamard.
- Key smoothing/centering (subtracting a per-channel mean before quantizing, KVQuant pre-RoPE ideas; Inkling has no RoPE in these visits to our knowledge, which should be checked).
- Mixed: k8v4 for the first N full visits and NVFP4 for the rest.
- An FP16-KV KLD baseline, and error bars on all KLDs.

## Questions for the reviewer
1. Is 0.0023 nats of extra KLD (x1.54) for 4-bit keys at block 16 in line with what is known for normalised keys with a 128-point Hadamard rotation, or does it point to a defect?
2. Which of the untried methods is most likely to bring NVFP4-size keys (about 4.5 bits per element) within about 10% of FP8's logit error on a model with a sharp, clipped, tau-scaled attention?
3. Is per-channel key scaling compatible with a paged, append-only cache at 1M tokens without a calibration pass, and what block size along tokens would you use?
4. Given that keys carry all of the logit error, is spending bits asymmetrically (e.g. 6-bit keys, 3-4-bit values, about 10-11 KiB per position) a better use of the budget than NVFP4 for both?
5. Are our gates (composite non-inferiority -5 pp at 95% one-sided on 404 items; teacher-forced KLD <= 0.0100 to 256K; top-1 >= 95%) reasonable for deciding whether a KV format is safe for a coding agent?
