# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.26 s, aggregate completion 322.70 tok/s, tokens prompt 971 cached 111 completion 405

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.070 | 0.070 | 0.073 | 0.074 | 0.074 |
| queue_s | 3 | 0.017 | 0.017 | 0.020 | 0.020 | 0.020 |
| itl_ms | 375 | 2.723 | 0.068 | 8.081 | 14.753 | 22.190 |
| tpot_ms | 3 | 2.594 | 2.585 | 2.610 | 2.612 | 2.612 |
| completion_s | 3 | 0.418 | 0.435 | 0.438 | 0.438 | 0.438 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 405 | 322.70 | 385.44 | 0.070 |

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 278.32500000000005, "power_w_max": 380.79, "memory_used_mib_max": 18868.0, "util_pct_mean": 88.5, "energy_j_sampled": 349.57620000000014}}, "energy_j_sampled_total": 349.57620000000014, "j_per_completion_token": 0.8631511111111114, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: /metrics unreachable (TimeoutError): no server metrics for this cell
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
