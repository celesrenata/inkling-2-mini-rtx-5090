# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 3.15 s, aggregate completion 505.98 tok/s, tokens prompt 3866 cached 426 completion 1594

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.229 | 0.152 | 0.481 | 0.679 | 0.729 |
| queue_s | 12 | 0.020 | 0.020 | 0.024 | 0.024 | 0.024 |
| itl_ms | 1489 | 5.595 | 0.041 | 11.823 | 59.229 | 688.960 |
| tpot_ms | 12 | 5.362 | 5.296 | 10.114 | 10.681 | 10.822 |
| completion_s | 12 | 0.933 | 0.878 | 1.460 | 1.541 | 1.561 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.931, prefill tok/s 0.974

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 128.24 | 290.05 | 0.278 |
| 1 | struct | 3/3 | 414 | 131.41 | 156.68 | 0.139 |
| 2 | struct | 3/3 | 388 | 123.16 | 192.64 | 0.121 |
| 3 | struct | 3/3 | 388 | 123.16 | 157.47 | 0.165 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 79.88999999999999, "power_w_max": 80.96, "memory_used_mib_max": 17998.0, "util_pct_mean": 3.0, "energy_j_sampled": 577.1253599999999}}, "energy_j_sampled_total": 577.1253599999999, "j_per_completion_token": 0.36206107904642404, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: metrics sampler error (last): TimeoutError: timed out
note: gpu sampler error (last): RuntimeError: nvidia-smi: ssh: connect to host 192.168.133.3 port 22: Operation timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
