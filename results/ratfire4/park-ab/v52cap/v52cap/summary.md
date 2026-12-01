# cell 5x96Ki  mix=homog:coding  (5 agents x 98304 ctx = 491520 positions)
requests 15: ok 15, errors 0 {}, cancelled 0 {}
wall 56.05 s, aggregate completion 56.84 tok/s, tokens prompt 1327458 cached 792599 completion 3186

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 15 | 11.656 | 0.724 | 31.972 | 36.216 | 37.277 |
| queue_s | 15 | 2.222 | 0.024 | 6.549 | 6.554 | 6.555 |
| itl_ms | 3073 | 31.811 | 0.018 | 21.292 | 361.728 | 8882.727 |
| tpot_ms | 15 | 31.927 | 30.593 | 67.435 | 68.129 | 68.302 |
| completion_s | 15 | 18.188 | 10.206 | 42.290 | 42.294 | 42.295 |

fairness (Jain): tok/s over wall 0.994, decode tok/s 0.888, prefill tok/s 0.913

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 671 | 11.97 | 28.52 | 0.724 |
| 1 | coding | 3/3 | 682 | 12.17 | 38.36 | 6.779 |
| 2 | coding | 3/3 | 675 | 12.04 | 27.68 | 0.578 |
| 3 | coding | 3/3 | 579 | 10.33 | 25.13 | 0.722 |
| 4 | coding | 3/3 | 579 | 10.33 | 59.66 | 7.673 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
