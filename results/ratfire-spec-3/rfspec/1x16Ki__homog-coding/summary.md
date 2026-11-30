# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 5.67 s, aggregate completion 270.68 tok/s, tokens prompt 39606 cached 24576 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.339 | 0.140 | 0.706 | 0.757 | 0.769 |
| queue_s | 3 | 0.042 | 0.032 | 0.060 | 0.063 | 0.063 |
| itl_ms | 1518 | 3.067 | 3.812 | 7.959 | 9.717 | 28.663 |
| tpot_ms | 3 | 3.037 | 3.109 | 3.126 | 3.128 | 3.128 |
| completion_s | 3 | 1.891 | 1.739 | 2.187 | 2.227 | 2.237 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 270.68 | 329.30 | 0.140 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 331.6875, "power_w_max": 417.45, "memory_used_mib_max": 20794.0, "util_pct_mean": 94.5, "energy_j_sampled": 1994.7540750000003}}, "energy_j_sampled_total": 1994.7540750000003, "j_per_completion_token": 1.2986680175781251, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
