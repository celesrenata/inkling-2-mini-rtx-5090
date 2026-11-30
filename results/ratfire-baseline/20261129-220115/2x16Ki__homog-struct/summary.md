# cell 2x16Ki  mix=homog:struct  (2 agents x 16384 ctx = 32768 positions)
requests 6: ok 6, errors 0 {}, cancelled 0 {}
wall 1.92 s, aggregate completion 429.40 tok/s, tokens prompt 2573 cached 141 completion 824

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 6 | 0.117 | 0.101 | 0.157 | 0.158 | 0.158 |
| queue_s | 6 | 0.019 | 0.019 | 0.023 | 0.023 | 0.024 |
| itl_ms | 770 | 4.005 | 3.904 | 9.901 | 34.102 | 69.480 |
| tpot_ms | 6 | 3.815 | 3.883 | 4.110 | 4.122 | 4.125 |
| completion_s | 6 | 0.637 | 0.623 | 0.715 | 0.729 | 0.733 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 407 | 212.10 | 259.46 | 0.103 |
| 1 | struct | 3/3 | 417 | 217.31 | 264.81 | 0.100 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 260.28, "power_w_max": 405.12, "memory_used_mib_max": 21114.0, "util_pct_mean": 93.0, "energy_j_sampled": 504.94319999999993}}, "energy_j_sampled_total": 504.94319999999993, "j_per_completion_token": 0.6127951456310679, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
