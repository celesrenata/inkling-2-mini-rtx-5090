# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 5.27 s, aggregate completion 291.60 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.353 | 0.191 | 0.659 | 0.701 | 0.711 |
| queue_s | 3 | 0.039 | 0.028 | 0.060 | 0.063 | 0.063 |
| itl_ms | 1517 | 2.774 | 0.041 | 8.066 | 12.010 | 629.359 |
| tpot_ms | 3 | 2.745 | 2.742 | 2.898 | 2.912 | 2.915 |
| completion_s | 3 | 1.755 | 1.592 | 2.140 | 2.189 | 2.201 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 291.60 | 364.33 | 0.191 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 398.75, "power_w_max": 467.34, "memory_used_mib_max": 17676.0, "util_pct_mean": 75.0, "energy_j_sampled": 2184.54798}}, "energy_j_sampled_total": 2184.54798, "j_per_completion_token": 1.4222317578124999, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
