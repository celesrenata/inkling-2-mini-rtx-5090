# Workstream E: observability and memory (Phase II)

## A1. Patch documentation regrouped
Result: `docs/patch-index.md` (the full tables, evidence lines and dependency notes). No patch file or Nix path was moved, so `flake.nix` and `nix/` are untouched and the build is unchanged; the series are chosen by filename prefix and directory (`flake.nix:21-40`, `nix/k8v4.nix:6-7`, `nix/kivi.nix:6`, `nix/fuse.nix:7-11`), which makes a move unsafe without a Nix build, and this step ran no Nix.

| Category | Members |
|---|---|
| Correctness / reliability | `0002`, `0012`, `0021`, `0022` |
| Production optimization | `0003..0008` readers, `patches-fuse`, `patches-expert`, `patches-prefill` |
| Experimental research | `0009`, `0010`, `0011`, `0013..0015` (k8v4), `0016..0020` (kivi5 family) |
| Integration / deployment | `0001` (PR #702), `patches-ultra`, `patches-iq`, `flake.nix` and `nix/` |

Upstream candidates (all conditional on PR #702, open and conflicting per `patches/README.md:2`): `0012` (with 0011), `0022` and `0021` (with 0016..0020), `0010` (after #702). `patches-ultra` is already upstream PRs #750 and #799. Reasons and conditions: `docs/patch-index.md`, "Upstream-contribution candidates". The ledger lists 0012, 0022 and 0010 (`docs/execution-ledger.md:20`); this review adds 0021 and states that none can go upstream alone.

Divergence check: every patch is gated by env variable, flag, or sits on the PR #702 stack; the one exception noted is that 0003, 0007 and 0008 change the default NVFP4 reader (`patches/README.md:12,16,17`).

### Ledger-update section (for the integrator; `docs/execution-ledger.md` not edited here)
- AD-1 row (`docs/execution-ledger.md:20`): replace "Patch regroup is WP-A1" with "WP-A1 done: grouping in `docs/patch-index.md`, no files moved. Upstream candidates: 0012 (with 0011), 0022 and 0021 (with 0016..0020), 0010 (after #702)."
- Add a WP-A1 status row: done, docs only, no GPU measurement involved.

## P6-4. Metrics map, gaps, sidecar and dashboards
Basalt pin `6035661e` (`/tmp/basalt`). Nothing here was measured on a GPU or against a live Basalt: the sidecar selftest runs on synthetic fixtures, the Grafana JSON is valid JSON, the YAML files parse (Ruby `YAML.load_file`), and `promtool` and `nvidia-smi` were not available on the Mac, so the PromQL and the `nvidia-smi dmon` parsing are unexercised against real output.

### Sources
- Prometheus text: `GET /metrics?format=prometheus` (`serve/handler.py:441-460`, `serve/prometheus.py:170-266`).
- JSON `GET /metrics` (`serve/service.py:963-1015`): adds `requests` (the last 12 finished, `service.py:69,1983-1990`), per-GPU `expert_slots`, `h2d_gbps` and `vram_parts` (`serve/engine/console.py:233-247`).
- JSON `GET /slots` (`serve/handler.py:515-519`, rows built at `service.py:886-900`): per slot `n_ctx`, `ctx_used`, `is_processing`, and `hit` expert shares (`console.py:143-160`).
- `GET /api/monitor` holds full prompts, outputs and tool arguments (`serve/monitor.py:94-110,165-182,237-240`). It is not a telemetry source.

### Metric map
| Required metric | Basalt today | Gap and how it is covered |
|---|---|---|
| Active / queued requests | `basalt_requests_running`, `basalt_requests_waiting` (`prometheus.py:184-187`) | none |
| KV capacity and positions | not in Prometheus. `/slots` has `n_ctx`, `ctx_used` per slot; KV bytes per card in `vram_parts.kv` (`console.py:245`) | sidecar: `inkling2_kv_capacity_tokens`, `_used_tokens`, `_used_ratio`, `inkling2_kv_slot_context_{tokens,ratio}`, `inkling2_gpu_vram_part_bytes` |
| KV fragmentation | none (no such field in `serve/`) | not measurable from outside. `--kv-pool off` gives each slot a fixed whole-context KV (`config.py:294`), so there is nothing to fragment in that mode. Proposed Basalt patch if the pool is used: export pool free-block count and largest free run. `used_ratio` is occupancy, not fragmentation |
| Prefix-cache hit rate | `basalt_prefix_cache_hit_tokens_total` / `_query_tokens_total` (`prometheus.py:194-195`); hit = `reused`, query = `prompt` totals (`service.py:1960-1964`) | none; dashboard divides the two rates |
| Context distribution | none (only `max_context`, `prometheus.py:221`). Per request `prompt_tokens`, `output_tokens` in the 12-entry list | sidecar histograms `inkling2_request_prompt_tokens`, `_output_tokens` |
| Prefill / decode throughput | gauges `basalt_prefill_tokens_per_second`, `basalt_decode_tokens_per_second` (`prometheus.py:217-220`), plus token counters and `*_seconds_total` | the gauges read 0 when the model is not busy or generating (`service.py:995-997`); use counter rates for history |
| Speculative acceptance | `basalt_draft_tokens_total`, `_accepted_total` (`prometheus.py:202-205`) | none |
| TTFT, ITL, latency | `basalt_time_to_first_token_seconds`, `basalt_time_per_output_token_seconds`, `basalt_request_duration_seconds` (`prometheus.py:208-210`) | ITL is per request, `decode_ms / output_tokens` (`prometheus.py:61-62`): a mean over a request, not per-gap |
| Failures | `basalt_requests_finished_total{finished_reason}` with `stop, length, error, cancel, disconnect` (`prometheus.py:197-200`, `service.py:1469,1783,1931-1936`) | none |
| Admission rejections | only `basalt_conversation_parking_refused_total` (`prometheus.py:237-240`). Rejections are HTTP replies (`handler.py:544-737`, VRAM gate `config.py:642`) with no counter | missing. Proposed: `basalt_admission_rejected_total{reason}` bumped where `Monitor.json` already sees every status code (`monitor.py:249-278`), using only the status code and a fixed reason enum |
| Truncation | output hitting its cap = `finished_reason="length"` (`service.py:1469`). the option that clamps `max_tokens` to the remaining context instead of rejecting with 400 (`config.py:598`) has no counter | partial. Proposed: `basalt_context_truncated_total` where the clamp applies |
| Tool-call failures | none; parser failures raise in `parse_tool_call` (`serve/frontend.py:1037`) | missing. Proposed: `basalt_tool_call_failures_total` incremented at the parse error, no names or arguments |
| Resident experts | JSON only: per-GPU `expert_slots` (`console.py:246`); `basalt_experts`, `basalt_experts_spilled` (`prometheus.py:231-235`) | sidecar `inkling2_gpu_resident_expert_slots` |
| Expert-cache misses | per-slot `hit.vram/peer/cpu` shares and rates in `/slots` (`console.py:143-160`); per request `hit_rate` (`service.py:1952`) | sidecar `inkling2_expert_lookup_share{tier}` and `inkling2_expert_rate_per_second{path}`; miss share = 1 - `vram` |
| CPU offload | same data: `cpu` tier share is lookups served from RAM (`console.py:147-148`) | via `tier="cpu"` |
| PCIe volume | `h2d_gbps` is a measured link rate, not volume (`console.py:202,246`); per-request `pcie_share` (`service.py:1955`) | sidecar `inkling2_gpu_pcie_bytes_total{direction}` from `nvidia-smi dmon -s t` MB/s times elapsed time (an estimate), and `inkling2_gpu_h2d_measured_gbps` |
| GPU util / memory / temp / power | `basalt_gpu_*` (`prometheus.py:246-259`, NVML in `util/telemetry.py:150-175`) | none. The sidecar also reads `nvidia-smi` because it needs power samples for energy |
| Energy per task | none | sidecar: `inkling2_gpu_energy_joules_total` and per-task `inkling2_task_energy_joules` |

### Sidecar design (`tools/inkling2-metrics/inkling2_metrics.py`, stdlib Python)
- Polls `nvidia-smi`, Basalt `/metrics` (JSON) and `/slots` every 5 s; serves `inkling2_*` at `/metrics` on `127.0.0.1:9109`. Missing sources show as `inkling2_source_up{source}=0`; nothing raises.
- Energy: trapezoid over `power.draw` per GPU, a counter that starts at sidecar start. Per-task energy: each newly seen finished request (first poll is history and is skipped) gets the integral of summed board power over `[time, time+duration_s]`, divided at each segment by the number of visible finished requests overlapping it. This is gross energy (idle draw included) and an approximation: the list holds 12 requests, more than 12 finishes in one interval are lost, and a request that started before the first power sample is counted in `inkling2_tasks_unattributed_total` instead of getting a figure.
- Privacy: the sidecar never calls `/api/monitor`, `/api/logs` or `/v1/*`. It copies named numeric fields only (`_num` rejects strings and bools). Label values are the GPU index, slot id, fixed tier/path/part/direction names and the finish-reason allow-list; other strings pass `_label` (identifier charset) or become `other`. Request ids, paths, model text and tool names are never labels. The selftest seeds a canary string into every string field a prompt could ride in (`prompt`, `path`, `tool_calls[].arguments`, `engine.note`, GPU `name`, `monitor.output`) and asserts it is absent from the output and that label keys are a fixed set. `prometheus-scrape.example.yml` repeats the rule and keeps only the documented `basalt_*` families.
- The Basalt Prometheus output itself carries only `model_name`, `finished_reason`, `state`, and GPU `name` as label text (`prometheus.py:181,200,216,248`); no request content.

### Files
- `tools/inkling2-metrics/inkling2_metrics.py` (sidecar and `--selftest`)
- `tools/inkling2-metrics/grafana-inkling2-capacity.json` (import with a Prometheus datasource; variable `model`)
- `tools/inkling2-metrics/prometheus-scrape.example.yml`, `inkling2-alerts.example.yml`

### Verification run
`python3 tools/inkling2-metrics/inkling2_metrics.py --selftest` on the Mac (Python 3.13): `selftest ok (27 metric families)`. It covers nvidia-smi and dmon parsing, energy integration against hand-computed joules, overlap sharing, the canary no-leak check and failed-source handling. No GPU run.

### Ledger-update section (for the integrator; `docs/execution-ledger.md` not edited here)
- P6-4: done as design plus sidecar and dashboards. Three Basalt counters (admission rejections, context truncation, tool-call failures) and KV fragmentation need Basalt patches, not written here. Live validation on the 5090 host (real `nvidia-smi`, `dmon`, PromQL against a live scrape) is still open.
