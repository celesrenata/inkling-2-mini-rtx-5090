# cell 3x16Ki  mix=homog:coding  (3 agents x 16384 ctx = 49152 positions)
requests 9: ok 9, errors 0 {}, cancelled 0 {}
wall 12.36 s, aggregate completion 317.93 tok/s, tokens prompt 118782 cached 187 completion 3930

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 9 | 1.516 | 1.414 | 2.159 | 2.160 | 2.160 |
| queue_s | 9 | 0.050 | 0.039 | 0.070 | 0.070 | 0.070 |
| itl_ms | 3866 | 5.004 | 3.838 | 11.726 | 15.635 | 1371.783 |
| tpot_ms | 9 | 4.916 | 3.979 | 7.039 | 7.221 | 7.266 |
| completion_s | 9 | 3.673 | 3.265 | 5.449 | 5.784 | 5.868 |

fairness (Jain): tok/s over wall 0.944, decode tok/s 0.998, prefill tok/s 0.987

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 124.26 | 191.53 | 1.439 |
| 1 | coding | 3/3 | 858 | 69.41 | 212.09 | 1.414 |
| 2 | coding | 3/3 | 1536 | 124.26 | 207.66 | 1.389 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 432.7514285714286, "power_w_max": 551.19, "memory_used_mib_max": 21726.0, "util_pct_mean": 71.28571428571429, "energy_j_sampled": 5777.061375000001}}, "energy_j_sampled_total": 5777.061375000001, "j_per_completion_token": 1.4699901717557255, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
