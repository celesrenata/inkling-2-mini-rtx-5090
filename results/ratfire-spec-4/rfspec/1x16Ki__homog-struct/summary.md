# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.29 s, aggregate completion 314.11 tok/s, tokens prompt 1310 cached 108 completion 404

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.077 | 0.078 | 0.080 | 0.081 | 0.081 |
| queue_s | 3 | 0.019 | 0.015 | 0.024 | 0.025 | 0.025 |
| itl_ms | 380 | 2.774 | 3.398 | 7.796 | 13.786 | 24.068 |
| tpot_ms | 3 | 2.629 | 2.607 | 2.673 | 2.679 | 2.680 |
| completion_s | 3 | 0.428 | 0.435 | 0.441 | 0.442 | 0.442 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 314.11 | 380.34 | 0.078 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 225.195, "power_w_max": 368.68, "memory_used_mib_max": 20634.0, "util_pct_mean": 70.0, "energy_j_sampled": 293.65428}}, "energy_j_sampled_total": 293.65428, "j_per_completion_token": 0.7268670297029703, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
