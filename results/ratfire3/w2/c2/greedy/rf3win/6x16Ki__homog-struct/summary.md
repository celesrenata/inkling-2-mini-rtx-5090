# cell 6x16Ki  mix=homog:struct  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 3.57 s, aggregate completion 752.69 tok/s, tokens prompt 6380 cached 813 completion 2690

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 0.235 | 0.206 | 0.364 | 0.364 | 0.364 |
| queue_s | 18 | 0.021 | 0.020 | 0.027 | 0.028 | 0.028 |
| itl_ms | 2519 | 6.316 | 3.945 | 16.138 | 64.113 | 227.374 |
| tpot_ms | 18 | 6.030 | 6.252 | 7.221 | 7.644 | 7.750 |
| completion_s | 18 | 1.130 | 1.118 | 1.342 | 1.399 | 1.414 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.998, prefill tok/s 0.991

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 445 | 124.52 | 159.66 | 0.205 |
| 1 | struct | 3/3 | 465 | 130.11 | 158.97 | 0.189 |
| 2 | struct | 3/3 | 443 | 123.96 | 170.45 | 0.202 |
| 3 | struct | 3/3 | 462 | 129.27 | 180.69 | 0.225 |
| 4 | struct | 3/3 | 440 | 123.12 | 159.89 | 0.207 |
| 5 | struct | 3/3 | 435 | 121.72 | 167.08 | 0.212 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 311.8, "power_w_max": 418.24, "memory_used_mib_max": 21621.0, "util_pct_mean": 49.0, "energy_j_sampled": 1155.96382}}, "energy_j_sampled_total": 1155.96382, "j_per_completion_token": 0.42972632713754644, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
