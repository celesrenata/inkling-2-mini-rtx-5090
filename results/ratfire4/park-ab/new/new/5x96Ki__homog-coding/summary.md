# cell 5x96Ki  mix=homog:coding  (5 agents x 98304 ctx = 491520 positions)
requests 15: ok 15, errors 0 {}, cancelled 0 {}
wall 58.23 s, aggregate completion 61.08 tok/s, tokens prompt 1326852 cached 792600 completion 3557

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 15 | 12.091 | 6.773 | 31.811 | 36.040 | 37.097 |
| queue_s | 15 | 2.176 | 0.022 | 6.477 | 6.481 | 6.482 |
| itl_ms | 3446 | 29.833 | 0.024 | 21.164 | 532.859 | 7802.846 |
| tpot_ms | 15 | 31.005 | 16.708 | 74.483 | 76.429 | 76.916 |
| completion_s | 15 | 18.954 | 10.766 | 43.538 | 47.321 | 48.267 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 0.924, prefill tok/s 0.863

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 768 | 13.19 | 38.64 | 6.773 |
| 1 | coding | 3/3 | 668 | 11.47 | 33.88 | 7.302 |
| 2 | coding | 3/3 | 680 | 11.68 | 26.23 | 0.700 |
| 3 | coding | 3/3 | 768 | 13.19 | 29.58 | 1.398 |
| 4 | coding | 3/3 | 673 | 11.56 | 56.55 | 7.242 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
