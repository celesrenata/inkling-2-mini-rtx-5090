# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 6: ok 6, errors 0 {}, cancelled 0 {}
wall 16.88 s, aggregate completion 167.83 tok/s, tokens prompt 79259 cached 0 completion 2833

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 6 | 4.532 | 4.532 | 4.533 | 4.533 | 4.533 |
| queue_s | 6 | 0.057 | 0.057 | 0.076 | 0.077 | 0.077 |
| itl_ms | 2782 | 25.092 | 0.043 | 17.673 | 824.872 | 3308.386 |
| tpot_ms | 6 | 25.127 | 24.124 | 28.684 | 29.890 | 30.192 |
| completion_s | 6 | 16.169 | 16.851 | 16.874 | 16.877 | 16.878 |

fairness (Jain): tok/s over wall 0.966, decode tok/s 0.994, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 512 | 30.33 | 41.49 | 4.533 |
| 1 | coding | 1/1 | 273 | 16.17 | 33.12 | 4.533 |
| 2 | coding | 1/1 | 512 | 30.33 | 41.47 | 4.530 |
| 3 | coding | 1/1 | 512 | 30.33 | 41.39 | 4.533 |
| 4 | coding | 1/1 | 512 | 30.33 | 41.44 | 4.531 |
| 5 | coding | 1/1 | 512 | 30.33 | 41.56 | 4.531 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 11, "gpus": {"0": {"power_w_mean": 431.6336363636364, "power_w_max": 561.94, "memory_used_mib_max": 20788.0, "util_pct_mean": 79.36363636363636, "energy_j_sampled": 9749.179690000003}}, "energy_j_sampled_total": 9749.179690000003, "j_per_completion_token": 3.4412918072714445, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 5, "contaminated": []}
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
