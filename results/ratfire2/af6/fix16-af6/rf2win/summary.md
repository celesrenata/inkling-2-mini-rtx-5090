# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.39 s, aggregate completion 350.26 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.301 | 0.162 | 0.565 | 0.600 | 0.609 |
| queue_s | 3 | 0.043 | 0.031 | 0.068 | 0.072 | 0.073 |
| itl_ms | 1509 | 2.306 | 0.033 | 8.115 | 13.248 | 205.844 |
| tpot_ms | 3 | 2.270 | 2.055 | 2.726 | 2.786 | 2.801 |
| completion_s | 3 | 1.461 | 1.212 | 1.958 | 2.024 | 2.041 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 350.26 | 440.51 | 0.162 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.18 s, aggregate completion 341.95 tok/s, tokens prompt 971 cached 111 completion 404

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.069 | 0.070 | 0.072 | 0.072 | 0.072 |
| queue_s | 3 | 0.017 | 0.016 | 0.020 | 0.021 | 0.021 |
| itl_ms | 380 | 2.543 | 0.048 | 8.163 | 14.149 | 21.918 |
| tpot_ms | 3 | 2.431 | 2.467 | 2.675 | 2.694 | 2.698 |
| completion_s | 3 | 0.394 | 0.406 | 0.414 | 0.415 | 0.415 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 341.95 | 412.26 | 0.070 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.14 s, aggregate completion 605.70 tok/s, tokens prompt 118617 cached 65573 completion 6144

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.850 | 0.177 | 2.212 | 2.212 | 2.212 |
| queue_s | 12 | 0.046 | 0.029 | 0.084 | 0.084 | 0.084 |
| itl_ms | 6052 | 4.808 | 3.299 | 13.975 | 20.269 | 177.577 |
| tpot_ms | 12 | 4.747 | 4.922 | 5.792 | 5.918 | 5.949 |
| completion_s | 12 | 3.276 | 2.936 | 4.985 | 5.199 | 5.252 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.998, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 151.43 | 204.08 | 0.181 |
| 1 | coding | 3/3 | 1536 | 151.43 | 201.70 | 0.173 |
| 2 | coding | 3/3 | 1536 | 151.43 | 212.51 | 0.184 |
| 3 | coding | 3/3 | 1536 | 151.43 | 226.09 | 0.169 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.39 s, aggregate completion 676.86 tok/s, tokens prompt 3866 cached 426 completion 1617

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.182 | 0.189 | 0.241 | 0.241 | 0.241 |
| queue_s | 12 | 0.022 | 0.021 | 0.027 | 0.028 | 0.028 |
| itl_ms | 1509 | 4.645 | 1.096 | 12.593 | 50.871 | 159.790 |
| tpot_ms | 12 | 4.392 | 4.312 | 5.499 | 5.519 | 5.524 |
| completion_s | 12 | 0.770 | 0.758 | 0.956 | 0.976 | 0.980 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.982

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 169.11 | 216.27 | 0.186 |
| 1 | struct | 3/3 | 415 | 173.72 | 228.89 | 0.193 |
| 2 | struct | 3/3 | 402 | 168.27 | 225.50 | 0.195 |
| 3 | struct | 3/3 | 396 | 165.76 | 240.17 | 0.185 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
