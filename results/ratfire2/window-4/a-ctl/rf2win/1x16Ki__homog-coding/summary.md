# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.41 s, aggregate completion 348.47 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.488 | 0.572 | 0.740 | 0.754 | 0.758 |
| queue_s | 3 | 0.025 | 0.025 | 0.027 | 0.027 | 0.027 |
| itl_ms | 1515 | 1.942 | 0.030 | 7.397 | 11.001 | 23.026 |
| tpot_ms | 3 | 1.920 | 1.915 | 2.779 | 2.856 | 2.875 |
| completion_s | 3 | 1.469 | 1.253 | 1.963 | 2.026 | 2.042 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 348.47 | 520.93 | 0.572 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 103.63499999999999, "power_w_max": 134.81, "memory_used_mib_max": 18956.0, "util_pct_mean": 43.5, "energy_j_sampled": 747.6228899999999}}, "energy_j_sampled_total": 747.6228899999999, "j_per_completion_token": 0.48673365234374993, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: gpu sampler error (last): RuntimeError: nvidia-smi: ssh: connect to host 192.168.133.3 port 22: Operation timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
