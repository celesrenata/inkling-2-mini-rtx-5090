# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 0, errors 3 {'ConnectionResetError': 3}, cancelled 0 {}
wall 0.05 s, aggregate completion 0.00 tok/s, tokens prompt 0 cached 0 completion 0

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

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 35.545, "power_w_max": 35.69, "memory_used_mib_max": 937.0, "util_pct_mean": 6.5, "energy_j_sampled": 7.571085}}, "energy_j_sampled_total": 7.571085, "j_per_completion_token": null, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: /metrics unreachable (RemoteDisconnected): no server metrics for this cell

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 0, errors 3 {'ConnectionResetError': 2, 'RemoteDisconnected': 1}, cancelled 0 {}
wall 0.03 s, aggregate completion 0.00 tok/s, tokens prompt 0 cached 0 completion 0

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

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 36.379999999999995, "power_w_max": 36.6, "memory_used_mib_max": 937.0, "util_pct_mean": 5.5, "energy_j_sampled": 7.348759999999999}}, "energy_j_sampled_total": 7.348759999999999, "j_per_completion_token": null, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: /metrics unreachable (ConnectionResetError): no server metrics for this cell

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 0, errors 12 {'RemoteDisconnected': 6, 'ConnectionResetError': 6}, cancelled 0 {}
wall 0.05 s, aggregate completion 0.00 tok/s, tokens prompt 0 cached 0 completion 0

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

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 35.455, "power_w_max": 35.68, "memory_used_mib_max": 937.0, "util_pct_mean": 6.5, "energy_j_sampled": 6.949179999999999}}, "energy_j_sampled_total": 6.949179999999999, "j_per_completion_token": null, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: /metrics unreachable (ConnectionResetError): no server metrics for this cell

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 0, errors 12 {'ConnectionResetError': 5, 'RemoteDisconnected': 7}, cancelled 0 {}
wall 0.05 s, aggregate completion 0.00 tok/s, tokens prompt 0 cached 0 completion 0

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

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 35.18, "power_w_max": 35.2, "memory_used_mib_max": 937.0, "util_pct_mean": 7.0, "energy_j_sampled": 8.126579999999999}}, "energy_j_sampled_total": 8.126579999999999, "j_per_completion_token": null, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: /metrics unreachable (ConnectionResetError): no server metrics for this cell
