# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 5.32 s, aggregate completion 288.76 tok/s, tokens prompt 39606 cached 24576 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.339 | 0.151 | 0.697 | 0.746 | 0.758 |
| queue_s | 3 | 0.043 | 0.030 | 0.069 | 0.072 | 0.073 |
| itl_ms | 1518 | 2.831 | 3.771 | 8.005 | 9.860 | 32.702 |
| tpot_ms | 3 | 2.804 | 2.806 | 2.898 | 2.906 | 2.908 |
| completion_s | 3 | 1.772 | 1.637 | 2.087 | 2.127 | 2.137 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 288.76 | 356.58 | 0.151 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 311.1675, "power_w_max": 397.78, "memory_used_mib_max": 20800.0, "util_pct_mean": 96.25, "energy_j_sampled": 1751.1098699999998}}, "energy_j_sampled_total": 1751.1098699999998, "j_per_completion_token": 1.1400454882812499, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
