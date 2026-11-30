# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 5.68 s, aggregate completion 270.39 tok/s, tokens prompt 39606 cached 24576 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.330 | 0.112 | 0.703 | 0.756 | 0.769 |
| queue_s | 3 | 0.032 | 0.032 | 0.035 | 0.035 | 0.035 |
| itl_ms | 1518 | 3.088 | 0.056 | 8.132 | 13.741 | 626.593 |
| tpot_ms | 3 | 3.058 | 2.906 | 3.567 | 3.625 | 3.640 |
| completion_s | 3 | 1.893 | 1.970 | 2.098 | 2.110 | 2.113 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 270.39 | 326.96 | 0.112 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 271.57, "power_w_max": 389.68, "memory_used_mib_max": 20828.0, "util_pct_mean": 60.5, "energy_j_sampled": 1644.8430750000002}}, "energy_j_sampled_total": 1644.8430750000002, "j_per_completion_token": 1.0708613769531252, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.28 s, aggregate completion 314.89 tok/s, tokens prompt 1310 cached 108 completion 404

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.076 | 0.074 | 0.080 | 0.080 | 0.080 |
| queue_s | 3 | 0.018 | 0.018 | 0.020 | 0.020 | 0.021 |
| itl_ms | 380 | 2.765 | 0.051 | 8.359 | 16.483 | 30.088 |
| tpot_ms | 3 | 2.621 | 2.525 | 2.831 | 2.858 | 2.865 |
| completion_s | 3 | 0.427 | 0.418 | 0.465 | 0.469 | 0.470 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 314.89 | 381.12 | 0.074 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 224.755, "power_w_max": 345.4, "memory_used_mib_max": 20680.0, "util_pct_mean": 80.5, "energy_j_sampled": 294.204295}}, "energy_j_sampled_total": 294.204295, "j_per_completion_token": 0.728228452970297, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 11.22 s, aggregate completion 468.55 tok/s, tokens prompt 158415 cached 98340 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.104 | 0.192 | 2.964 | 2.965 | 2.965 |
| queue_s | 12 | 0.051 | 0.045 | 0.076 | 0.077 | 0.077 |
| itl_ms | 5176 | 5.346 | 4.433 | 14.750 | 21.115 | 97.999 |
| tpot_ms | 12 | 5.305 | 5.399 | 6.335 | 6.441 | 6.467 |
| completion_s | 12 | 3.417 | 3.207 | 5.723 | 5.724 | 5.724 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.986

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 136.90 | 192.46 | 0.145 |
| 1 | coding | 3/3 | 1317 | 117.38 | 180.70 | 0.245 |
| 2 | coding | 3/3 | 1315 | 117.21 | 190.80 | 0.193 |
| 3 | coding | 3/3 | 1089 | 97.06 | 192.56 | 0.166 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 387.0285714285714, "power_w_max": 549.03, "memory_used_mib_max": 21546.0, "util_pct_mean": 78.85714285714286, "energy_j_sampled": 4712.459580000001}}, "energy_j_sampled_total": 4712.459580000001, "j_per_completion_token": 0.8964161270686705, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.86 s, aggregate completion 562.71 tok/s, tokens prompt 5170 cached 429 completion 1608

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.230 | 0.243 | 0.274 | 0.276 | 0.276 |
| queue_s | 12 | 0.022 | 0.022 | 0.025 | 0.025 | 0.025 |
| itl_ms | 1503 | 5.615 | 0.036 | 11.971 | 37.853 | 648.697 |
| tpot_ms | 12 | 5.362 | 5.264 | 6.162 | 6.215 | 6.229 |
| completion_s | 12 | 0.943 | 0.925 | 1.066 | 1.071 | 1.072 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 0.977

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 141.38 | 186.49 | 0.246 |
| 1 | struct | 3/3 | 395 | 138.23 | 183.53 | 0.241 |
| 2 | struct | 3/3 | 407 | 142.43 | 183.39 | 0.231 |
| 3 | struct | 3/3 | 402 | 140.68 | 193.17 | 0.245 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 308.26, "power_w_max": 415.02, "memory_used_mib_max": 21012.0, "util_pct_mean": 68.0, "energy_j_sampled": 853.9353800000001}}, "energy_j_sampled_total": 853.9353800000001, "j_per_completion_token": 0.53105434079602, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
