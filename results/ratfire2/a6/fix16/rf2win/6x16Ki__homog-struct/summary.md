# cell 6x16Ki  mix=homog:struct  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 3.12 s, aggregate completion 768.72 tok/s, tokens prompt 5800 cached 642 completion 2399

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 0.329 | 0.308 | 0.786 | 0.805 | 0.810 |
| queue_s | 18 | 0.022 | 0.021 | 0.028 | 0.028 | 0.028 |
| itl_ms | 2243 | 5.492 | 0.018 | 13.669 | 59.254 | 688.764 |
| tpot_ms | 18 | 5.213 | 5.141 | 7.632 | 8.805 | 9.098 |
| completion_s | 18 | 1.019 | 0.995 | 1.279 | 1.302 | 1.307 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.984, prefill tok/s 0.953

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 129.46 | 240.02 | 0.358 |
| 1 | struct | 3/3 | 417 | 133.62 | 175.62 | 0.232 |
| 2 | struct | 3/3 | 401 | 128.49 | 174.12 | 0.255 |
| 3 | struct | 3/3 | 396 | 126.89 | 178.86 | 0.307 |
| 4 | struct | 3/3 | 388 | 124.33 | 181.88 | 0.308 |
| 5 | struct | 3/3 | 393 | 125.93 | 218.36 | 0.354 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 307.64, "power_w_max": 427.09, "memory_used_mib_max": 20038.0, "util_pct_mean": 55.666666666666664, "energy_j_sampled": 950.350525}}, "energy_j_sampled_total": 950.350525, "j_per_completion_token": 0.3961444456023343, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
