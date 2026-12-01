# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 2: ok 2, errors 0 {}, cancelled 0 {}
wall 9.38 s, aggregate completion 436.59 tok/s, tokens prompt 28588 cached 12288 completion 4096

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 2 | 0.459 | 0.459 | 0.749 | 0.774 | 0.781 |
| queue_s | 2 | 0.012 | 0.012 | 0.013 | 0.013 | 0.013 |
| itl_ms | 4076 | 2.075 | 0.040 | 8.067 | 10.129 | 26.017 |
| tpot_ms | 2 | 2.067 | 2.067 | 2.093 | 2.095 | 2.096 |
| completion_s | 2 | 4.689 | 4.689 | 5.033 | 5.064 | 5.071 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 2/2 | 4096 | 436.59 | 483.90 | 0.459 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
