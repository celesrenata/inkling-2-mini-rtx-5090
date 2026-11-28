# Where the time goes (nsys, 2026-11-28)

Evidence: `results/2026-11-28-nsys/` (`kern-*.csv` from `nsys stats -r cuda_gpu_kern_sum`, `run-*.txt`). Tool: nsight_systems 2026.3.2 (nixpkgs). Build `basalt-nvfp4kv-readerD1`, `BASALT_NVFP4_READER=d1`, `--kv nvfp4`, one-shot CLI, random-token prompt, 256 new tokens, all experts on the GPU. The profile mixes prefill and decode; per-window numbers divide decode-only kernels by the window count (242 at 32K, 255 at 262K). Single runs. Random prompts give almost no draft acceptance, so each window verifies 8 rows for about 1 token.

## Prefill at 262,144 tokens
Prompt time 34.6 s (7,590 tok/s). `attn_prompt_kernel` alone is 23.0 s of GPU time (58% of all kernel time in the run, about 66% of the prompt). Expert and dense prefill GEMMs (`prefill::fp4::gemm_kernel_256`, `prefill::q8::gemm_*`) total about 5.9 s. At 32K the same attention kernel is 0.36 s of a 1.9 s prompt.

So long-context prefill is dominated by prompt attention, which grows quadratically. This is the operation the SM120 FP4/FP8 attention work (FlashInfer SM120 NVFP4 attention, SageAttention3, block-scaled FP8 MMA) targets.

## Decode window at 32,768 (verify 9.43 ms per window)
Per window, from decode-only kernels (estimates from totals / 242 windows):

| Part | ms per window | Kernels |
|---|---:|---|
| Routed experts | about 5.3 | `xt::gate_up_kernel` 3.2, `xt::down_kernel` 2.0 |
| Dense Q8 projections | about 1.7 | `native_q8p_chain_kernel` |
| Attention glue, per visit | about 2.5 | `attn_combine` 0.9, `prepare` 0.7, `mix_norm` 0.7, `post_attn` 0.5, `ctrl_up_rows` 0.4 |
| Attention reads | about 1.1 | `attn_mma_kernel` (window rings) 0.6, `attn_nvfp4_d_kernel` (full) 0.5 |

Experts are about 56% of the window. The per-visit glue kernels are short (9 to 19 us each, run about 48 times per window) and together cost more than the attention reads at 32K: a fusion / PDL target.

## Decode window at 262,144 (verify 12.09 ms per window)
`attn_nvfp4_d_kernel` averages 354 us per call, 8 calls per window, about 2.8 ms. That matches the kernel bench (about 341 us). The rest is as at 32K.

## Reading for priorities
1. Long-context TTFT: prompt attention (66% of a 262K prefill).
2. Decode: routed experts (about 56%), then per-visit glue kernels (about 25%), then dense Q8, then attention.
3. Full-attention decode is no longer the main decode cost after reader d1, even at 262K (about 23% of the window).
Whether the expert kernels are near the bandwidth limit needs the bytes they read per window (unique experts per layer per window); not measured yet.

## Decode kernels under Nsight Compute (2026-11-28, `results/2026-11-28-ncu-decode/`)
32K random-token prompt, d1, nvfp4 KV, 6 decode launches each (ncu fixes clocks, so durations are a little longer than in nsys). `dram__bytes_read` is not available on this driver; DRAM throughput is the percent-of-peak counter.

| Kernel | Duration | DRAM % of peak | SM % | Warps active | Regs |
|---|---:|---:|---:|---:|---:|
| `gate_up_kernel<40,2304,Cfg<..8,64,3>>`, grid 2,592 | 66 to 82 us | 63 to 66% | 14 to 15% | 34% | 82 |
| `down_kernel<40,1152,Cfg<..8,64,3>>`, grid 2,592 | 44 us | 58% | 14% | 35% | 83 |
| `attn_combine_kernel`, grid 768 | 7.3 to 10.5 us | 14 to 36% | 3 to 5% | 12 to 14% | 78 |

Reading: the expert kernels are memory-bound and already at about 60 to 66% of DRAM peak, so a better W4A16 kernel can gain at most about a quarter of expert time (to about 85%), about 1.3 ms of a 9.4 ms window (estimate). W4A4 changes compute, not bytes, and would not help at 8 rows. `attn_combine` is a latency-bound small kernel; its cost is launch and dependency overhead, which fusion removes and a faster combine does not. The 262K combine profile captured nothing (launch-skip beyond the decode launches) and the routing dump failed (`--dump-routing` is not a flag of this CLI), so unique experts per window are still unmeasured.
