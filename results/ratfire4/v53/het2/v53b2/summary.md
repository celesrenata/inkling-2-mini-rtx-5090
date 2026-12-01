# cell 6x16Ki  mix=hetero  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 22.38 s, aggregate completion 564.24 tok/s, tokens prompt 137751 cached 72282 completion 12627

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.780 | 0.519 | 4.464 | 4.483 | 4.488 |
| queue_s | 18 | 0.014 | 0.013 | 0.018 | 0.018 | 0.019 |
| itl_ms | 12486 | 6.527 | 0.026 | 19.213 | 21.624 | 560.342 |
| tpot_ms | 18 | 6.932 | 6.908 | 9.877 | 10.433 | 10.572 |
| completion_s | 18 | 6.318 | 5.478 | 10.714 | 12.102 | 12.449 |

fairness (Jain): tok/s over wall 0.873, decode tok/s 0.959, prefill tok/s 0.755

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 1659 | 74.13 | 122.77 | 0.354 |
| 1 | coding | 3/3 | 3038 | 135.75 | 180.78 | 0.824 |
| 2 | reasoning | 3/3 | 871 | 38.92 | 135.47 | 0.489 |
| 3 | toolloop | 3/3 | 2392 | 106.89 | 144.71 | 0.538 |
| 4 | struct | 3/3 | 1596 | 71.32 | 118.24 | 0.358 |
| 5 | coding | 3/3 | 3071 | 137.23 | 204.42 | 0.565 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 6x64Ki  mix=hetero  (6 agents x 65536 ctx = 393216 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 32.80 s, aggregate completion 368.57 tok/s, tokens prompt 471219 cached 318195 completion 12090

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 4.140 | 0.735 | 11.105 | 11.109 | 11.109 |
| queue_s | 18 | 0.019 | 0.017 | 0.033 | 0.035 | 0.036 |
| itl_ms | 11941 | 8.194 | 0.028 | 20.066 | 22.906 | 1679.660 |
| tpot_ms | 18 | 8.570 | 8.118 | 13.008 | 13.589 | 13.735 |
| completion_s | 18 | 9.589 | 7.016 | 19.211 | 20.991 | 21.436 |

fairness (Jain): tok/s over wall 0.862, decode tok/s 0.958, prefill tok/s 0.590

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 1659 | 50.58 | 95.45 | 0.482 |
| 1 | coding | 3/3 | 2724 | 83.04 | 146.82 | 0.753 |
| 2 | reasoning | 3/3 | 655 | 19.97 | 124.27 | 0.571 |
| 3 | toolloop | 3/3 | 2392 | 72.92 | 115.20 | 0.408 |
| 4 | struct | 3/3 | 1596 | 48.65 | 91.42 | 0.474 |
| 5 | coding | 3/3 | 3064 | 93.41 | 162.92 | 1.676 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
