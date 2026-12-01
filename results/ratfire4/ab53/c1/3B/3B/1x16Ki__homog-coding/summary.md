# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 2: ok 2, errors 0 {}, cancelled 0 {}
wall 8.17 s, aggregate completion 498.36 tok/s, tokens prompt 28674 cached 12288 completion 4073

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 2 | 0.459 | 0.459 | 0.752 | 0.779 | 0.785 |
| queue_s | 2 | 0.013 | 0.013 | 0.014 | 0.014 | 0.014 |
| itl_ms | 4054 | 1.788 | 0.015 | 8.370 | 11.660 | 27.751 |
| tpot_ms | 2 | 1.783 | 1.783 | 1.986 | 2.004 | 2.009 |
| completion_s | 2 | 4.085 | 4.085 | 4.187 | 4.197 | 4.199 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 2/2 | 4073 | 498.36 | 561.36 | 0.459 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
