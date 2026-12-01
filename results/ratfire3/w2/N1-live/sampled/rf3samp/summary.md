# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 6: ok 6, errors 0 {}, cancelled 0 {}
wall 7.52 s, aggregate completion 376.71 tok/s, tokens prompt 79259 cached 0 completion 2833

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 6 | 4.507 | 4.510 | 4.512 | 4.512 | 4.512 |
| queue_s | 6 | 0.062 | 0.070 | 0.077 | 0.077 | 0.077 |
| itl_ms | 2785 | 5.763 | 4.281 | 17.107 | 21.384 | 128.078 |
| tpot_ms | 6 | 5.652 | 5.672 | 5.905 | 5.917 | 5.920 |
| completion_s | 6 | 7.184 | 7.409 | 7.513 | 7.516 | 7.517 |

fairness (Jain): tok/s over wall 0.966, decode tok/s 0.998, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 512 | 68.08 | 178.65 | 4.512 |
| 1 | coding | 1/1 | 273 | 36.30 | 189.27 | 4.511 |
| 2 | coding | 1/1 | 512 | 68.08 | 181.64 | 4.510 |
| 3 | coding | 1/1 | 512 | 68.08 | 174.02 | 4.509 |
| 4 | coding | 1/1 | 512 | 68.08 | 168.92 | 4.492 |
| 5 | coding | 1/1 | 512 | 68.08 | 170.67 | 4.507 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 343.0683333333333, "power_w_max": 561.55, "memory_used_mib_max": 20828.0, "util_pct_mean": 64.5, "energy_j_sampled": 3901.277090000001}}, "energy_j_sampled_total": 3901.277090000001, "j_per_completion_token": 1.3770833356865517, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 5, "contaminated": []}
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
