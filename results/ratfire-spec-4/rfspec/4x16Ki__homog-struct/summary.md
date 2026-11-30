# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.70 s, aggregate completion 594.12 tok/s, tokens prompt 5170 cached 429 completion 1606

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.190 | 0.206 | 0.259 | 0.260 | 0.260 |
| queue_s | 12 | 0.023 | 0.024 | 0.026 | 0.026 | 0.026 |
| itl_ms | 1501 | 5.502 | 4.905 | 12.214 | 56.235 | 167.189 |
| tpot_ms | 12 | 5.251 | 5.133 | 5.985 | 5.992 | 5.994 |
| completion_s | 12 | 0.889 | 0.891 | 1.011 | 1.083 | 1.101 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 0.974

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 149.46 | 193.17 | 0.211 |
| 1 | struct | 3/3 | 395 | 146.13 | 190.69 | 0.210 |
| 2 | struct | 3/3 | 405 | 149.83 | 192.64 | 0.201 |
| 3 | struct | 3/3 | 402 | 148.72 | 184.33 | 0.111 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 305.40000000000003, "power_w_max": 421.92, "memory_used_mib_max": 20848.0, "util_pct_mean": 58.666666666666664, "energy_j_sampled": 766.5827400000002}}, "energy_j_sampled_total": 766.5827400000002, "j_per_completion_token": 0.47732424657534256, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
