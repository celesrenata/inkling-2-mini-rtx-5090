# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 13.39 s, aggregate completion 675.40 tok/s, tokens prompt 178797 cached 98349 completion 9044

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.261 | 0.269 | 3.325 | 3.326 | 3.327 |
| queue_s | 18 | 0.035 | 0.029 | 0.068 | 0.069 | 0.070 |
| itl_ms | 8911 | 6.167 | 3.762 | 17.782 | 40.323 | 230.446 |
| tpot_ms | 18 | 6.084 | 6.092 | 7.618 | 8.179 | 8.319 |
| completion_s | 18 | 4.316 | 3.689 | 7.030 | 7.464 | 7.573 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.997, prefill tok/s 0.986

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 114.41 | 171.78 | 0.308 |
| 1 | coding | 3/3 | 1448 | 108.14 | 152.65 | 0.197 |
| 2 | coding | 3/3 | 1456 | 108.73 | 160.94 | 0.286 |
| 3 | coding | 3/3 | 1536 | 114.71 | 177.75 | 0.270 |
| 4 | coding | 3/3 | 1536 | 114.71 | 158.89 | 0.211 |
| 5 | coding | 3/3 | 1536 | 114.71 | 164.34 | 0.208 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 414.17, "power_w_max": 540.72, "memory_used_mib_max": 20286.0, "util_pct_mean": 92.375, "energy_j_sampled": 5832.52218}}, "energy_j_sampled_total": 5832.52218, "j_per_completion_token": 0.6449051503759399, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 15, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
