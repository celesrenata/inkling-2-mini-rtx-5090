# Prompt attention in FP8 (stage 1) and FP4 QK (stage 2): numerics prototype

**Nothing in this document ran on a GPU.** The numbers below come from a CPU numpy emulation on **synthetic data**. They say how much error the planned arithmetic adds on random inputs. They do not predict model quality and they are not speed measurements. Real-data and GPU steps are not run.

## Evidence and arithmetic
Source: `results/2026-11-28-nsys/` (`kern-262144_cuda_gpu_kern_sum.csv`, `kern-32768_...csv`), summarised in `profile.md`. Build `basalt-nvfp4kv-readerD1`, `--kv nvfp4`, one run each.
- 262,144-token prefill: 34.5 s. `attn_prompt_kernel<KvKind 3>` (NVFP4 caches, the 8 full-attention visits) 22,968,088,563 ns over 512 launches, 58.2% of all kernel time in the run and about 66% of the prompt. At 32K it is 0.36 s of a 1.9 s prompt (19%).
- `attn_prompt_kernel<KvKind 1>` (FP8 caches of the 40 sliding-window visits): 1.40 s over 2,560 launches, about 4% of the prefill.
- FLOP: one full visit at 262K is 4 x 128 x 24 x N^2/2 = 4.22e14, so 8 visits are 3.38e15. In 22.97 s that is 147 TFLOPS [est from nsys time and the count]. Peaks on this card quoted from Qwen's docs: f16 `mma.sync` 253 TFLOPS, block-scaled FP8 about 1,007 TFLOPS (not measured here).
- Sliding visits: 40 x 262,144 x 1,024 x 12,288 = 1.3e14 FLOP in 1.40 s (94 TFLOPS). Each tile carries the f16 relative-bias band and the total is 4% of the prefill, so even a 2x gain there is under 2% of the prompt. They stay f16.
## Stage 1 design (patch 0201)
New unit `attn_prompt_fp8.cu` (sm_120a, own static library, as patch 0006 does for the decode reader). It keeps `attn_prompt_kernel`'s control flow (64-position blocks, 12 warps, 4-stage cp.async ring for far tiles, near tiles with the bias band) and changes the tile arithmetic:
- Q: each row of each head is rounded to E4M3 with its own fp32 scale amax/448, folded into the score scale. Per-row scales make the result independent of the chunk and batch a row arrives in.
- K and V: E4M3 with unit scale. An FP8 cache is copied. An NVFP4 cache is decoded to fp16 (exact) and rounded once to E4M3 (`cvt.rn.satfinite.e4m3x2.f16x2`).
- QK and PV on `mma kind::mxf8f6f4 block_scale m16n8k32`, both scales 2^0 (pattern of `moe_mxfp8.cu:61`, `fp8_gemm.cu:95`).
- P = E4M3(256 exp2(s - m)); the row sum is taken over the rounded values so numerator and denominator agree. V is stored transposed with its keys permuted ({2tq, 2tq+1, 8+2tq, 9+2tq, +16}) so a thread's P fragment is its own A fragment.
- The relative bias, sink and softmax stay fp32 / fp16 as before.
### Switch semantics
`BASALT_PROMPT_ATTN` is read once per process (function-local static, as `nvfp4_reader()` in patch 0003). `fp8` tries `attention_prompt_fp8`; if it returns false, the f16 kernel runs. Unset, `f16`, `fp4qk` (reserved, stage 2) and any other value run f16. Default behaviour is unchanged.
### Cache kinds
| Cache kind | Behaviour with `fp8` |
|---|---|
| Fp8 (E4M3, unit scale) | K/V used exactly; only Q and P add rounding |
| Nvfp4 | one extra E4M3 rounding of K and V after the exact fp16 decode |
| F16, Int8 | f16 kernel |
| Sliding window (`window != 0`) | f16 kernel |
### Chunk and batch invariance
Scales are per row and per head, and the P rounding uses a fixed 256 factor, so no value depends on the other rows of a chunk. The parity test checks rows 37.. and 137.. bitwise across chunkings (`same_bits`). Not run.
### Expected gain
Survey estimate: attention time -25..-45% [est], which gives 262K prefill 34.5 s to 24-29 s [est] and +5-9% at 32K [est] (`.agents/tasks/sm120-survey-report.md`, row 1). Qwen's own full-prompt gain with FP8 attention: +4%, +7%, +11.5% at 19K, 73K, 194K (their numbers, not ours). No speed was measured for this patch.
### Build facts (host, no GPU)
`cuobjdump --dump-resource-usage` of `inkling2_prompt_parity`: `attn_prompt_fp8_kernel<Fp8>` 162 registers, `<Nvfp4>` 164, no stack or local memory (0 spills), 1,024 B static shared; dynamic shared (from the struct sizes) 73,984 B near / 54,272 B far for Fp8 and 67,840 B / 41,984 B for Nvfp4, under 99 KB. `ctest -L cpu` 93/93. See `build-log.md`.
## Stage 2 (design only, not written)
Idea: QK on `mxf4nvf4` with Q quantised to NVFP4 per 16 (as patch 0009 does for decode, and Qwen `attention.cu:1064-1097`), K from the NVFP4 cache used directly, PV stays E4M3. Reasons it is not in stage 1: Qwen's decision log (P7-8) reports KLD 0.0401 to 0.0416 with this step, and our decode x1 variant (patch 0009) showed about 5% attention error. The prototype (below) puts it at 1.23-2.66x the stage-1 error against fp64 on the same cache values (`fp4qk` rows). The kernel would need a second MMA shape, an NVFP4 Q quantiser and the scale-factor layout; the dispatcher already reserves `BASALT_PROMPT_ATTN=fp4qk`.
## OPEN POINT for the user
If stage 1 passes G1-G4 with room to spare, stage 2 is not needed. If stage 1 quality is **borderline** against G1-G4 (`quality.md`), should stage 2 be attempted? Stage 2 has a larger error than stage 1, so it would be the speed option, not the quality fix. Decision needed after the run plan's results.
## What was not measured
Anything on a GPU: parity of the kernel, the fragment byte order of the cvt and the V^T permutation (read from PTX docs and Qwen's layout, unconfirmed), speed at any length, real-data error (the prototype is synthetic), wikitext KLD, G1-G4. The estimates above are [est].
Run plan for all of it: `prefill-attention-run-plan.md`.
## Numerics prototype

**Synthetic only.** Script: `tools/prefill-attention/proto.py` (numpy only, seed 20261201). Run: `uv run --with numpy python tools/prefill-attention/proto.py --selftest` and `... --sweep --out results/2026-11-28-prefill-fp8-proto`. The sweep takes about 5 minutes on one CPU core and a re-run reproduced `summary.csv` and `summary.json` byte for byte. The table below is `proto.py --table results/2026-11-28-prefill-fp8-proto`, so its numbers are the CSV's strings.

### What is emulated
`attn_fp8_emulated()` mirrors the planned `attn_prompt_fp8_kernel`: 32-key absolute-aligned tiles, fp32 online softmax in base 2, Q rounded per (row, head) to E4M3 with scale `amax/448` applied to S, K and V as E4M3 with unit scale (an NVFP4 cache is first decoded to f16 exactly, then rounded to E4M3, as `cvt.rn.satfinite.e4m3x2.f16x2` does), `P = E4M3(256 * 2^(s - m))`, `l` summed from the rounded P, and the factor 256 cancelling in `O / (l + 256 * 2^(sink - m))`. Bias `r . table[:, d]` for `d < 1024`, sink in the denominator, causal mask, scale `1/sqrt(128)`, 24 query heads on 8 KV heads. NVFP4 rows follow `kv_fp4.cuh` (per 16 values `E4M3(max(amax, 6*2^-9)/6)`, `rne_e2m1`), keys and Q go through a normalized 128-point Hadamard transform.

Sums of E4M3 products are computed in fp64 (exact) and rounded once to fp32. Hardware accumulates in its own order, so a kernel and this emulation will not agree bit for bit; the parity tolerance below covers that.

Variants: `default` (Q per-row scale, `l` from rounded P), `q_ue8m0x32` (Q scaled per 32 dims by a power of two, the form a block-scaled MMA could take), `l_unrounded` (`l` summed from the unrounded fp32 P), `fp4qk` (stage 2: Q to NVFP4 with row scale `amax/(6*448)` and E4M3 scales per 16 dims as `attention.cu:1064-1097`, K as stored in the NVFP4 cache, PV still E4M3; nvfp4 cache only). `kv_format_only` is the f16 kernel's error from the cache format alone.

### Metrics and data
Per case: 64 query rows at the end of the key range, 8 KV heads x 3 query heads. `rel_l2` is `|o - ref| / |ref|` over the whole output, `maxabs_over_rms` is `max|o - ref| / rms(ref)`, `max_row_rel` is the largest per (row, head) 128-vector relative L2. Reference **a** is fp64 on the same cache values (what the f16 kernel reads), so it isolates the change to FP8 attention. Reference **b** is fp64 on the unquantized fp16 K/V, so it puts the change next to the KV format error.

Synthetic generator: keys and values with lognormal channel scales (sigma 0.8 keys, 0.3 values), three 8x outlier channels in K, a per-KV-head scale spread (lognormal sigma 0.5), Q scaled per head so the logit standard deviation over the keys is 1, 3 or 6. V is zero mean, so a near-uniform softmax averages it towards zero and the relative metrics are inflated by cancellation (see `kv_format_only` rows reaching `max_row_rel_b` of 64 at 262,144 keys). Treat the absolute levels as upper-end, and the ratios between variants as the usable result.

Key counts 4,096, 32,768 and 262,144 were all run (none skipped).

| cache | keys | std | variant | rel_l2 a | maxabs/rms a | max_row_rel a | rel_l2 b | maxabs/rms b | max_row_rel b |
|---|---|---|---|---|---|---|---|---|---|
| fp8 | 4096 | 1 | kv_format_only | - | - | - | 1.202038e-01 | 1.294208e+01 | 2.130226e-01 |
| fp8 | 4096 | 1 | default | 3.306541e-02 | 1.139888e+00 | 1.814371e-01 | 1.242897e-01 | 1.303423e+01 | 2.768050e-01 |
| fp8 | 4096 | 1 | q_ue8m0x32 | 4.864772e-02 | 2.831997e+00 | 1.808469e-01 | 1.464650e-01 | 1.587826e+01 | 3.704317e-01 |
| fp8 | 4096 | 1 | l_unrounded | 3.316290e-02 | 1.116611e+00 | 1.807059e-01 | 1.250701e-01 | 1.318169e+01 | 2.760319e-01 |
| fp8 | 4096 | 3 | kv_format_only | - | - | - | 1.678414e-01 | 4.212139e+00 | 8.032693e-01 |
| fp8 | 4096 | 3 | default | 4.144340e-02 | 1.179536e+00 | 1.883151e-01 | 1.723071e-01 | 4.219198e+00 | 8.319597e-01 |
| fp8 | 4096 | 3 | q_ue8m0x32 | 5.167195e-02 | 1.350421e+00 | 2.375703e-01 | 1.769495e-01 | 4.476318e+00 | 7.896389e-01 |
| fp8 | 4096 | 3 | l_unrounded | 4.143125e-02 | 1.177656e+00 | 1.860314e-01 | 1.722531e-01 | 4.219082e+00 | 8.339811e-01 |
| fp8 | 4096 | 6 | kv_format_only | - | - | - | 4.631486e-01 | 1.527448e+01 | 1.447490e+00 |
| fp8 | 4096 | 6 | default | 5.031311e-02 | 1.218962e+00 | 3.182601e-01 | 4.646932e-01 | 1.537801e+01 | 1.496085e+00 |
| fp8 | 4096 | 6 | q_ue8m0x32 | 6.035681e-02 | 1.591697e+00 | 4.401512e-01 | 4.656223e-01 | 1.507914e+01 | 1.437841e+00 |
| fp8 | 4096 | 6 | l_unrounded | 5.043008e-02 | 1.222577e+00 | 3.200844e-01 | 4.646267e-01 | 1.528737e+01 | 1.495177e+00 |
| nvfp4 | 4096 | 1 | kv_format_only | - | - | - | 1.949938e-01 | 7.563053e+00 | 8.331633e-01 |
| nvfp4 | 4096 | 1 | default | 6.917195e-02 | 3.553391e+00 | 2.320714e-01 | 2.118777e-01 | 1.031819e+01 | 7.741588e-01 |
| nvfp4 | 4096 | 1 | q_ue8m0x32 | 7.874865e-02 | 6.054019e+00 | 3.538576e-01 | 2.170914e-01 | 1.021270e+01 | 8.906852e-01 |
| nvfp4 | 4096 | 1 | l_unrounded | 6.906463e-02 | 3.574368e+00 | 2.321043e-01 | 2.115492e-01 | 1.022757e+01 | 7.749368e-01 |
| nvfp4 | 4096 | 1 | fp4qk | 1.357488e-01 | 4.837412e+00 | 6.076957e-01 | 2.294374e-01 | 1.037041e+01 | 9.185244e-01 |
| nvfp4 | 4096 | 3 | kv_format_only | - | - | - | 2.966995e-01 | 8.472313e+00 | 2.316854e+00 |
| nvfp4 | 4096 | 3 | default | 9.945264e-02 | 3.197942e+00 | 7.435212e-01 | 3.163476e-01 | 8.915089e+00 | 2.517895e+00 |
| nvfp4 | 4096 | 3 | q_ue8m0x32 | 9.947229e-02 | 2.613904e+00 | 5.682287e-01 | 3.189254e-01 | 7.545646e+00 | 2.358447e+00 |
| nvfp4 | 4096 | 3 | l_unrounded | 9.959140e-02 | 3.229701e+00 | 7.507316e-01 | 3.163713e-01 | 8.924898e+00 | 2.517812e+00 |
| nvfp4 | 4096 | 3 | fp4qk | 2.239859e-01 | 7.931631e+00 | 2.469619e+00 | 3.756282e-01 | 9.239368e+00 | 5.103993e+00 |
| nvfp4 | 4096 | 6 | kv_format_only | - | - | - | 7.025188e-01 | 1.944322e+01 | 1.189415e+01 |
| nvfp4 | 4096 | 6 | default | 2.209361e-01 | 1.378644e+01 | 1.398477e+00 | 7.219189e-01 | 1.784485e+01 | 5.453206e+00 |
| nvfp4 | 4096 | 6 | q_ue8m0x32 | 2.240324e-01 | 1.225370e+01 | 1.628819e+00 | 7.215961e-01 | 1.862098e+01 | 8.876912e+00 |
| nvfp4 | 4096 | 6 | l_unrounded | 2.209209e-01 | 1.379071e+01 | 1.398191e+00 | 7.220328e-01 | 1.782598e+01 | 5.449900e+00 |
| nvfp4 | 4096 | 6 | fp4qk | 4.002922e-01 | 1.808282e+01 | 4.484274e+00 | 7.515293e-01 | 2.030936e+01 | 1.976298e+01 |
| fp8 | 32768 | 1 | kv_format_only | - | - | - | 8.847681e-02 | 4.232770e+00 | 2.606219e-01 |
| fp8 | 32768 | 1 | default | 4.255046e-02 | 2.048020e+00 | 1.345848e-01 | 9.849955e-02 | 4.693221e+00 | 2.737185e-01 |
| fp8 | 32768 | 1 | q_ue8m0x32 | 4.931745e-02 | 1.521431e+00 | 1.748726e-01 | 1.053812e-01 | 4.618780e+00 | 3.216909e-01 |
| fp8 | 32768 | 1 | l_unrounded | 4.256717e-02 | 2.050568e+00 | 1.348037e-01 | 9.856988e-02 | 4.726473e+00 | 2.756448e-01 |
| fp8 | 32768 | 3 | kv_format_only | - | - | - | 1.898460e-01 | 5.473161e+00 | 7.556994e-01 |
| fp8 | 32768 | 3 | default | 5.248524e-02 | 1.393043e+00 | 2.090033e-01 | 1.988653e-01 | 5.247627e+00 | 7.241301e-01 |
| fp8 | 32768 | 3 | q_ue8m0x32 | 6.469597e-02 | 1.524635e+00 | 2.630823e-01 | 1.986240e-01 | 4.860996e+00 | 6.881299e-01 |
| fp8 | 32768 | 3 | l_unrounded | 5.263696e-02 | 1.354728e+00 | 2.103102e-01 | 1.988323e-01 | 5.253058e+00 | 7.245644e-01 |
| fp8 | 32768 | 6 | kv_format_only | - | - | - | 2.399094e-01 | 6.294405e+00 | 1.244447e+00 |
| fp8 | 32768 | 6 | default | 6.089128e-02 | 1.734660e+00 | 3.639620e-01 | 2.468278e-01 | 6.304896e+00 | 1.244559e+00 |
| fp8 | 32768 | 6 | q_ue8m0x32 | 6.456586e-02 | 1.416805e+00 | 3.785904e-01 | 2.465662e-01 | 6.231113e+00 | 1.259559e+00 |
| fp8 | 32768 | 6 | l_unrounded | 6.081329e-02 | 1.764996e+00 | 3.604337e-01 | 2.468172e-01 | 6.297158e+00 | 1.244557e+00 |
| nvfp4 | 32768 | 1 | kv_format_only | - | - | - | 2.163561e-01 | 1.352546e+01 | 2.596383e+00 |
| nvfp4 | 32768 | 1 | default | 6.651700e-02 | 1.833740e+00 | 2.377096e-01 | 2.264828e-01 | 1.420103e+01 | 2.721801e+00 |
| nvfp4 | 32768 | 1 | q_ue8m0x32 | 7.204749e-02 | 4.484226e+00 | 3.138843e-01 | 2.359604e-01 | 1.590635e+01 | 3.075301e+00 |
| nvfp4 | 32768 | 1 | l_unrounded | 6.650592e-02 | 1.825056e+00 | 2.373081e-01 | 2.263007e-01 | 1.418420e+01 | 2.717696e+00 |
| nvfp4 | 32768 | 1 | fp4qk | 1.772599e-01 | 1.028835e+01 | 2.091531e+00 | 2.751708e-01 | 1.100179e+01 | 3.597098e+00 |
| nvfp4 | 32768 | 3 | kv_format_only | - | - | - | 7.527154e-01 | 2.078844e+01 | 1.989456e+01 |
| nvfp4 | 32768 | 3 | default | 1.965124e-01 | 7.379288e+00 | 1.345691e+00 | 7.548903e-01 | 2.328856e+01 | 1.595514e+01 |
| nvfp4 | 32768 | 3 | q_ue8m0x32 | 1.986605e-01 | 8.013304e+00 | 1.724333e+00 | 7.596083e-01 | 2.356187e+01 | 1.577509e+01 |
| nvfp4 | 32768 | 3 | l_unrounded | 1.964190e-01 | 7.369071e+00 | 1.337066e+00 | 7.539640e-01 | 2.331430e+01 | 1.602888e+01 |
| nvfp4 | 32768 | 3 | fp4qk | 3.089389e-01 | 1.465231e+01 | 5.384499e+00 | 8.087489e-01 | 2.064720e+01 | 2.583278e+01 |
| nvfp4 | 32768 | 6 | kv_format_only | - | - | - | 6.065138e-01 | 1.112689e+01 | 1.019609e+01 |
| nvfp4 | 32768 | 6 | default | 2.084030e-01 | 5.769082e+00 | 1.852226e+00 | 6.308228e-01 | 9.932816e+00 | 1.060464e+01 |
| nvfp4 | 32768 | 6 | q_ue8m0x32 | 2.208987e-01 | 4.719454e+00 | 2.452818e+00 | 6.344501e-01 | 9.944018e+00 | 1.105621e+01 |
| nvfp4 | 32768 | 6 | l_unrounded | 2.083826e-01 | 5.771809e+00 | 1.852554e+00 | 6.306990e-01 | 9.936647e+00 | 1.058513e+01 |
| nvfp4 | 32768 | 6 | fp4qk | 3.769099e-01 | 7.044425e+00 | 6.008116e+00 | 6.924819e-01 | 1.273503e+01 | 1.207265e+01 |
| fp8 | 262144 | 1 | kv_format_only | - | - | - | 1.059921e-01 | 4.385071e+00 | 4.466339e-01 |
| fp8 | 262144 | 1 | default | 4.756629e-02 | 2.976162e+00 | 1.855008e-01 | 1.138124e-01 | 4.149867e+00 | 4.186950e-01 |
| fp8 | 262144 | 1 | q_ue8m0x32 | 6.440531e-02 | 2.649885e+00 | 2.045340e-01 | 1.223810e-01 | 4.333798e+00 | 3.993974e-01 |
| fp8 | 262144 | 1 | l_unrounded | 4.754566e-02 | 2.954075e+00 | 1.860746e-01 | 1.137360e-01 | 4.149980e+00 | 4.183363e-01 |
| fp8 | 262144 | 3 | kv_format_only | - | - | - | 2.805915e-01 | 1.210912e+01 | 8.736901e-01 |
| fp8 | 262144 | 3 | default | 4.813744e-02 | 1.445938e+00 | 2.632179e-01 | 2.855459e-01 | 1.214510e+01 | 8.751865e-01 |
| fp8 | 262144 | 3 | q_ue8m0x32 | 6.455332e-02 | 2.506870e+00 | 3.202105e-01 | 2.861961e-01 | 1.202445e+01 | 9.920531e-01 |
| fp8 | 262144 | 3 | l_unrounded | 4.745864e-02 | 1.455933e+00 | 2.594600e-01 | 2.843857e-01 | 1.211088e+01 | 8.724241e-01 |
| fp8 | 262144 | 6 | kv_format_only | - | - | - | 2.529344e-01 | 9.764776e+00 | 1.132541e+00 |
| fp8 | 262144 | 6 | default | 6.678140e-02 | 1.532775e+00 | 4.722411e-01 | 2.616018e-01 | 9.662251e+00 | 1.095881e+00 |
| fp8 | 262144 | 6 | q_ue8m0x32 | 7.081682e-02 | 1.652325e+00 | 7.321509e-01 | 2.643438e-01 | 1.031127e+01 | 1.491706e+00 |
| fp8 | 262144 | 6 | l_unrounded | 6.677706e-02 | 1.537556e+00 | 4.749797e-01 | 2.614483e-01 | 9.686239e+00 | 1.089047e+00 |
| nvfp4 | 262144 | 1 | kv_format_only | - | - | - | 2.888922e-01 | 1.225861e+01 | 1.358806e+00 |
| nvfp4 | 262144 | 1 | default | 8.816022e-02 | 4.099999e+00 | 3.022899e-01 | 2.909378e-01 | 1.237471e+01 | 1.438342e+00 |
| nvfp4 | 262144 | 1 | q_ue8m0x32 | 8.856910e-02 | 3.900750e+00 | 3.162801e-01 | 2.968355e-01 | 1.491948e+01 | 1.256141e+00 |
| nvfp4 | 262144 | 1 | l_unrounded | 8.822740e-02 | 4.103927e+00 | 3.017965e-01 | 2.907535e-01 | 1.236885e+01 | 1.437169e+00 |
| nvfp4 | 262144 | 1 | fp4qk | 1.961232e-01 | 1.162606e+01 | 8.282869e-01 | 3.399268e-01 | 1.685065e+01 | 1.160989e+00 |
| nvfp4 | 262144 | 3 | kv_format_only | - | - | - | 6.745982e-01 | 1.961075e+01 | 6.409082e+01 |
| nvfp4 | 262144 | 3 | default | 2.691377e-01 | 9.466442e+00 | 2.347480e+00 | 6.654418e-01 | 2.335138e+01 | 9.522694e+01 |
| nvfp4 | 262144 | 3 | q_ue8m0x32 | 2.638557e-01 | 1.092109e+01 | 1.713515e+00 | 6.628455e-01 | 1.798494e+01 | 9.011003e+01 |
| nvfp4 | 262144 | 3 | l_unrounded | 2.684462e-01 | 9.468552e+00 | 2.235402e+00 | 6.623973e-01 | 2.306448e+01 | 9.189371e+01 |
| nvfp4 | 262144 | 3 | fp4qk | 3.307561e-01 | 1.333767e+01 | 4.972470e+00 | 7.264073e-01 | 2.546531e+01 | 7.745551e+01 |
| nvfp4 | 262144 | 6 | kv_format_only | - | - | - | 6.643961e-01 | 1.407508e+01 | 1.103091e+01 |
| nvfp4 | 262144 | 6 | default | 2.374150e-01 | 8.032988e+00 | 1.392818e+00 | 6.749250e-01 | 1.393963e+01 | 1.250570e+01 |
| nvfp4 | 262144 | 6 | q_ue8m0x32 | 2.363749e-01 | 8.822229e+00 | 2.201981e+00 | 6.730950e-01 | 1.386472e+01 | 1.321221e+01 |
| nvfp4 | 262144 | 6 | l_unrounded | 2.374507e-01 | 8.032915e+00 | 1.388624e+00 | 6.745227e-01 | 1.393733e+01 | 1.246739e+01 |
| nvfp4 | 262144 | 6 | fp4qk | 4.135488e-01 | 9.098992e+00 | 3.732759e+00 | 7.442124e-01 | 1.374228e+01 | 1.353335e+01 |

### Reading
- **Default vs the same-cache reference (a):** `rel_l2` is 0.033 to 0.067 for the fp8 cache and 0.067 to 0.269 for the nvfp4 cache. `max_row_rel` reaches 0.47 (fp8) and 2.35 (nvfp4) on single (row, head) vectors whose output is near zero. The stop rule of the task (default above 5% on any synthetic case) **was exceeded**; see "Stop rule".
- **Default vs unquantized fp16 (b) against the cache format alone:** the ratio `rel_l2_b(default) / rel_l2_b(kv_format_only)` is 1.00 to 1.11 for fp8 and 0.99 to 1.09 for nvfp4. On this data the FP8 attention arithmetic adds at most about 11% to the error the KV format already causes.
- **`l` rounded vs unrounded:** `rel_l2_a` of `l_unrounded` is 0.986 to 1.003 times the default (fp8) and 0.997 to 1.001 (nvfp4). Far below the 20% needed to switch.
- **Q scale:** `q_ue8m0x32` is 1.06 to 1.47 times worse than the per-row fp32 scale on the fp8 cache and 0.98 to 1.14 on nvfp4. Per-row stays.
- **Stage 2 (`fp4qk`):** `rel_l2_a` is 1.23 to 2.66 times the stage 1 default and `rel_l2_b` is 1.07 to 1.27 times the KV-format-only error. That is the cost of FP4 Q. It is a design input for stage 2, not a stage 1 problem.

### Decisions
| Question | Decision | Basis |
|---|---|---|
| `l` from rounded or unrounded P | **rounded** (kernel default, `l_mode=rounded`) | unrounded is not 20% lower anywhere in the sweep (best ratio 0.986) |
| Q scale | **per-row fp32 scale** `amax/448` (kernel default); `ue8m0x32` informational | per-row is better in 16 of 18 cases; the two exceptions (nvfp4, 262,144 keys, std 3 and 6) favor `ue8m0x32` by 2.0% and 0.4% |
| Parity tolerance for the FEAT-002 kernel test | see below | |

### Parity tolerance for the kernel test (FEAT-002)
Two comparisons, both on the parity binary's own inputs:
1. FP8 kernel against the f16 kernel (same cache, same inputs): relative L2 per output row set at most **0.10 for the fp8 cache and 0.30 for the nvfp4 cache**. These sit above the synthetic maxima of the default variant (0.067 and 0.269) and are about the size of the quantization itself, so they catch a wrong layout, mask or scale but not a small numerical regression. They are set from synthetic data and need one real-data check (run plan).
2. FP8 kernel against `attn_fp8_emulated` on the same inputs, if the harness can run it: relative L2 at most **2e-3** [est: not measured; the two differ in accumulation order, `exp2` and fma rounding, plus occasional E4M3 tie flips of P]. Anything above 2e-2 means a kernel bug.

Chunk invariance stays bitwise (`same_bits`), as for the f16 kernel; the emulation shows it holds when all scales are per row.

### Selftest coverage
`--selftest` checks: E4M3 value table, saturation, subnormal step and ties to even; E2M1 thresholds and ties; NVFP4 round trip of representable rows and zero rows; Hadamard involution; emulation equals fp64 to 1e-6 for E4M3 inputs with P rounding off (8.8e-8 measured); bit-identical output across chunk splits and row orders; the dump loader on a tiny generated dump; and the fragment-layout emulator, which pushes random E4M3 tiles through the `m16n8k32` A/B/C register layout of Qwen `mma.cuh:39-41` with V^T keys permuted `{2tq, 2tq+1, 8+2tq, 9+2tq, +16}` and requires PV to equal `P @ V` bit for bit in fp32 (it prints `layout: pv permutation ok`, and fails if the permutation is dropped).

### Extra synthetic profiles (nonzero-mean V, sink-heavy)
Added after the stop-rule answer. Command: `proto.py --sweep-extra --out results/2026-11-28-prefill-fp8-proto-extra` (about 80 s; 4,096 and 32,768 keys only, 262,144 not run). Profile `vmean`: V gets a per-channel mean of about 2 sigma. Profile `sink`: sink logit raised by 3 std. Same metrics as above; variant names carry the profile prefix. Still synthetic.

Default variant, `rel_l2_a` range over the 6 cases per cache:

| profile | cache | rel_l2_a | cases above 5% | max_row_rel_a | rel_l2_b / kv_format_only |
|---|---|---|---|---|---|
| vmean | fp8 | 0.0002 to 0.0161 | 0 of 6 | 0.097 | 1.02 to 1.07 |
| vmean | nvfp4 | 0.0017 to 0.0537 | 2 of 6 | 0.336 | 1.01 to 1.13 |
| sink | fp8 | 0.0355 to 0.0624 | 2 of 6 | 1.128 | 1.02 to 1.05 |
| sink | nvfp4 | 0.0666 to 0.1726 | 6 of 6 | 10.950 | 1.03 to 1.33 |

With nonzero-mean V the fp8 error falls by 1 to 2 orders, which supports the zero-mean cancellation explanation. The sink-heavy profile does not shrink the error: the sink shrinks the output norm, so relative error stays high, and the nvfp4 cache has single vectors with a relative error above 1. Real data decides; the gate for the kernel is parity with the emulator (see run plan), not these levels.

Full rows:

| cache | keys | std | variant | rel_l2 a | maxabs/rms a | max_row_rel a | rel_l2 b | maxabs/rms b | max_row_rel b |
|---|---|---|---|---|---|---|---|---|---|
| fp8 | 4096 | 1 | vmean/kv_format_only | - | - | - | 1.917642e-03 | 6.745576e-02 | 2.948753e-02 |
| fp8 | 4096 | 1 | vmean/default | 7.131466e-04 | 3.975824e-02 | 1.482787e-02 | 2.020179e-03 | 7.122284e-02 | 3.108894e-02 |
| fp8 | 4096 | 1 | vmean/q_ue8m0x32 | 8.183827e-04 | 3.429744e-02 | 1.255557e-02 | 2.141913e-03 | 8.503233e-02 | 3.554771e-02 |
| fp8 | 4096 | 1 | vmean/l_unrounded | 1.188633e-03 | 4.096514e-02 | 1.473060e-02 | 2.434850e-03 | 7.182129e-02 | 3.115193e-02 |
| fp8 | 4096 | 3 | vmean/kv_format_only | - | - | - | 1.976209e-02 | 7.649649e-01 | 1.408307e-01 |
| fp8 | 4096 | 3 | vmean/default | 5.975739e-03 | 1.137799e-01 | 3.351539e-02 | 2.046206e-02 | 7.493083e-01 | 1.456681e-01 |
| fp8 | 4096 | 3 | vmean/q_ue8m0x32 | 6.942805e-03 | 1.998452e-01 | 3.908145e-02 | 2.058521e-02 | 7.578936e-01 | 1.518572e-01 |
| fp8 | 4096 | 3 | vmean/l_unrounded | 6.604133e-03 | 1.222338e-01 | 3.430384e-02 | 2.068002e-02 | 7.551771e-01 | 1.456459e-01 |
| fp8 | 4096 | 6 | vmean/kv_format_only | - | - | - | 4.413893e-02 | 1.169938e+00 | 3.536208e-01 |
| fp8 | 4096 | 6 | vmean/default | 1.544395e-02 | 3.955779e-01 | 9.427526e-02 | 4.712487e-02 | 1.154808e+00 | 3.582413e-01 |
| fp8 | 4096 | 6 | vmean/q_ue8m0x32 | 1.584013e-02 | 4.756363e-01 | 9.924174e-02 | 4.675424e-02 | 1.645569e+00 | 3.645413e-01 |
| fp8 | 4096 | 6 | vmean/l_unrounded | 1.590054e-02 | 3.960777e-01 | 9.427789e-02 | 4.727231e-02 | 1.154173e+00 | 3.582160e-01 |
| nvfp4 | 4096 | 1 | vmean/kv_format_only | - | - | - | 8.705235e-03 | 2.053736e-01 | 6.819011e-02 |
| nvfp4 | 4096 | 1 | vmean/default | 2.800839e-03 | 1.283251e-01 | 3.347033e-02 | 9.642819e-03 | 2.231289e-01 | 7.197508e-02 |
| nvfp4 | 4096 | 1 | vmean/q_ue8m0x32 | 2.806264e-03 | 9.470276e-02 | 2.658936e-02 | 9.671675e-03 | 2.572017e-01 | 8.068315e-02 |
| nvfp4 | 4096 | 1 | vmean/l_unrounded | 3.271035e-03 | 1.340540e-01 | 3.352088e-02 | 1.012966e-02 | 2.225560e-01 | 7.193848e-02 |
| nvfp4 | 4096 | 1 | vmean/fp4qk | 5.188326e-03 | 3.408170e-01 | 1.146144e-01 | 1.087471e-02 | 4.635893e-01 | 1.604279e-01 |
| nvfp4 | 4096 | 3 | vmean/kv_format_only | - | - | - | 5.134130e-02 | 1.147066e+00 | 3.059126e-01 |
| nvfp4 | 4096 | 3 | vmean/default | 1.749080e-02 | 6.619217e-01 | 1.814310e-01 | 5.421735e-02 | 1.303564e+00 | 3.673112e-01 |
| nvfp4 | 4096 | 3 | vmean/q_ue8m0x32 | 1.736907e-02 | 3.795459e-01 | 1.372368e-01 | 5.393204e-02 | 1.239508e+00 | 3.734366e-01 |
| nvfp4 | 4096 | 3 | vmean/l_unrounded | 1.774165e-02 | 6.540485e-01 | 1.806497e-01 | 5.432543e-02 | 1.299430e+00 | 3.672361e-01 |
| nvfp4 | 4096 | 3 | vmean/fp4qk | 4.144406e-02 | 1.614185e+00 | 4.537067e-01 | 6.622026e-02 | 1.790805e+00 | 5.144672e-01 |
| nvfp4 | 4096 | 6 | vmean/kv_format_only | - | - | - | 1.604865e-01 | 3.592592e+00 | 5.757637e-01 |
| nvfp4 | 4096 | 6 | vmean/default | 5.099434e-02 | 1.632411e+00 | 3.359945e-01 | 1.645207e-01 | 3.378984e+00 | 5.715888e-01 |
| nvfp4 | 4096 | 6 | vmean/q_ue8m0x32 | 5.031149e-02 | 1.702939e+00 | 3.463510e-01 | 1.643007e-01 | 3.485068e+00 | 5.759856e-01 |
| nvfp4 | 4096 | 6 | vmean/l_unrounded | 5.112276e-02 | 1.633921e+00 | 3.361818e-01 | 1.645450e-01 | 3.377654e+00 | 5.717768e-01 |
| nvfp4 | 4096 | 6 | vmean/fp4qk | 8.473690e-02 | 2.013845e+00 | 6.352839e-01 | 1.730660e-01 | 3.504520e+00 | 1.012232e+00 |
| fp8 | 32768 | 1 | vmean/kv_format_only | - | - | - | 9.294191e-04 | 2.353168e-02 | 2.417294e-02 |
| fp8 | 32768 | 1 | vmean/default | 2.080428e-04 | 1.274101e-02 | 2.823592e-03 | 9.482627e-04 | 2.263584e-02 | 2.403531e-02 |
| fp8 | 32768 | 1 | vmean/q_ue8m0x32 | 2.610936e-04 | 1.322209e-02 | 1.510472e-02 | 9.908524e-04 | 3.534060e-02 | 3.912177e-02 |
| fp8 | 32768 | 1 | vmean/l_unrounded | 8.008184e-04 | 1.363641e-02 | 3.064866e-03 | 1.596200e-03 | 2.617130e-02 | 2.412913e-02 |
| fp8 | 32768 | 3 | vmean/kv_format_only | - | - | - | 2.388859e-02 | 9.917415e-01 | 1.879441e-01 |
| fp8 | 32768 | 3 | vmean/default | 5.381510e-03 | 1.738530e-01 | 3.350333e-02 | 2.470789e-02 | 1.014399e+00 | 1.922095e-01 |
| fp8 | 32768 | 3 | vmean/q_ue8m0x32 | 6.216858e-03 | 2.239630e-01 | 4.221653e-02 | 2.489246e-02 | 1.013804e+00 | 1.923352e-01 |
| fp8 | 32768 | 3 | vmean/l_unrounded | 5.880250e-03 | 1.764822e-01 | 3.514531e-02 | 2.480530e-02 | 1.025019e+00 | 1.914612e-01 |
| fp8 | 32768 | 6 | vmean/kv_format_only | - | - | - | 5.283044e-02 | 1.588161e+00 | 3.216719e-01 |
| fp8 | 32768 | 6 | vmean/default | 1.614732e-02 | 5.605489e-01 | 9.701174e-02 | 5.551388e-02 | 1.395222e+00 | 3.245652e-01 |
| fp8 | 32768 | 6 | vmean/q_ue8m0x32 | 1.776360e-02 | 5.869529e-01 | 1.092110e-01 | 5.683654e-02 | 1.591199e+00 | 3.236523e-01 |
| fp8 | 32768 | 6 | vmean/l_unrounded | 1.659369e-02 | 5.473620e-01 | 9.668793e-02 | 5.563498e-02 | 1.395804e+00 | 3.245654e-01 |
| nvfp4 | 32768 | 1 | vmean/kv_format_only | - | - | - | 7.013603e-03 | 6.500870e-02 | 1.808611e-02 |
| nvfp4 | 32768 | 1 | vmean/default | 1.740404e-03 | 2.435751e-02 | 6.182647e-03 | 7.928014e-03 | 6.238024e-02 | 1.842558e-02 |
| nvfp4 | 32768 | 1 | vmean/q_ue8m0x32 | 1.742108e-03 | 2.088900e-02 | 6.575704e-03 | 7.929469e-03 | 6.334770e-02 | 2.356682e-02 |
| nvfp4 | 32768 | 1 | vmean/l_unrounded | 2.290735e-03 | 2.803801e-02 | 6.900585e-03 | 8.529618e-03 | 6.314153e-02 | 1.950732e-02 |
| nvfp4 | 32768 | 1 | vmean/fp4qk | 1.882322e-03 | 3.080010e-02 | 1.923681e-02 | 7.965054e-03 | 6.519317e-02 | 3.385243e-02 |
| nvfp4 | 32768 | 3 | vmean/kv_format_only | - | - | - | 6.365546e-02 | 1.975007e+00 | 4.245785e-01 |
| nvfp4 | 32768 | 3 | vmean/default | 2.031088e-02 | 6.117080e-01 | 1.895703e-01 | 6.631974e-02 | 1.982580e+00 | 4.321782e-01 |
| nvfp4 | 32768 | 3 | vmean/q_ue8m0x32 | 2.055761e-02 | 6.597227e-01 | 1.883321e-01 | 6.648314e-02 | 1.985244e+00 | 4.227495e-01 |
| nvfp4 | 32768 | 3 | vmean/l_unrounded | 2.052419e-02 | 6.172076e-01 | 1.894649e-01 | 6.637487e-02 | 1.982480e+00 | 4.320204e-01 |
| nvfp4 | 32768 | 3 | vmean/fp4qk | 4.258849e-02 | 1.745540e+00 | 4.419661e-01 | 7.432640e-02 | 2.625302e+00 | 4.920578e-01 |
| nvfp4 | 32768 | 6 | vmean/kv_format_only | - | - | - | 1.786121e-01 | 4.300534e+00 | 6.296478e-01 |
| nvfp4 | 32768 | 6 | vmean/default | 5.365160e-02 | 1.599655e+00 | 2.210522e-01 | 1.804902e-01 | 4.292910e+00 | 6.591305e-01 |
| nvfp4 | 32768 | 6 | vmean/q_ue8m0x32 | 5.595055e-02 | 1.768222e+00 | 2.440042e-01 | 1.793645e-01 | 4.291541e+00 | 6.595089e-01 |
| nvfp4 | 32768 | 6 | vmean/l_unrounded | 5.374621e-02 | 1.601203e+00 | 2.213323e-01 | 1.804871e-01 | 4.292919e+00 | 6.591456e-01 |
| nvfp4 | 32768 | 6 | vmean/fp4qk | 1.061878e-01 | 3.177399e+00 | 4.875190e-01 | 1.940820e-01 | 4.672403e+00 | 6.158834e-01 |
| fp8 | 4096 | 1 | sink/kv_format_only | - | - | - | 1.238360e-01 | 7.646544e+00 | 3.093725e-01 |
| fp8 | 4096 | 1 | sink/default | 3.554516e-02 | 1.897133e+00 | 1.412022e-01 | 1.271874e-01 | 7.914368e+00 | 3.012509e-01 |
| fp8 | 4096 | 1 | sink/q_ue8m0x32 | 5.072112e-02 | 1.914139e+00 | 1.682415e-01 | 1.339402e-01 | 7.898852e+00 | 3.687647e-01 |
| fp8 | 4096 | 1 | sink/l_unrounded | 3.585540e-02 | 1.908050e+00 | 1.420122e-01 | 1.267733e-01 | 7.834592e+00 | 2.988095e-01 |
| fp8 | 4096 | 3 | sink/kv_format_only | - | - | - | 1.597388e-01 | 4.704369e+00 | 7.755337e-01 |
| fp8 | 4096 | 3 | sink/default | 4.320231e-02 | 1.319114e+00 | 3.047590e-01 | 1.642586e-01 | 5.014391e+00 | 8.392516e-01 |
| fp8 | 4096 | 3 | sink/q_ue8m0x32 | 5.317864e-02 | 1.609388e+00 | 2.891358e-01 | 1.669643e-01 | 4.533603e+00 | 7.332463e-01 |
| fp8 | 4096 | 3 | sink/l_unrounded | 4.314637e-02 | 1.332590e+00 | 3.035027e-01 | 1.643056e-01 | 5.016766e+00 | 8.395594e-01 |
| fp8 | 4096 | 6 | sink/kv_format_only | - | - | - | 1.687379e-01 | 4.287082e+00 | 1.220336e+00 |
| fp8 | 4096 | 6 | sink/default | 5.999511e-02 | 1.517142e+00 | 1.127733e+00 | 1.769092e-01 | 4.324316e+00 | 1.764605e+00 |
| fp8 | 4096 | 6 | sink/q_ue8m0x32 | 6.677844e-02 | 1.798961e+00 | 1.179913e+00 | 1.818970e-01 | 4.283872e+00 | 1.480617e+00 |
| fp8 | 4096 | 6 | sink/l_unrounded | 5.991706e-02 | 1.498679e+00 | 1.127733e+00 | 1.768479e-01 | 4.307906e+00 | 1.764604e+00 |
| nvfp4 | 4096 | 1 | sink/kv_format_only | - | - | - | 1.850104e-01 | 6.180326e+00 | 7.947808e-01 |
| nvfp4 | 4096 | 1 | sink/default | 6.656244e-02 | 2.681131e+00 | 1.737463e-01 | 1.979620e-01 | 6.999348e+00 | 9.097980e-01 |
| nvfp4 | 4096 | 1 | sink/q_ue8m0x32 | 6.893053e-02 | 2.886125e+00 | 1.776732e-01 | 1.949515e-01 | 5.383888e+00 | 8.504801e-01 |
| nvfp4 | 4096 | 1 | sink/l_unrounded | 6.646756e-02 | 2.692819e+00 | 1.728907e-01 | 1.977049e-01 | 6.959731e+00 | 9.091256e-01 |
| nvfp4 | 4096 | 1 | sink/fp4qk | 1.417239e-01 | 5.162840e+00 | 5.969469e-01 | 2.350443e-01 | 8.294329e+00 | 8.691061e-01 |
| nvfp4 | 4096 | 3 | sink/kv_format_only | - | - | - | 4.242544e-01 | 1.214574e+01 | 6.801220e+00 |
| nvfp4 | 4096 | 3 | sink/default | 1.271684e-01 | 4.853918e+00 | 7.852342e-01 | 4.380187e-01 | 1.397468e+01 | 5.512955e+00 |
| nvfp4 | 4096 | 3 | sink/q_ue8m0x32 | 1.304551e-01 | 5.634821e+00 | 9.973944e-01 | 4.332719e-01 | 1.388086e+01 | 5.846799e+00 |
| nvfp4 | 4096 | 3 | sink/l_unrounded | 1.273387e-01 | 4.855276e+00 | 7.834657e-01 | 4.378172e-01 | 1.397010e+01 | 5.511782e+00 |
| nvfp4 | 4096 | 3 | sink/fp4qk | 2.219736e-01 | 1.024907e+01 | 3.175686e+00 | 4.591690e-01 | 1.108560e+01 | 6.625107e+00 |
| nvfp4 | 4096 | 6 | sink/kv_format_only | - | - | - | 4.532644e-01 | 1.157789e+01 | 3.819308e+03 |
| nvfp4 | 4096 | 6 | sink/default | 1.574360e-01 | 5.001573e+00 | 1.095001e+01 | 4.675754e-01 | 1.140192e+01 | 1.178662e+04 |
| nvfp4 | 4096 | 6 | sink/q_ue8m0x32 | 1.600814e-01 | 4.418833e+00 | 2.377268e+00 | 4.685877e-01 | 1.150400e+01 | 5.859237e+02 |
| nvfp4 | 4096 | 6 | sink/l_unrounded | 1.574359e-01 | 4.989820e+00 | 1.095000e+01 | 4.673747e-01 | 1.140187e+01 | 1.178661e+04 |
| nvfp4 | 4096 | 6 | sink/fp4qk | 4.064766e-01 | 1.023864e+01 | 4.742833e+03 | 5.931293e-01 | 1.397836e+01 | 1.552281e+04 |
| fp8 | 32768 | 1 | sink/kv_format_only | - | - | - | 1.985508e-01 | 1.696653e+01 | 3.737954e-01 |
| fp8 | 32768 | 1 | sink/default | 4.930560e-02 | 3.375465e+00 | 2.063925e-01 | 2.084839e-01 | 1.575084e+01 | 4.489874e-01 |
| fp8 | 32768 | 1 | sink/q_ue8m0x32 | 8.310577e-02 | 6.706217e+00 | 1.903224e-01 | 1.908326e-01 | 1.640709e+01 | 4.543126e-01 |
| fp8 | 32768 | 1 | sink/l_unrounded | 4.921345e-02 | 3.366589e+00 | 2.058452e-01 | 2.083638e-01 | 1.575412e+01 | 4.483572e-01 |
| fp8 | 32768 | 3 | sink/kv_format_only | - | - | - | 2.709673e-01 | 1.319014e+01 | 8.528190e-01 |
| fp8 | 32768 | 3 | sink/default | 4.714549e-02 | 1.427426e+00 | 2.663498e-01 | 2.775872e-01 | 1.313019e+01 | 8.390587e-01 |
| fp8 | 32768 | 3 | sink/q_ue8m0x32 | 6.028237e-02 | 1.621810e+00 | 3.423874e-01 | 2.757808e-01 | 1.317653e+01 | 8.400400e-01 |
| fp8 | 32768 | 3 | sink/l_unrounded | 4.738015e-02 | 1.404756e+00 | 2.676041e-01 | 2.772335e-01 | 1.314620e+01 | 8.400727e-01 |
| fp8 | 32768 | 6 | sink/kv_format_only | - | - | - | 2.269552e-01 | 6.692040e+00 | 1.162765e+00 |
| fp8 | 32768 | 6 | sink/default | 6.238899e-02 | 1.077498e+00 | 7.179767e-01 | 2.369817e-01 | 6.943741e+00 | 1.909715e+00 |
| fp8 | 32768 | 6 | sink/q_ue8m0x32 | 7.224179e-02 | 2.172337e+00 | 1.228595e+00 | 2.359937e-01 | 6.234806e+00 | 2.101270e+00 |
| fp8 | 32768 | 6 | sink/l_unrounded | 6.233934e-02 | 1.078329e+00 | 7.179549e-01 | 2.371358e-01 | 6.946104e+00 | 1.909523e+00 |
| nvfp4 | 32768 | 1 | sink/kv_format_only | - | - | - | 4.465014e-01 | 4.788624e+01 | 4.767949e+00 |
| nvfp4 | 32768 | 1 | sink/default | 1.725811e-01 | 1.719997e+01 | 6.144040e-01 | 5.938265e-01 | 6.737083e+01 | 3.969318e+00 |
| nvfp4 | 32768 | 1 | sink/q_ue8m0x32 | 2.120478e-01 | 2.267053e+01 | 4.778812e-01 | 6.384399e-01 | 7.356803e+01 | 4.361996e+00 |
| nvfp4 | 32768 | 1 | sink/l_unrounded | 1.723134e-01 | 1.716363e+01 | 6.136450e-01 | 5.934393e-01 | 6.732967e+01 | 3.966861e+00 |
| nvfp4 | 32768 | 1 | sink/fp4qk | 1.978420e-01 | 1.156944e+01 | 1.988114e+00 | 5.743206e-01 | 6.092621e+01 | 8.126930e+00 |
| nvfp4 | 32768 | 3 | sink/kv_format_only | - | - | - | 4.209238e-01 | 9.097782e+00 | 2.246332e+01 |
| nvfp4 | 32768 | 3 | sink/default | 1.612865e-01 | 4.007483e+00 | 1.986372e+00 | 4.544619e-01 | 9.369206e+00 | 2.893939e+01 |
| nvfp4 | 32768 | 3 | sink/q_ue8m0x32 | 1.625843e-01 | 4.302468e+00 | 1.958981e+00 | 4.470810e-01 | 9.334781e+00 | 2.445134e+01 |
| nvfp4 | 32768 | 3 | sink/l_unrounded | 1.609205e-01 | 4.010047e+00 | 1.977629e+00 | 4.538254e-01 | 9.319954e+00 | 2.892762e+01 |
| nvfp4 | 32768 | 3 | sink/fp4qk | 2.437171e-01 | 6.351907e+00 | 4.077603e+00 | 4.776840e-01 | 7.914393e+00 | 2.203185e+01 |
| nvfp4 | 32768 | 6 | sink/kv_format_only | - | - | - | 4.959706e-01 | 1.409219e+01 | 4.434836e+01 |
| nvfp4 | 32768 | 6 | sink/default | 1.556049e-01 | 3.965791e+00 | 1.085907e+00 | 5.129715e-01 | 1.416660e+01 | 4.440410e+01 |
| nvfp4 | 32768 | 6 | sink/q_ue8m0x32 | 1.572675e-01 | 3.611971e+00 | 3.200145e+00 | 5.108744e-01 | 1.416554e+01 | 1.871565e+02 |
| nvfp4 | 32768 | 6 | sink/l_unrounded | 1.556052e-01 | 3.950566e+00 | 1.088183e+00 | 5.129133e-01 | 1.417522e+01 | 4.440371e+01 |
| nvfp4 | 32768 | 6 | sink/fp4qk | 3.505010e-01 | 7.192972e+00 | 7.734905e+00 | 5.845330e-01 | 1.478294e+01 | 2.426034e+02 |

### Stop rule
The task says: if the default variant's error against the same-cache reference exceeds 5% on any synthetic case, stop and ask before the CUDA work. It does (table above). The CUDA stage was not started before the owner decided.

### Not run
Real K/V/Q dumps (the GPU dump patch is not written; `proto.py --dump DIR` reads the `nvfp4_eval.py` format and is tested only on a generated dump), any GPU code, any speed measurement. Qwen's engine (MIT) is the source of the recipe; its layout comment is `mma.cuh:39-41`.

## GPU result, 2026-11-28 (`results/2026-11-28-prefill-fp8/`)
Build `basalt-prefill` / `-tests`, `--kv nvfp4`, `BASALT_NVFP4_READER=d1`. One run each.

Parity: `inkling2_prompt_parity --attention-only` 0 failures. FP8 kernel vs its CPU emulation rel L2 1e-5 to 9e-5 (limit 2e-3); chunk invariance bitwise; vs the f16 kernel rel L2 0.025 (fp8 cache) and 0.033 to 0.035 (nvfp4 cache), reported only.

Kernel (2,048 rows, one full visit): f16 about 145 to 152 TFLOP/s at every depth; fp8 296 to 327 TFLOP/s. Speedup 2.08x to 2.15x at 32K, 128K and 256K, both cache formats.

End to end:

| | f16 prompt attention | fp8 prompt attention | change |
|---|---:|---:|---:|
| 131K random prompt | 11.48 s | 8.72 s | -24% |
| 262K random prompt | 34.50 s | 23.08 s | -33% (7,600 to 11,360 tok/s) |
| bench pp16384 | 19,684 tok/s | 20,361 | +3% |
| bench pp65536 | 16,352 | 18,580 | +14% |
| bench pp131072 | 11,488 | 15,074 | +31% |
| wikitext KLD mean (100 x 512) | 0.00665 | 0.00689 | +3.6% |
| wikitext top-1 | 96.43% | 96.27% | -0.16 pp |
| wikitext max row KLD | 1.085 | 2.127 | |

The speed gain matches the survey estimate. The short-context KLD cost is small. Not yet measured: long-context quality (teacher-forced KLD at depth and the G1-G4 suite with `BASALT_PROMPT_ATTN=fp8` against f16), which is where Q/P rounding could compound. Default stays f16 until that run.
