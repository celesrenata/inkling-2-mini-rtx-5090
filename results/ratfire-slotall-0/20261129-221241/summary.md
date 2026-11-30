# cell 2x16Ki  mix=homog:coding  (2 agents x 16384 ctx = 32768 positions)
requests 6: ok 6, errors 0 {}, cancelled 0 {}
wall 13.49 s, aggregate completion 207.94 tok/s, tokens prompt 79290 cached 24646 completion 2805

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 6 | 2.644 | 0.832 | 6.621 | 6.623 | 6.624 |
| queue_s | 6 | 1.761 | 0.074 | 5.168 | 5.171 | 5.171 |
| itl_ms | 2759 | 3.907 | 3.779 | 10.811 | 14.055 | 693.064 |
| tpot_ms | 6 | 3.873 | 3.654 | 4.885 | 5.090 | 5.142 |
| completion_s | 6 | 4.443 | 2.771 | 8.418 | 8.434 | 8.439 |

fairness (Jain): tok/s over wall 0.995, decode tok/s 0.989, prefill tok/s 0.826

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1304 | 96.67 | 232.83 | 0.785 |
| 1 | coding | 3/3 | 1501 | 111.27 | 287.80 | 0.880 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 308.795, "power_w_max": 536.72, "memory_used_mib_max": 21030.0, "util_pct_mean": 53.125, "energy_j_sampled": 4197.64685}}, "energy_j_sampled_total": 4197.64685, "j_per_completion_token": 1.4964872905525848, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 4, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 14.10 s, aggregate completion 407.68 tok/s, tokens prompt 158637 cached 37115 completion 5748

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.178 | 0.786 | 2.282 | 2.283 | 2.283 |
| queue_s | 12 | 0.048 | 0.037 | 0.071 | 0.071 | 0.072 |
| itl_ms | 5658 | 7.330 | 4.398 | 14.503 | 19.948 | 707.845 |
| tpot_ms | 12 | 7.174 | 7.618 | 9.382 | 9.524 | 9.559 |
| completion_s | 12 | 4.638 | 4.834 | 6.547 | 6.912 | 7.003 |

fairness (Jain): tok/s over wall 0.997, decode tok/s 0.991, prefill tok/s 0.631

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1304 | 92.49 | 116.10 | 0.180 |
| 1 | coding | 3/3 | 1501 | 106.46 | 145.81 | 0.772 |
| 2 | coding | 3/3 | 1427 | 101.21 | 142.97 | 0.806 |
| 3 | coding | 3/3 | 1516 | 107.52 | 149.99 | 0.800 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 436.09250000000003, "power_w_max": 556.24, "memory_used_mib_max": 21506.0, "util_pct_mean": 80.5, "energy_j_sampled": 6567.349589999999}}, "energy_j_sampled_total": 6567.349589999999, "j_per_completion_token": 1.142545161795407, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 8, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
