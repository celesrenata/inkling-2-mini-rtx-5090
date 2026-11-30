# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 0, errors 3 {'ConnectionResetError': 3}, cancelled 0 {}
wall 0.04 s, aggregate completion 0.00 tok/s, tokens prompt 0 cached 0 completion 0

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

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 35.31, "power_w_max": 35.34, "memory_used_mib_max": 938.0, "util_pct_mean": 4.5, "energy_j_sampled": 6.9560699999999995}}, "energy_j_sampled_total": 6.9560699999999995, "j_per_completion_token": null, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: /metrics unreachable (RemoteDisconnected): no server metrics for this cell
