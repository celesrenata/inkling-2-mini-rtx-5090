# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 6.09 s, aggregate completion 252.10 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.428 | 0.225 | 0.807 | 0.859 | 0.872 |
| queue_s | 3 | 0.043 | 0.030 | 0.067 | 0.070 | 0.071 |
| itl_ms | 1516 | 3.169 | 0.058 | 9.065 | 12.990 | 637.064 |
| tpot_ms | 3 | 3.135 | 2.927 | 3.726 | 3.797 | 3.815 |
| completion_s | 3 | 2.030 | 1.721 | 2.711 | 2.799 | 2.821 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 252.10 | 319.00 | 0.225 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 170.345, "power_w_max": 245.07, "memory_used_mib_max": 14910.0, "util_pct_mean": 23.5, "energy_j_sampled": 1228.5281400000001}}, "energy_j_sampled_total": 1228.5281400000001, "j_per_completion_token": 0.7998230078125, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: gpu sampler error (last): RuntimeError: nvidia-smi: ssh: connect to host 192.168.133.3 port 22: Operation timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
