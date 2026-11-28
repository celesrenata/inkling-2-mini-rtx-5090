# Prompt attention in FP8 (stage 1) and FP4 QK (stage 2): numerics prototype

**Nothing in this document ran on a GPU.** The numbers below come from a CPU numpy emulation on **synthetic data**. They say how much error the planned arithmetic adds on random inputs. They do not predict model quality and they are not speed measurements. Real-data and GPU steps are not run.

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
- **Default vs the same-cache reference (a):** `rel_l2` is 0.033 to 0.067 for the fp8 cache and 0.067 to 0.269 for the nvfp4 cache. `max_row_rel` reaches 0.47 (fp8) and 2.35 (nvfp4) on single (row, head) vectors whose output is near zero. The stop rule of the task (default above 5% on any synthetic case) **is exceeded**; see "Stop rule".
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

### Stop rule
The task says: if the default variant's error against the same-cache reference exceeds 5% on any synthetic case, stop and ask before the CUDA work. It does (table above). The CUDA stage was not started before the owner decided.

### Not run
Real K/V/Q dumps (the GPU dump patch is not written; `proto.py --dump DIR` reads the `nvfp4_eval.py` format and is tested only on a generated dump), any GPU code, any speed measurement. Qwen's engine (MIT) is the source of the recipe; its layout comment is `mma.cuh:39-41`.
