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

## P4-4 and P4-1. Historical-KV over PCIe: arithmetic, verdict and measurement plan
Nothing here was run on a GPU. The only thing executed is the CPU arithmetic helper `tools/kv-tier-arith/kv_tier_arith.py` (stdlib Python; `--selftest` passed on the Mac, output `selftest ok`). Basalt pin `6035661e` (`/tmp/basalt`, read only).

### Inputs
| Input | Value | Source | Status |
|---|---|---|---|
| Full-attention visits per token | 8 (layers 5, 11, 17, 23; the loop re-reads L11 and L17 three times each) | `docs/model-contract.md:27-28` | verified-from-source (derived) |
| KV bytes per position, all 8 visits | fp8 16,384 B; kivi5 10,496 B; NVFP4 10,240 B | fp8: `docs/model-contract.md:84`; kivi5, NVFP4: `docs/kv-kivi.md:37-39` | from docs; the helper rebuilds each from row sizes (8 visits x 8 heads x row bytes) |
| History KV is read once per decode window, all visits | each visit has its own cache (48 cache slots, `docs/model-contract.md:21`), so every position of every full visit is read per window | `docs/model-contract.md:21,83-84` | assumption: the reader is dense, no top-k selection. The relative-bias attention has no indexer in the contract |
| Decode window | 9.43 ms at 32K, 12.09 ms at 262K (verify, per window); the brief's range is 9 to 12 ms | `docs/profile.md:10,22` | measured at those depths only. The window at 512K and 1M is not measured; attention reads alone grow linearly with depth (`docs/kv-precision.md:56`), so the window there will exceed 12 ms |
| PCIe 4.0 x16 | 31.5 GB/s per direction theoretical (16 GT/s x 16 x 128/130 / 8) | spec arithmetic, checked in the selftest | theoretical |
| PCIe achievable | 25 GB/s | none | **estimate**, not measured. `docs/hardware-characterization.md:32` lists link speed and bandwidth under load as unmeasured, and the 3900X host reports Gen1 at idle (power state) |
| Host RAM read | 48.6 GB/s | `docs/benchmarks.md:23` | measured (`basalt-bench --hardware`) |

Whether the host link is really x16 Gen4 is unverified: the board and slot layout are not in `docs/hardware-characterization.md`.

### Arithmetic
Bytes per window = context x bytes per position. Required rate = bytes / window. Reproduce with `python3 tools/kv-tier-arith/kv_tier_arith.py`.

| Context | Format | History GiB | GB/s @9 ms | GB/s @12 ms | x of 25 GB/s link @12 ms | Max share fetchable per window @25 GB/s (9 / 12 ms) |
|---|---|---:|---:|---:|---:|---|
| 256K | fp8 | 4.00 | 477 | 358 | 14.3 | 5.2% / 7.0% |
| 256K | kivi5 | 2.56 | 306 | 229 | 9.2 | 8.2% / 10.9% |
| 256K | nvfp4 | 2.50 | 298 | 224 | 8.9 | 8.4% / 11.2% |
| 512K | fp8 | 8.00 | 954 | 716 | 28.6 | 2.6% / 3.5% |
| 512K | kivi5 | 5.12 | 611 | 459 | 18.3 | 4.1% / 5.5% |
| 512K | nvfp4 | 5.00 | 597 | 447 | 17.9 | 4.2% / 5.6% |
| 1M | fp8 | 16.00 | 1909 | 1432 | 57.3 | 1.3% / 1.7% |
| 1M | kivi5 | 10.25 | 1223 | 917 | 36.7 | 2.0% / 2.7% |
| 1M | nvfp4 | 10.00 | 1193 | 895 | 35.8 | 2.1% / 2.8% |

Context sizes are 262,144, 524,288 and 1,048,576 tokens. 1M fp8 = 16 GiB matches `docs/model-contract.md:85`. "Max share fetchable" assumes the transfer can use the entire window and add nothing to it, which is the best case.

