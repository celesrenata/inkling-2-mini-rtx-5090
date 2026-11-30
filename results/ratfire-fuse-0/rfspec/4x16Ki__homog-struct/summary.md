# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.76 s, aggregate completion 583.19 tok/s, tokens prompt 5170 cached 429 completion 1607

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.195 | 0.211 | 0.265 | 0.265 | 0.265 |
| queue_s | 12 | 0.028 | 0.025 | 0.042 | 0.043 | 0.043 |
| itl_ms | 1502 | 5.551 | 0.044 | 18.241 | 57.282 | 117.082 |
| tpot_ms | 12 | 5.255 | 5.091 | 6.128 | 6.369 | 6.429 |
| completion_s | 12 | 0.894 | 0.882 | 1.038 | 1.149 | 1.177 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.997, prefill tok/s 0.938

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 146.61 | 202.88 | 0.223 |
| 1 | struct | 3/3 | 394 | 142.98 | 198.06 | 0.211 |
| 2 | struct | 3/3 | 407 | 147.70 | 179.32 | 0.120 |
| 3 | struct | 3/3 | 402 | 145.89 | 182.49 | 0.108 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 304.78000000000003, "power_w_max": 422.15, "memory_used_mib_max": 21014.0, "util_pct_mean": 67.0, "energy_j_sampled": 787.5897749999999}}, "energy_j_sampled_total": 787.5897749999999, "j_per_completion_token": 0.49009942439327936, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
