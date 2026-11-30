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

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.31 s, aggregate completion 307.64 tok/s, tokens prompt 971 cached 111 completion 404

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.078 | 0.079 | 0.081 | 0.081 | 0.081 |
| queue_s | 3 | 0.019 | 0.017 | 0.024 | 0.025 | 0.025 |
| itl_ms | 377 | 2.781 | 0.059 | 9.203 | 16.472 | 25.721 |
| tpot_ms | 3 | 2.687 | 2.556 | 2.993 | 3.032 | 3.042 |
| completion_s | 3 | 0.437 | 0.426 | 0.483 | 0.488 | 0.489 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 307.64 | 371.92 | 0.079 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 243.565, "power_w_max": 409.33, "memory_used_mib_max": 17584.0, "util_pct_mean": 21.5, "energy_j_sampled": 324.185015}}, "energy_j_sampled_total": 324.185015, "j_per_completion_token": 0.8024381559405941, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 11.39 s, aggregate completion 495.72 tok/s, tokens prompt 118617 cached 65573 completion 5647

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.075 | 0.222 | 2.813 | 2.814 | 2.815 |
| queue_s | 12 | 0.053 | 0.051 | 0.081 | 0.082 | 0.082 |
| itl_ms | 5568 | 5.073 | 0.062 | 15.451 | 24.980 | 178.891 |
| tpot_ms | 12 | 5.011 | 5.311 | 6.434 | 6.722 | 6.794 |
| completion_s | 12 | 3.432 | 3.266 | 6.009 | 6.231 | 6.286 |

fairness (Jain): tok/s over wall 0.992, decode tok/s 0.998, prefill tok/s 0.997

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 134.84 | 187.12 | 0.201 |
| 1 | coding | 3/3 | 1263 | 110.87 | 202.32 | 0.240 |
| 2 | coding | 3/3 | 1536 | 134.84 | 200.51 | 0.213 |
| 3 | coding | 3/3 | 1312 | 115.17 | 210.38 | 0.231 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 449.6771428571429, "power_w_max": 570.14, "memory_used_mib_max": 18350.0, "util_pct_mean": 93.14285714285714, "energy_j_sampled": 5423.953855}}, "energy_j_sampled_total": 5423.953855, "j_per_completion_token": 0.9605018337170178, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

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