### Verdict (estimate-based; the 25 GB/s link figure and the dense-read assumption are the load-bearing guesses)
- **Streaming the whole history over PCIe each window is infeasible.** It needs 224 to 1,909 GB/s against a 31.5 GB/s theoretical link: 7x (256K NVFP4, 12 ms) up to 60x (1M fp8, 9 ms) over the ceiling, so no plausible error in the 25 GB/s estimate changes the answer. Even host RAM (48.6 GB/s measured) is below the 256K need in every format.
- **The quantized formats help but do not close the gap.** kivi5 and NVFP4 cut bytes by about 36 to 38% against fp8, a factor of 1.6, versus a gap of 9x or more.
- **A partial tier can only offload a small share.** At 256K, 5% to 11% of the history could cross the link per window; at 1M, 1.3% to 2.8%. Anything larger adds time to the window instead of hiding behind it, and the transfer would compete with the expert-spill traffic the engine already puts on the same link when `--expert-cache` is below the full set.
- **What would work, if tiering is wanted at all:** reading only a selected subset (top-k blocks or recent-plus-landmarks), which changes model output and so needs the quality gate, or keeping the whole KV in VRAM. In VRAM, 1M NVFP4 or kivi5 is 10 to 10.25 GiB against 16 GiB for fp8; `docs/model-contract.md:85` says fp8 at 1M does not fit beside the weights, and whether 10 GiB does (pack 19.6 GB per `docs/benchmarks.md:9`, with experts spilling to RAM) is not measured.
- **Basalt at the pin has no KV streaming for Inkling 2.** `kv_resident` (`--kv-resident`) appears only in `src/dense`, `src/models/qwen35` and `src/models/qwen4exp` (grep of `src` and `include`); `src/models/inkling2` has none. Inkling 2's elastic KV is VRAM-only (`include/basalt/core/elastic_kv.hpp:11`, base 32,768 cells).
- Recommendation: no implementation work on historical-KV tiering before P4-1 numbers exist. If measured PCIe under load were 3x the estimate (about 75 GB/s, above the theoretical ceiling) the verdict would still hold.

### Measurement plan (P4-1; not executed). Host: the 5090 machine `esnixi` (Ryzen 9 3900X, one NUMA node per `docs/hardware-characterization.md:12`)
Run in a window with the production service stopped. Save raw output under `results/<date>-p4-1/` and copy numbers from those files. Steps 1 to 3 need no GPU load except where stated.

**1. Topology (read only).**
```
numactl -H; lscpu | grep -i -E 'numa|model name|L3'
lspci -tv
nvidia-smi topo -m
GPU=$(lspci -D | awk '/NVIDIA.*VGA|NVIDIA.*3D/{print $1; exit}')
sudo lspci -vv -s "$GPU" | grep -E 'LnkCap|LnkSta'          # capability vs current speed/width
for n in /sys/class/nvme/nvme*; do echo "$n $(cat $n/address)"; done   # then lspci -vv -s <addr> | grep -E 'LnkCap|LnkSta'
```
Record: GPU slot width and generation, the NVMe devices' slot widths, and whether any NVMe hangs off the chipset (shares the chipset uplink) instead of the CPU. Expect a single NUMA node, so `numactl --cpunodebind/--membind` adds nothing and is skipped.

**2. PCIe under load.**
```
nvidia-smi --query-gpu=pcie.link.gen.current,pcie.link.gen.max,pcie.link.width.current,pcie.link.width.max --format=csv -l 1 > link-trace.csv &
nvidia-smi dmon -s t -d 1 -o T > dmon-pcie.txt &          # rxpci / txpci MB/s
```
- (a) Idle link rate: `basalt-bench --hardware` prints per-GPU PCIe link and H2D speed (`src/program/bench_main.cpp:293,958`). Take it with the GPU busy (start a decode first), since the idle link may report Gen1.
- (b) The probe's own burst test: `basalt-probe --model PACK -- --kv fp8` prints a `link dev=N h2d_gbps= d2h_gbps= burst_mib=64` line (`src/program/probe_rates.cpp:160-196`: six 64 MiB pinned bursts, best of six, both directions). It is a single quiet-link best case.
- (c) With an active decode: run `basalt-bench --model PACK -t prose -p 131072 --seed 1 -- --kv fp8 --max-context 262144` (the baseline form from `docs/benchmarks.md:7`) while `dmon` logs, then repeat with a deliberately small `--expert-cache` (step 4) so experts stream. Report peak and mean rxpci/txpci next to verify ms per window. Compare the peak with (a); the gap is the headroom a KV tier could use.
- (d) Optional contention test: run (b)'s copy loop (or CUDA samples `bandwidthTest --memory=pinned`, if installed; not known to be on the host) at the same time as (c). Report the decode window change and the copy rate.
- `nvidia-smi dmon` reports MB/s sampled at 1 s, so it averages over bursts. Use `nsys profile --trace=cuda --stats=true` on one decode for per-copy sizes and durations when a peak matters.

