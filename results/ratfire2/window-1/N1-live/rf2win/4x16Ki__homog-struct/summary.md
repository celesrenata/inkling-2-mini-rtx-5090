# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.56 s, aggregate completion 641.82 tok/s, tokens prompt 3866 cached 426 completion 1644

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.162 | 0.134 | 0.247 | 0.247 | 0.247 |
| queue_s | 12 | 0.021 | 0.020 | 0.027 | 0.028 | 0.029 |
| itl_ms | 1524 | 5.102 | 3.803 | 13.657 | 58.936 | 103.250 |
| tpot_ms | 12 | 4.838 | 4.660 | 5.787 | 5.989 | 6.039 |
| completion_s | 12 | 0.821 | 0.805 | 0.983 | 1.011 | 1.017 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 1.000, prefill tok/s 0.997

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 425 | 165.92 | 202.36 | 0.114 |
| 1 | struct | 3/3 | 420 | 163.97 | 203.46 | 0.163 |
| 2 | struct | 3/3 | 400 | 156.16 | 207.22 | 0.115 |
| 3 | struct | 3/3 | 399 | 155.77 | 213.78 | 0.154 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 313.78333333333336, "power_w_max": 432.11, "memory_used_mib_max": 21148.0, "util_pct_mean": 64.33333333333333, "energy_j_sampled": 727.1269000000001}}, "energy_j_sampled_total": 727.1269000000001, "j_per_completion_token": 0.44229130170316305, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
