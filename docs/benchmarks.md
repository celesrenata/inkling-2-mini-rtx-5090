# Benchmarks

Raw evidence lives under `results/`. Every number here was copied from a raw file.

## 2026-11-27 Basalt baseline (pinned 6035661e, no patches)

- Evidence: `results/2026-11-27-basalt-baseline/` (`bench-kv-*.txt`, parity logs, `run.sh`).
- Host: esnixi, RTX 5090, power limit 575 W, SM clock about 2.85 GHz while running, 60 to 66 C. Driver 620.70.06.
- Pack: `Inkling-2-Mini-NVFP4-MX8.basalt`, 19,606,374,189 bytes, sha256 `28ec70723feaa037942a02f55b9d5e898276f3e62a3b1fa083745f932a041b99`. Not yet compared with a published hash.
- Command: `basalt-bench --model PACK -t conv,struct,prose -p 16384,65536,131072 --seed 1 -- --kv KV --max-context 262144`. DSpark on (engine default). One run each, cold.
- NVML was unavailable inside the bench process, so PCIe link and clocks come from separate `nvidia-smi` queries.

| KV | conv tok/s | struct tok/s | prose tok/s | prefill 16K | prefill 64K | prefill 128K |
|---|---:|---:|---:|---:|---:|---:|
| fp8 | 356 | 730 | 278 | 21,270 | 17,097 | 12,074 |
| int8 | 325 | 678 | 296 | 20,902 | 16,620 | 11,822 |
| fp16 | 333 | 746 | 269 | 20,910 | 16,748 | 12,058 |

Differences between KV formats are within run-to-run noise at short context (draft length varied 1.52 to 2.29 on conv). Single runs; no variance estimate yet.

Parity (all exit 0): `inkling2_kv_int8_parity`, `inkling2_kernels_parity`, `inkling2_experts_parity` on the pinned build; `inkling2_kv_nvfp4_parity` on the PR #702 build (max relative error about 7e-4 at depth 131072, kernel vs its own reference, not a model-quality result).

Host RAM read: 48.6 GB/s (`basalt-bench --hardware`).

## Decision (user, 2026-11-27)
fp8 is the comparison baseline. fp16 and int8 get no further time. Focus is NVFP4 KV versus fp8.

## Not yet measured
PCIe bandwidth under load, decode at 32K to 512K, NVFP4 KV end to end, KLD quality gate, concurrency, spill, the Qwen baseline on the same harness.
