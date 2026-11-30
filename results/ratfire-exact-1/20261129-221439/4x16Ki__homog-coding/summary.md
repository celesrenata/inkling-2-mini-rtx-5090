# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 11.77 s, aggregate completion 509.20 tok/s, tokens prompt 158238 cached 98304 completion 5995

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.087 | 0.192 | 2.920 | 2.921 | 2.921 |
| queue_s | 12 | 0.053 | 0.050 | 0.078 | 0.080 | 0.080 |
| itl_ms | 5912 | 5.196 | 3.773 | 14.106 | 18.807 | 641.103 |
| tpot_ms | 12 | 5.138 | 4.772 | 6.687 | 7.176 | 7.299 |
| completion_s | 12 | 3.648 | 2.923 | 5.949 | 6.056 | 6.083 |

fairness (Jain): tok/s over wall 0.998, decode tok/s 0.996, prefill tok/s 0.985

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 130.46 | 193.27 | 0.155 |
| 1 | coding | 3/3 | 1536 | 130.46 | 179.32 | 0.157 |
| 2 | coding | 3/3 | 1387 | 117.81 | 212.91 | 0.194 |
| 3 | coding | 3/3 | 1536 | 130.46 | 197.66 | 0.230 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 319.5175, "power_w_max": 549.27, "memory_used_mib_max": 21506.0, "util_pct_mean": 64.75, "energy_j_sampled": 5375.390265000001}}, "energy_j_sampled_total": 5375.390265000001, "j_per_completion_token": 0.8966455821517934, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