**3. NVMe bandwidth and striping check.** `nvme1n1` has no mounted partition and no md array (`docs/hardware-characterization.md:14,28`), so the following is read only; install `fio`, `nvme-cli` (neither is known to be present).
```
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT,ROTA; cat /proc/mdstat; sudo btrfs filesystem show; sudo nvme list
echo 3 | sudo tee /proc/sys/vm/drop_caches      # only with the service stopped
for d in nvme0n1 nvme1n1; do sudo fio --name=seq-$d --filename=/dev/$d --readonly --rw=read --bs=1M --iodepth=32 --ioengine=libaio --direct=1 --runtime=20 --time_based --group_reporting; done
sudo fio --name=both --readonly --rw=read --bs=1M --iodepth=32 --ioengine=libaio --direct=1 --runtime=20 --time_based --group_reporting --filename=/dev/nvme0n1 --name=b --filename=/dev/nvme1n1
sudo fio --name=rand --filename=/dev/nvme0n1 --readonly --rw=randread --bs=4k --iodepth=64 --ioengine=libaio --direct=1 --runtime=20 --time_based
```
Read: single-drive sequential rate (raw device, bypassing btrfs compression, which `docs/hardware-characterization.md:25` says may have inflated the earlier 4.8 GB/s), the sum when both run together (if the sum is below 2x, they share a link or the chipset uplink), and 4 KiB random read. "Striped" is true only if `/proc/mdstat` or `btrfs filesystem show` shows it; the current record says it is false. Do not create an array as part of this step. The model-file read rate also bounds expert-spill cold starts: the pack is 19,606,374,189 B (`docs/benchmarks.md:9`).

**4. Expert placement sweep (what the flags do in Basalt at the pin).**
| Flag | Effect | Applies to Inkling 2? |
|---|---|---|
| `--expert-cache N\|auto` | N expert blobs resident in VRAM; the rest compute on the CPU (`src/program/cli/help.cpp:182-186`; `include/basalt/program/options.hpp:40-44`). `auto` sizes from free VRAM minus `--vram-reserve-mib` (default 700) | Yes. `keep = req.expert_cache` feeds `plan_spill` (`src/models/inkling2/model.cpp:512,523`). Rejected with a layer split (`model.cpp:472`). An N that does not fit fails with the "only N fit" text (`include/basalt/core/exact_slots.hpp:32`); that text comes from the shared sizing code, and whether Inkling 2 reaches it was not traced |
| `--expert-profile P` | placement order by routing frequency instead of first use (`include/basalt/core/expert_cache.hpp:33-41`); default `data/profiles/<key>.prof` | Yes, read at `model.cpp:516-521`. A profile ships: `/tmp/basalt/data/profiles/inkling2-24x128.prof` |
| `--expert-profile-save P`, `--expert-profile-save-every MIN` | at QUIT and every MIN minutes (default 10), write the experts in VRAM plus the routing counts as a profile (`help.cpp:176-181`; `expert_cache.hpp:42-50`) | **No at the pin.** Parsed only under `src/models/qwen4exp` (`src/models/qwen4exp/flags.cpp:115-117`). An unclaimed flag exits with "unknown argument" (`src/program/cli/arguments.cpp:140-146`). Not run, so the exit is inferred from the code |
| `--vram-elastic`, `--vram-segment-mib` | segmented expert cache so the server's `VRAM <reserve_mib>` / `POST /v1/vram` can lend VRAM back (`help.cpp:103-105`; `expert_cache.hpp:92-99`) | **No at the pin**, same reason (`flags.cpp:54`). Inkling 2 has its own automatic elastic spill, on when `--expert-cache` is auto and `--max-context` exceeds 32,768 (`model.cpp:535`, `elastic_kv.hpp:11`). It copies RAM experts back to the card as KV frees room (`model.cpp:995-1009`) and swaps them by routing heat (`model.cpp:1339-1350`) |
| `--adapt-every N`, `--adapt-decay F` | adaptive expert tier cadence and count decay (`help.cpp:192-196`) | Not traced for Inkling 2 (the `heat_` tracker at `model.cpp:538,1071` suggests an equivalent). Leave at defaults |

