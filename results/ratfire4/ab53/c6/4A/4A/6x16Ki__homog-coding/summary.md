# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 26.94 s, aggregate completion 892.30 tok/s, tokens prompt 172038 cached 73728 completion 24040

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 2.534 | 2.598 | 4.858 | 4.859 | 4.860 |
| queue_s | 12 | 0.049 | 0.048 | 0.087 | 0.087 | 0.087 |
| itl_ms | 23943 | 5.246 | 0.015 | 20.152 | 22.208 | 143.281 |
| tpot_ms | 12 | 5.242 | 5.346 | 5.804 | 5.892 | 5.914 |
| completion_s | 12 | 13.007 | 12.336 | 15.876 | 16.101 | 16.157 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.997, prefill tok/s 0.961

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 2/2 | 4096 | 152.03 | 191.59 | 2.517 |
| 1 | coding | 2/2 | 4096 | 152.03 | 208.20 | 2.504 |
| 2 | coding | 2/2 | 4061 | 150.73 | 187.05 | 2.619 |
| 3 | coding | 2/2 | 4009 | 148.80 | 186.51 | 2.507 |
| 4 | coding | 2/2 | 4096 | 152.03 | 199.63 | 2.503 |
| 5 | coding | 2/2 | 3682 | 136.67 | 175.60 | 2.552 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
