# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.42 s, aggregate completion 347.63 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.292 | 0.172 | 0.534 | 0.567 | 0.575 |
| queue_s | 3 | 0.039 | 0.028 | 0.060 | 0.063 | 0.064 |
| itl_ms | 1515 | 2.337 | 0.053 | 7.927 | 11.851 | 25.963 |
| tpot_ms | 3 | 2.310 | 2.173 | 2.795 | 2.850 | 2.864 |
| completion_s | 3 | 1.472 | 1.240 | 1.958 | 2.022 | 2.038 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 347.63 | 432.97 | 0.172 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 338.34250000000003, "power_w_max": 406.32, "memory_used_mib_max": 18956.0, "util_pct_mean": 56.5, "energy_j_sampled": 1578.4404949999998}}, "energy_j_sampled_total": 1578.4404949999998, "j_per_completion_token": 1.0276305305989581, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