Sweep grid: `--expert-cache` in {auto, 1024, 768, 512, 384, 256, 128}, crossed with two profile cases. The model has 24 layers x 128 experts = 3,072 blobs (`docs/model-contract.md:64`), and the grid is a starting guess: the `experts: A of B in RAM` log line says how many actually fit. Profile cases: the shipped profile, and no profile. With no profile the engine orders RAM experts layer by layer (`model.cpp:531-537`, log text ends ", no profile" at `model.cpp:543`). How to get the no-profile case (for example running where `data/profiles/inkling2-24x128.prof` does not resolve) was not traced; confirm at the first run and do not assume.

Command per cell (fp8 and nvfp4 KV, depths 32,768 and 262,144, one run each unless variance is wanted, then three):
```
basalt-bench --model PACK -t conv,struct,prose -p 32768,262144 --seed 1 -- --kv fp8 --max-context 262144 --expert-cache N [--expert-profile /tmp/basalt/data/profiles/inkling2-24x128.prof]
```
with `nvidia-smi dmon -s t` running as in step 2. Also run one cell with `--vram-elastic` and one with `--expert-profile-save /tmp/x.prof` to record the unknown-argument exit that the table predicts (expected exit code 2; if they are accepted, the table is wrong and the cell becomes part of the sweep).

Metrics to collect per cell, and where each comes from:
- Placement: engine log `card plan: ... free; experts X GiB ...` (`model.cpp:507`) and `experts: A of B in RAM (... GiB, the least routed [by the profile|, no profile]), ... GiB on the card` (`model.cpp:542-546`). Then `elastic spill:` lines (`model.cpp:1009,1167,1181`).
- Speed: verify ms per window and tokens per second from bench output (same fields as `docs/kv-precision.md:17`).
- Expert hit share by tier: `/slots` `hit.vram/peer/cpu` and the rates (`serve/engine/console.py:143-160`), also `inkling2_expert_lookup_share{tier}` from the sidecar (`tools/inkling2-metrics`); miss share is 1 - vram. Needs `--serve` mode, so run the cells that need hit shares through the server path; bench output may not print them (not checked).
- Link: `INFO cards=<bus>/<expert slots>/<h2d GB/s>/<expert MiB>/<KV MiB>` (`src/program/serve/commands.cpp:44-55`), and dmon rx/tx from step 2.
- GPU memory: `nvidia-smi --query-gpu=memory.used`.

Read-out: decode ms per window versus expert slots, per profile; the PCIe rx during decode against step 2(a)'s ceiling; and the expert slots at which the window stops improving. That gives the VRAM share the experts need, which sets how much VRAM remains for KV, the real input to any tier decision.

### Ledger-update section (for the integrator; `docs/execution-ledger.md` not edited here)
- P4-4 (`docs/execution-ledger.md:75`): done as arithmetic. Verdict, estimate-based: reading the full historical full-attention KV over PCIe 4.0 x16 per decode window needs 224 to 1,909 GB/s (256K to 1M, NVFP4/kivi5/fp8, 9 to 12 ms) against 31.5 GB/s theoretical, so whole-history tiering is infeasible; at most about 5 to 11% (256K) or 1.3 to 2.8% (1M) of the history could cross per window. Inkling 2 at the pin has no KV streaming. Assumptions to revisit after P4-1: achievable PCIe 25 GB/s (estimate), dense reads, window of 9 to 12 ms (measured only at 32K and 262K). Helper: `tools/kv-tier-arith/kv_tier_arith.py --selftest` passes on the Mac.
- P4-1 (`docs/execution-ledger.md:72`): plan written, not executed; still needs the GPU window and root on the 5090 host. Findings from reading Basalt: `--expert-profile-save` and `--vram-elastic` are Qwen4exp-only at the pin; Inkling 2 sweeps use `--expert-cache` and `--expert-profile`, and it has automatic elastic spill. Plan in this file, section "Measurement plan".
