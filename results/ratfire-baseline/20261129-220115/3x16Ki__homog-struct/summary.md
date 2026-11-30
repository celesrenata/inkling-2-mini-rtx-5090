# cell 3x16Ki  mix=homog:struct  (3 agents x 16384 ctx = 49152 positions)
requests 9: ok 9, errors 0 {}, cancelled 0 {}
wall 2.41 s, aggregate completion 502.49 tok/s, tokens prompt 3873 cached 210 completion 1210

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 9 | 0.157 | 0.150 | 0.222 | 0.222 | 0.222 |
| queue_s | 9 | 0.020 | 0.020 | 0.022 | 0.022 | 0.022 |
| itl_ms | 1129 | 4.909 | 3.945 | 11.953 | 59.209 | 121.433 |
| tpot_ms | 9 | 4.639 | 4.512 | 5.440 | 5.542 | 5.567 |
| completion_s | 9 | 0.776 | 0.783 | 0.917 | 0.957 | 0.967 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.999, prefill tok/s 0.994

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 408 | 169.43 | 222.46 | 0.160 |
| 1 | struct | 3/3 | 417 | 173.17 | 210.29 | 0.111 |
| 2 | struct | 3/3 | 385 | 159.88 | 213.69 | 0.150 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 315.2966666666667, "power_w_max": 429.37, "memory_used_mib_max": 21248.0, "util_pct_mean": 86.66666666666667, "energy_j_sampled": 692.52819}}, "energy_j_sampled_total": 692.52819, "j_per_completion_token": 0.572337347107438, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
