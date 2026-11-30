# cell 2x16Ki  mix=homog:coding  (2 agents x 16384 ctx = 32768 positions)
requests 6: ok 6, errors 0 {}, cancelled 0 {}
wall 8.96 s, aggregate completion 267.04 tok/s, tokens prompt 79224 cached 117 completion 2394

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 6 | 0.983 | 0.775 | 1.449 | 1.449 | 1.449 |
| queue_s | 6 | 0.040 | 0.036 | 0.056 | 0.060 | 0.061 |
| itl_ms | 2352 | 4.025 | 0.062 | 9.954 | 13.874 | 696.853 |
| tpot_ms | 6 | 4.005 | 3.939 | 5.283 | 5.478 | 5.527 |
| completion_s | 6 | 2.572 | 2.376 | 3.590 | 3.730 | 3.765 |

fairness (Jain): tok/s over wall 0.926, decode tok/s 1.000, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 171.33 | 252.97 | 0.740 |
| 1 | coding | 3/3 | 858 | 95.71 | 246.34 | 0.790 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 369.76, "power_w_max": 506.67, "memory_used_mib_max": 21422.0, "util_pct_mean": 71.33333333333333, "energy_j_sampled": 3582.322685}}, "energy_j_sampled_total": 3582.322685, "j_per_completion_token": 1.4963753905597328, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
