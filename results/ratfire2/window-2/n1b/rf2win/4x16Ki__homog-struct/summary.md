# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.60 s, aggregate completion 637.60 tok/s, tokens prompt 3866 cached 426 completion 1656

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.171 | 0.145 | 0.256 | 0.256 | 0.256 |
| queue_s | 12 | 0.021 | 0.020 | 0.025 | 0.025 | 0.025 |
| itl_ms | 1536 | 5.143 | 3.734 | 13.749 | 57.983 | 115.187 |
| tpot_ms | 12 | 4.839 | 4.683 | 5.816 | 5.928 | 5.955 |
| completion_s | 12 | 0.835 | 0.830 | 0.970 | 0.971 | 0.971 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.999, prefill tok/s 0.988

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 424 | 163.25 | 199.56 | 0.106 |
| 1 | struct | 3/3 | 421 | 162.10 | 205.36 | 0.160 |
| 2 | struct | 3/3 | 400 | 154.01 | 210.07 | 0.128 |
| 3 | struct | 3/3 | 411 | 158.25 | 211.88 | 0.145 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 312.51666666666665, "power_w_max": 430.26, "memory_used_mib_max": 21100.0, "util_pct_mean": 74.33333333333333, "energy_j_sampled": 740.10663}}, "energy_j_sampled_total": 740.10663, "j_per_completion_token": 0.44692429347826085, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
