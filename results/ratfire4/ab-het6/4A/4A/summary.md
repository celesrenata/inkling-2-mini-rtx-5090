# cell 6x64Ki  mix=hetero  (6 agents x 65536 ctx = 393216 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 13.07 s, aggregate completion 428.79 tok/s, tokens prompt 272924 cached 166312 completion 5606

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.816 | 0.255 | 5.013 | 5.063 | 5.076 |
| queue_s | 18 | 0.040 | 0.036 | 0.075 | 0.080 | 0.081 |
| itl_ms | 5469 | 6.821 | 4.528 | 17.746 | 58.850 | 207.462 |
| tpot_ms | 18 | 6.954 | 7.111 | 9.655 | 9.911 | 9.975 |
| completion_s | 18 | 3.925 | 2.276 | 8.132 | 8.809 | 8.978 |

fairness (Jain): tok/s over wall 0.948, decode tok/s 0.990, prefill tok/s 0.567

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 716 | 54.77 | 142.92 | 0.247 |
| 1 | coding | 3/3 | 1040 | 79.55 | 156.01 | 0.341 |
| 2 | reasoning | 3/3 | 739 | 56.52 | 118.34 | 0.187 |
| 3 | toolloop | 3/3 | 1200 | 91.79 | 158.36 | 0.259 |
| 4 | struct | 3/3 | 711 | 54.38 | 138.15 | 0.263 |
| 5 | coding | 3/3 | 1200 | 91.79 | 161.45 | 0.230 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
