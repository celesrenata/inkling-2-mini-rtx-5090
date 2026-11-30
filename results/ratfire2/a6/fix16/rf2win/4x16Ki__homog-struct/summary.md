# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.44 s, aggregate completion 662.13 tok/s, tokens prompt 3866 cached 426 completion 1618

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.165 | 0.168 | 0.235 | 0.235 | 0.235 |
| queue_s | 12 | 0.021 | 0.020 | 0.025 | 0.025 | 0.026 |
| itl_ms | 1510 | 4.865 | 2.731 | 13.222 | 55.917 | 110.551 |
| tpot_ms | 12 | 4.606 | 4.818 | 5.407 | 5.422 | 5.425 |
| completion_s | 12 | 0.783 | 0.760 | 0.937 | 0.953 | 0.957 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.997

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 165.33 | 210.92 | 0.115 |
| 1 | struct | 3/3 | 418 | 171.06 | 216.77 | 0.189 |
| 2 | struct | 3/3 | 400 | 163.69 | 230.50 | 0.189 |
| 3 | struct | 3/3 | 396 | 162.05 | 209.69 | 0.146 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 293.19, "power_w_max": 419.71, "memory_used_mib_max": 19616.0, "util_pct_mean": 41.0, "energy_j_sampled": 650.5329399999999}}, "energy_j_sampled_total": 650.5329399999999, "j_per_completion_token": 0.40205991347342396, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
