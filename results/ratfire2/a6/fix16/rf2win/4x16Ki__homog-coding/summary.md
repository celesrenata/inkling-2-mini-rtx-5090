# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.39 s, aggregate completion 591.60 tok/s, tokens prompt 118617 cached 65536 completion 6144

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.867 | 0.189 | 2.239 | 2.239 | 2.239 |
| queue_s | 12 | 0.035 | 0.034 | 0.052 | 0.063 | 0.065 |
| itl_ms | 6052 | 4.896 | 1.078 | 14.779 | 19.398 | 147.918 |
| tpot_ms | 12 | 4.833 | 4.995 | 5.935 | 6.050 | 6.079 |
| completion_s | 12 | 3.337 | 3.017 | 5.049 | 5.286 | 5.345 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.998, prefill tok/s 0.997

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 147.90 | 200.48 | 0.174 |
| 1 | coding | 3/3 | 1536 | 147.90 | 196.57 | 0.173 |
| 2 | coding | 3/3 | 1536 | 147.90 | 210.21 | 0.217 |
| 3 | coding | 3/3 | 1536 | 147.90 | 222.27 | 0.192 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 404.02500000000003, "power_w_max": 548.65, "memory_used_mib_max": 19950.0, "util_pct_mean": 91.5, "energy_j_sampled": 4479.419645000001}}, "energy_j_sampled_total": 4479.419645000001, "j_per_completion_token": 0.7290722078450522, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
