# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.07 s, aggregate completion 588.09 tok/s, tokens prompt 118617 cached 65573 completion 5921

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.872 | 0.212 | 2.206 | 2.207 | 2.208 |
| queue_s | 12 | 0.047 | 0.040 | 0.070 | 0.071 | 0.071 |
| itl_ms | 5837 | 4.800 | 1.641 | 14.093 | 20.449 | 120.737 |
| tpot_ms | 12 | 4.766 | 5.081 | 6.034 | 6.347 | 6.425 |
| completion_s | 12 | 3.208 | 2.996 | 5.089 | 5.411 | 5.491 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 0.992, prefill tok/s 0.995

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 152.56 | 205.28 | 0.211 |
| 1 | coding | 3/3 | 1313 | 130.41 | 189.16 | 0.185 |
| 2 | coding | 3/3 | 1536 | 152.56 | 241.59 | 0.303 |
| 3 | coding | 3/3 | 1536 | 152.56 | 209.93 | 0.213 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 401.6016666666667, "power_w_max": 535.48, "memory_used_mib_max": 19674.0, "util_pct_mean": 81.66666666666667, "energy_j_sampled": 4334.17865}}, "energy_j_sampled_total": 4334.17865, "j_per_completion_token": 0.7320011231210943, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
