# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 4: ok 4, errors 0 {}, cancelled 0 {}
wall 4.70 s, aggregate completion 387.59 tok/s, tokens prompt 59260 cached 43008 completion 1822

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 4 | 0.272 | 0.088 | 0.718 | 0.807 | 0.829 |
| queue_s | 4 | 0.016 | 0.016 | 0.018 | 0.019 | 0.019 |
| itl_ms | 1796 | 1.998 | 0.015 | 8.247 | 12.180 | 27.996 |
| tpot_ms | 4 | 1.992 | 1.970 | 2.207 | 2.230 | 2.236 |
| completion_s | 4 | 1.174 | 1.115 | 1.711 | 1.780 | 1.797 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 4/4 | 1822 | 387.59 | 503.60 | 0.088 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
