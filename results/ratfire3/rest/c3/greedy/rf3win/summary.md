# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.31 s, aggregate completion 355.10 tok/s, tokens prompt 29793 cached 16384 completion 1532

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.281 | 0.131 | 0.535 | 0.571 | 0.580 |
| queue_s | 3 | 0.025 | 0.025 | 0.025 | 0.025 | 0.025 |
| itl_ms | 1512 | 2.292 | 0.040 | 7.907 | 12.360 | 219.834 |
| tpot_ms | 3 | 2.269 | 2.195 | 2.402 | 2.421 | 2.425 |
| completion_s | 3 | 1.437 | 1.371 | 1.665 | 1.691 | 1.697 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 355.10 | 440.69 | 0.131 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 330.3933333333334, "power_w_max": 439.44, "memory_used_mib_max": 19430.0, "util_pct_mean": 82.0, "energy_j_sampled": 1513.4153100000003}}, "energy_j_sampled_total": 1513.4153100000003, "j_per_completion_token": 0.9878690013054833, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 2, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.32 s, aggregate completion 335.33 tok/s, tokens prompt 1059 cached 135 completion 444

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.071 | 0.070 | 0.074 | 0.075 | 0.075 |
| queue_s | 3 | 0.018 | 0.017 | 0.022 | 0.023 | 0.023 |
| itl_ms | 414 | 2.678 | 0.063 | 8.074 | 16.166 | 20.043 |
| tpot_ms | 3 | 2.513 | 2.437 | 2.648 | 2.667 | 2.672 |
| completion_s | 3 | 0.441 | 0.446 | 0.473 | 0.475 | 0.476 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 444 | 335.33 | 397.77 | 0.070 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 208.70999999999998, "power_w_max": 348.34, "memory_used_mib_max": 19356.0, "util_pct_mean": 3.0, "energy_j_sampled": 280.50624}}, "energy_j_sampled_total": 280.50624, "j_per_completion_token": 0.6317708108108108, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 13.39 s, aggregate completion 675.64 tok/s, tokens prompt 178797 cached 98349 completion 9044

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.238 | 0.198 | 3.326 | 3.326 | 3.327 |
| queue_s | 18 | 0.032 | 0.028 | 0.042 | 0.060 | 0.065 |
| itl_ms | 8911 | 6.230 | 0.065 | 17.668 | 58.045 | 651.880 |
| tpot_ms | 18 | 6.146 | 6.038 | 7.678 | 8.184 | 8.311 |
| completion_s | 18 | 4.324 | 3.620 | 7.075 | 7.468 | 7.567 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.998, prefill tok/s 0.998

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 114.45 | 172.28 | 0.195 |
| 1 | coding | 3/3 | 1448 | 108.17 | 151.41 | 0.197 |
| 2 | coding | 3/3 | 1456 | 108.77 | 157.28 | 0.191 |
| 3 | coding | 3/3 | 1536 | 114.75 | 172.42 | 0.185 |
| 4 | coding | 3/3 | 1536 | 114.75 | 158.71 | 0.199 |
| 5 | coding | 3/3 | 1536 | 114.75 | 164.13 | 0.241 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 5, "gpus": {"0": {"power_w_mean": 350.248, "power_w_max": 540.26, "memory_used_mib_max": 20352.0, "util_pct_mean": 60.2, "energy_j_sampled": 5304.10196}}, "energy_j_sampled_total": 5304.10196, "j_per_completion_token": 0.5864774391862008, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 15, "contaminated": []}
note: gpu sampler error (last): RuntimeError: nvidia-smi: ssh: connect to host 192.168.133.3 port 22: Operation timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 6x16Ki  mix=homog:struct  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 3.93 s, aggregate completion 685.39 tok/s, tokens prompt 6380 cached 813 completion 2693

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 0.226 | 0.203 | 0.360 | 0.361 | 0.361 |
| queue_s | 18 | 0.023 | 0.022 | 0.029 | 0.030 | 0.031 |
| itl_ms | 2522 | 6.808 | 4.129 | 16.466 | 65.860 | 402.619 |
| tpot_ms | 18 | 6.514 | 6.727 | 8.026 | 8.109 | 8.130 |
| completion_s | 18 | 1.195 | 1.181 | 1.396 | 1.423 | 1.429 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.990, prefill tok/s 0.980

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 444 | 113.00 | 141.95 | 0.184 |
| 1 | struct | 3/3 | 465 | 118.35 | 138.38 | 0.114 |
| 2 | struct | 3/3 | 443 | 112.75 | 177.00 | 0.218 |
| 3 | struct | 3/3 | 466 | 118.60 | 157.79 | 0.203 |
| 4 | struct | 3/3 | 440 | 111.98 | 142.02 | 0.173 |
| 5 | struct | 3/3 | 435 | 110.71 | 172.89 | 0.218 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 318.75333333333333, "power_w_max": 455.82, "memory_used_mib_max": 19888.0, "util_pct_mean": 78.0, "energy_j_sampled": 1317.25174}}, "energy_j_sampled_total": 1317.25174, "j_per_completion_token": 0.4891391533605644, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
