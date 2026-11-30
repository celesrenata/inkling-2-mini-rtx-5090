# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.90 s, aggregate completion 534.20 tok/s, tokens prompt 158241 cached 98304 completion 5825

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.103 | 0.208 | 2.943 | 2.943 | 2.943 |
| queue_s | 12 | 0.052 | 0.050 | 0.074 | 0.074 | 0.074 |
| itl_ms | 5749 | 5.047 | 0.061 | 14.087 | 19.768 | 711.607 |
| tpot_ms | 12 | 5.007 | 4.981 | 5.974 | 6.148 | 6.192 |
| completion_s | 12 | 3.524 | 3.059 | 5.487 | 5.790 | 5.866 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 1.000, prefill tok/s 0.993

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 140.86 | 203.45 | 0.225 |
| 1 | coding | 3/3 | 1536 | 140.86 | 202.33 | 0.225 |
| 2 | coding | 3/3 | 1305 | 119.68 | 194.33 | 0.183 |
| 3 | coding | 3/3 | 1448 | 132.79 | 199.65 | 0.187 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 311.53, "power_w_max": 553.59, "memory_used_mib_max": 21560.0, "util_pct_mean": 75.0, "energy_j_sampled": 4004.2175250000005}}, "energy_j_sampled_total": 4004.2175250000005, "j_per_completion_token": 0.6874193175965666, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: metrics sampler error (last): TimeoutError: timed out
note: gpu sampler error (last): RuntimeError: nvidia-smi: ssh: connect to host 192.168.133.3 port 22: Operation timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
