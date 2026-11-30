# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 0, errors 3 {'server_error:{\'type\': \'server_error\', \'message\': "the engine ended (no exit status), last error in its log: basalt: error: inkling2 experts_gate_up: the experts\' formats or shape; the next request restarts it"}': 3}, cancelled 0 {}
wall 22.74 s, aggregate completion 0.00 tok/s, tokens prompt 0 cached 0 completion 0

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 0 | - | - | - | - | - |
| queue_s | 0 | - | - | - | - | - |
| itl_ms | 0 | - | - | - | - | - |
| tpot_ms | 0 | - | - | - | - | - |
| completion_s | 0 | - | - | - | - | - |

fairness (Jain): tok/s over wall -, decode tok/s -, prefill tok/s -

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 0/3 | 0 | 0.00 | - | - |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 12, "gpus": {"0": {"power_w_mean": 79.39833333333333, "power_w_max": 100.8, "memory_used_mib_max": 14604.0, "util_pct_mean": 14.0, "energy_j_sampled": 1893.2757450000001}}, "energy_j_sampled_total": 1893.2757450000001, "j_per_completion_token": null, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 0, errors 3 {'server_error:{\'type\': \'server_error\', \'message\': "the engine ended (no exit status), last error in its log: basalt: error: inkling2 experts_gate_up: the experts\' formats or shape; the next request restarts it"}': 3}, cancelled 0 {}
wall 22.02 s, aggregate completion 0.00 tok/s, tokens prompt 0 cached 0 completion 0

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 0 | - | - | - | - | - |
| queue_s | 0 | - | - | - | - | - |
| itl_ms | 0 | - | - | - | - | - |
| tpot_ms | 0 | - | - | - | - | - |
| completion_s | 0 | - | - | - | - | - |

fairness (Jain): tok/s over wall -, decode tok/s -, prefill tok/s -

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 0/3 | 0 | 0.00 | - | - |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 11, "gpus": {"0": {"power_w_mean": 77.19636363636363, "power_w_max": 99.78, "memory_used_mib_max": 14604.0, "util_pct_mean": 12.909090909090908, "energy_j_sampled": 1746.7487250000001}}, "energy_j_sampled_total": 1746.7487250000001, "j_per_completion_token": null, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 0, errors 12 {"server_error:{'type': 'server_error', 'message': 'the engine stopped while this request waited; it was not sent; the next request restarts it'}": 9, 'server_error:{\'type\': \'server_error\', \'message\': "the engine ended (no exit status), last error in its log: basalt: error: inkling2 experts_gate_up: the experts\' formats or shape; the next request restarts it"}': 3}, cancelled 0 {}
wall 22.58 s, aggregate completion 0.00 tok/s, tokens prompt 0 cached 0 completion 0

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 0 | - | - | - | - | - |
| queue_s | 0 | - | - | - | - | - |
| itl_ms | 0 | - | - | - | - | - |
| tpot_ms | 0 | - | - | - | - | - |
| completion_s | 0 | - | - | - | - | - |

fairness (Jain): tok/s over wall -, decode tok/s -, prefill tok/s -

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 0/3 | 0 | 0.00 | - | - |
| 1 | coding | 0/3 | 0 | 0.00 | - | - |
| 2 | coding | 0/3 | 0 | 0.00 | - | - |
| 3 | coding | 0/3 | 0 | 0.00 | - | - |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 9, "gpus": {"0": {"power_w_mean": 75.38777777777779, "power_w_max": 96.77, "memory_used_mib_max": 14604.0, "util_pct_mean": 11.444444444444445, "energy_j_sampled": 1728.8338250000002}}, "energy_j_sampled_total": 1728.8338250000002, "j_per_completion_token": null, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: gpu sampler error (last): RuntimeError: nvidia-smi: ssh: connect to host 192.168.133.3 port 22: Operation timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 0, errors 12 {'server_error:{\'type\': \'server_error\', \'message\': "the engine ended (no exit status), last error in its log: basalt: error: inkling2 experts_gate_up: the experts\' formats or shape; the next request restarts it"}': 3, "server_error:{'type': 'server_error', 'message': 'the engine stopped while this request waited; it was not sent; the next request restarts it'}": 9}, cancelled 0 {}
wall 22.50 s, aggregate completion 0.00 tok/s, tokens prompt 0 cached 0 completion 0

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 0 | - | - | - | - | - |
| queue_s | 0 | - | - | - | - | - |
| itl_ms | 0 | - | - | - | - | - |
| tpot_ms | 0 | - | - | - | - | - |
| completion_s | 0 | - | - | - | - | - |

fairness (Jain): tok/s over wall -, decode tok/s -, prefill tok/s -

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 0/3 | 0 | 0.00 | - | - |
| 1 | struct | 0/3 | 0 | 0.00 | - | - |
| 2 | struct | 0/3 | 0 | 0.00 | - | - |
| 3 | struct | 0/3 | 0 | 0.00 | - | - |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 13, "gpus": {"0": {"power_w_mean": 72.4523076923077, "power_w_max": 99.95, "memory_used_mib_max": 14604.0, "util_pct_mean": 14.615384615384615, "energy_j_sampled": 1942.79043}}, "energy_j_sampled_total": 1942.79043, "j_per_completion_token": null, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
