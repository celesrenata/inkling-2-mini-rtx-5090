# cell 6x200Ki  mix=homog:coding  (6 agents x 204800 ctx = 1228800 positions)
requests 6: ok 6, errors 0 {}, cancelled 0 {}
wall 75.46 s, aggregate completion 17.72 tok/s, tokens prompt 921544 cached 0 completion 1337

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 6 | 70.034 | 70.010 | 70.110 | 70.112 | 70.112 |
| queue_s | 6 | 0.161 | 0.159 | 0.183 | 0.184 | 0.185 |
| itl_ms | 1291 | 23.324 | 4.151 | 25.461 | 119.593 | 3390.283 |
| tpot_ms | 6 | 23.691 | 21.013 | 30.715 | 30.958 | 31.019 |
| completion_s | 6 | 75.067 | 75.069 | 75.420 | 75.438 | 75.443 |

fairness (Jain): tok/s over wall 0.958, decode tok/s 0.969, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 154 | 2.04 | 33.56 | 70.010 |
| 1 | coding | 1/1 | 159 | 2.11 | 32.24 | 69.997 |
| 2 | coding | 1/1 | 256 | 3.39 | 47.35 | 69.966 |
| 3 | coding | 1/1 | 256 | 3.39 | 50.53 | 70.106 |
| 4 | coding | 1/1 | 256 | 3.39 | 47.83 | 70.112 |
| 5 | coding | 1/1 | 256 | 3.39 | 51.26 | 70.010 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 36, "gpus": {"0": {"power_w_mean": 539.4161111111111, "power_w_max": 579.15, "memory_used_mib_max": 30506.0, "util_pct_mean": 94.38888888888889, "energy_j_sampled": 41308.71458}}, "energy_j_sampled_total": 41308.71458, "j_per_completion_token": 30.896570366492146, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
