# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 5.05 s, aggregate completion 304.12 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.339 | 0.187 | 0.631 | 0.671 | 0.680 |
| queue_s | 3 | 0.040 | 0.028 | 0.060 | 0.062 | 0.063 |
| itl_ms | 1515 | 2.661 | 0.034 | 7.985 | 11.863 | 629.090 |
| tpot_ms | 3 | 2.630 | 2.621 | 2.843 | 2.863 | 2.868 |
| completion_s | 3 | 1.683 | 1.653 | 1.983 | 2.013 | 2.020 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 304.12 | 380.19 | 0.187 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 5, "gpus": {"0": {"power_w_mean": 230.842, "power_w_max": 429.6, "memory_used_mib_max": 18192.0, "util_pct_mean": 56.2, "energy_j_sampled": 2202.53364}}, "energy_j_sampled_total": 2202.53364, "j_per_completion_token": 1.4339411718750001, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
