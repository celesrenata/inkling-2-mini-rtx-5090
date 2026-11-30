# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.91 s, aggregate completion 553.47 tok/s, tokens prompt 5170 cached 429 completion 1608

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.180 | 0.166 | 0.269 | 0.269 | 0.269 |
| queue_s | 12 | 0.021 | 0.021 | 0.024 | 0.024 | 0.024 |
| itl_ms | 1503 | 5.954 | 5.369 | 13.217 | 58.991 | 109.770 |
| tpot_ms | 12 | 5.778 | 5.874 | 6.547 | 6.664 | 6.693 |
| completion_s | 12 | 0.949 | 0.927 | 1.102 | 1.165 | 1.181 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.970

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 139.06 | 178.57 | 0.173 |
| 1 | struct | 3/3 | 395 | 135.96 | 173.41 | 0.172 |
| 2 | struct | 3/3 | 407 | 140.09 | 166.62 | 0.108 |
| 3 | struct | 3/3 | 402 | 138.37 | 174.09 | 0.105 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 310.95, "power_w_max": 427.64, "memory_used_mib_max": 20880.0, "util_pct_mean": 64.33333333333333, "energy_j_sampled": 870.2702750000001}}, "energy_j_sampled_total": 870.2702750000001, "j_per_completion_token": 0.5412128575870647, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
