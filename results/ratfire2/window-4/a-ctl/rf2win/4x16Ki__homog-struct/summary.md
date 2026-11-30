# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.50 s, aggregate completion 644.13 tok/s, tokens prompt 3866 cached 426 completion 1613

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.158 | 0.117 | 0.250 | 0.251 | 0.251 |
| queue_s | 12 | 0.021 | 0.021 | 0.026 | 0.028 | 0.028 |
| itl_ms | 1502 | 5.012 | 3.062 | 13.973 | 57.213 | 110.567 |
| tpot_ms | 12 | 4.762 | 4.673 | 5.768 | 6.105 | 6.189 |
| completion_s | 12 | 0.795 | 0.754 | 0.979 | 0.997 | 1.002 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.997, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 406 | 162.13 | 199.07 | 0.115 |
| 1 | struct | 3/3 | 411 | 164.13 | 201.58 | 0.118 |
| 2 | struct | 3/3 | 400 | 159.73 | 226.30 | 0.116 |
| 3 | struct | 3/3 | 396 | 158.14 | 213.68 | 0.141 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 308.4066666666667, "power_w_max": 427.27, "memory_used_mib_max": 19290.0, "util_pct_mean": 65.33333333333333, "energy_j_sampled": 688.519965}}, "energy_j_sampled_total": 688.519965, "j_per_completion_token": 0.42685676689398633, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
