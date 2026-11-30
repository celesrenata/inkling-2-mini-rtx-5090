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
