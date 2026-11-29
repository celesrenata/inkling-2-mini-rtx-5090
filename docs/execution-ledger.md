# Project Inkling Phase II: execution ledger

Authoritative tracker. Statuses: DONE, RUNNING, READY (can start now), BLOCKED (names the dependency), OPEN. Every result entry must name its raw artifact. Nothing below is a measurement unless it cites one. Updated: 2026-11-29 (Sat Nov 28 23:2x PST on host).

## 0. Verified state at start of Phase II
| Fact | Evidence |
|---|---|
| Repo HEAD is `58a9006` (the status brief). No commits since; `origin/main` has none ahead. | `git log 58a9006..HEAD` empty; `git fetch` |
| No new results have been committed after the brief. The kivi5 matrix is still running on the host. | `results/` newest dir `2026-11-29-kivi5`; host process below |
| Host `esnixi` (`ssh celes@192.168.133.3`): `qwen27b.service` inactive (agreed window), GPU lease file `/run/arcane-gpu/5090.lock`, 20.4 GiB VRAM in use by the campaign. | `systemctl is-active`, `nvidia-smi` on 2026-11-28 23:22 PST |
| Running: `inkling2-quality kld-matrix run` (pid 706296, started 23:00), kivi5 build `/nix/store/70ss1vdl...-basalt-inkling2-kivi-tests-0.5.7`, pairs `fp16:fp8, fp16:kivi5, fp8:kivi5, fp16:fp16b`, depths 32K..256K, seeds 1,2,3, out `~/inkling-evidence/kivi5bb/kld-truth`. At 23:22 depths 32768 and 65536 had finished streams, 131072 in progress. | `ps`, `ls kld-truth` |
| Queued after it (per the brief, section 11): kivi5 full2, then full3 for fp8, kivi5, k8v4, NVFP4 f6, fp8 rerun, FP8-vs-f16 prompt attention (about 10 h). Not independently confirmed from a driver script yet. | brief only |
| Deployed Qwen (WS-A finding: the service runs fork main `8489ecb`, 37/37 store files byte-match the host checkout, not `0594e77c`): `qwen27b.service`, python server `frontend/server.py` on 127.0.0.1:8010, `KV_DTYPE=nvfp4`, `SPEC=dflash2`, `MAX_SEQS=4`, `MAX_TOKENS=262144`, `MAX_TOKENS_FIT=1`, `WEIGHTS=gdnfp4`, `Q27_DRAFT_QUANT=fp4`, `STATE_HOST_CACHE=32`, `VISION=host`, served name `qwen3.8-27b-nvfp4`, runs as user `vllm` through `gpu_launch.py` (blocking flock on the lease). Runtime files `qwen27b-runtime-files-0.1.0+date=2026-11-26_8489ecb`. | `systemctl cat qwen27b.service` |
| Qwen server API has `/v1/chat/completions` (seed, tools, `max_tokens`, `usage`, `timings`), `/tokenize`, `/metrics`, `/health`; thinking is on by default (`enable_thinking`). The local qwen3-27b-5090 checkout is a different branch (`fcf43ee`, `pr/nixos-flake-celes`) than the deployed `0594e77c`; the deployed revision's code has not been read yet. | `frontend/server.py` |
| Build constraints: CUDA flake builds only on the host; the Mac (aarch64, no GPU) can run CPU-side harness code, doc work and `selftest` (139 tests pass, 20 skipped). | `inkling2-quality selftest` |

## 1. Architecture decisions (supersede the brief's open items)
| ID | Decision | Consequence recorded here |
|---|---|---|
| AD-1 | Pin+patches on Basalt `6035661e` stays. Patches grouped: correctness/reliability, production optimization, experimental research, integration/deployment. | Patch regroup is WP-A1. Upstream candidates: 0012 writer fix, 0022 kivi5 prompt-ring fix, 0010 dump. |
| AD-2 | Official NVFP4/MXFP8 pack is the production candidate. IQ3_S is an isolated experimental profile and is never auto-selected. | Service module must have no code path that falls back to IQ3_S. |
| AD-3 | KV hierarchy fp16 (truth), fp8 (reference), kivi5 (preferred candidate), NVFP4 f6 (max capacity), k8v4 (kept if task quality is better), kivi5i4 (experimental). Select by qualified agent throughput, not KLD. | |
| AD-4 | FP8 prompt attention stays selectable; f16 is the reference until tool-call quality is qualified. On a reproducible regression, test mixed precision by visit/head before rejecting. | |
| AD-5 | Qwen stays production default. No silent migration. Keep GPU lease and windows. | Every GPU job below is gated on a window. |

## 1a. Amendment A1 (Practical Residential Hardware Qualification), supersedes any 24/48/72 h soak requirement
- No arbitrary-duration synthetic GPU soak. Reliability is shown by targeted tests: short thermal stabilization, memory-pressure, concurrent-burst, allocator-fragmentation, repeated session create/destroy, cancellation and speculative-rollback, cache boundary and lifecycle, fault injection, reproducible benchmarks. Stop an experiment when the evidence suffices.
- Reliability is reported per unit of exposure (requests, tokens, sessions, KV pages allocated/reclaimed/restored, speculative commits/rollbacks, tool calls, validated tasks, admission events, injected failures recovered) together with the amount and diversity of work. No stability claim beyond the evidence.
- Workload realism comes from OmniRoute's own telemetry/PostgreSQL history, kept local, sanitized, never exported; used for distributions and isolated replay fixtures (tool calls side-effect-free).
- Sustained reliability comes from an opt-in live canary through OmniRoute and Menagerie. Stages: (1) explicitly selected dev tasks, (2) low-risk coding workflows, (3) several independent concurrent agents, (4) representative production coding, (5) general eligibility after comparative qualification. Single GPU: explicit service switching, lease handling, tested rollback. Each expansion needs user authorization.
- Continuous monitoring during canary: successes and validated tasks, crashes, controlled/uncontrolled OOM, GPU resets and driver errors, memory growth, KV allocation failures, truncation, tool-call errors, latency drift, fairness, temperature/power/energy, degradation across sessions.
- Before any GPU run, record: hypothesis, evidence needed, smallest experiment, whether CPU can answer it first, whether it was already done, expected diagnostic value. Screen sequentially; reserve long-context and multi-agent runs for promising candidates.
- Revised promotion: targeted correctness/reliability tests, workload replay, comparative qualification vs Qwen, concurrent qualification, controlled live canary, enough real-world evidence, no unresolved critical defect, tested rollback.

## 2. Work packages
Priority P0..P8 from the mission. "Gate" is the acceptance criterion; none is met unless a result row says so.

### P0 Finish the current campaign
| WP | Task | Status | Depends | Gate / next |
|---|---|---|---|---|
| P0-1 | kivi5 exact full-vocabulary KLD matrix | **DONE 2026-11-29**. Artifacts `results/2026-11-29-kivi5-kld/report.{md,json}` (host `~/inkling-evidence/kivi5bb/kld-truth`). fp16:fp16b is exactly 0 at every depth. KL(fp16\|\|kivi5) vs KL(fp16\|\|fp8), exact, 3 streams/depth: 32K 0.891 (upper95 1.021), 64K 1.120 (1.291), 128K 1.009 (1.144), 256K 1.086 (1.299), pooled 1.024 [0.928, 1.134], upper95 1.114 vs target 1.10: **INCONCLUSIVE** (point estimate meets, not established). Absolute exact KL 0.0053-0.0065, below G4 0.0100; top-1 vs fp16 98.4-98.9%. Binary and pack were those named in the run command (kivi-tests 0.5.7 store path). | none | Reading: kivi5 is about as accurate as fp8 at 10.25 vs 16 KiB per position; more streams would be needed to establish the 1.10 ratio. |
| P0-2 | kivi5 full2 vs fp8 (339 items) | **DONE: FAIL** (`results/2026-11-29-kivi5-full2/cmp-full2-kivi5/compare.{md,json}`; raw `results.json` still on host in the run dir). G1 composite -2.06 pp, lower bound -4.32 (pass). G2: needle 0, contradiction 0, toolcall +1.67 (lower -5.00) pass; **codeedit -3.33 pp, lower -13.33, 2 worse / 1 better, n=30: FAIL on width** (not demonstrated loss; excluding 1 truncated reply it is 0.0 pp); crossfile -5.83 pp, lower exactly -10.00 (pass at the edge), **9 worse / 2 better, exact p 0.033**, and still -5.2 pp excluding truncation (6/0). G3 pass. G4 pass (KLD 0.0042-0.0078, top-1 98.8-99.1%, growth 0.79x). Truncation proposal T: finish=length 1.3% vs 2.2%, delta +0.95 pp, upper bound +2.52 vs +2.0: FAIL. NVFP4 f6 passed full2 with crossfile -5 pp. | P0-1 | Reading: kivi5 matches fp8 on KLD and tool calls but shows a crossfile signal (reproduce in full3 before acting). Not a candidate decision yet: full3 (429 items, 150 toolcall prompts) is running. |
| P0-3 | full3 set (fp8, kivi5, k8v4, NVFP4 f6, fp8 rerun, FP8-vs-f16 prompt attention) | BLOCKED on P0-2 | P0-2 | Report PASS/FAIL/INCONCLUSIVE per format. Do not touch the queue. |
| P0-4 | Provenance audit: each run's `run.engine_bin`, pack sha256, `--kv`, `BASALT_PROMPT_ATTN` env, prompt hashes match the intended configuration | READY (CPU, on pulled results) | results arriving | Written as `docs/campaign-audit.md`. Any mismatch is investigated before analysis. |
| P0-5 | Failure analyses: tool-call semantic errors, truncation, context-depth and visit/head correlation, prompt-vs-decode difference, page-boundary and speculative correctness | BLOCKED on P0-3 | P0-3 | Reuse `docs/quality-toolcall-v2-analysis.md` method on full3. |
| P0-6 | Preliminary Inkling candidate selection | BLOCKED on P0-5 | P0-5 | If nothing passes, diagnose; gates are not weakened. |

### P1 Qwen comparative baseline (critical path)
| WP | Task | Status | Depends | Gate / next |
|---|---|---|---|---|
| P1-1 | Harness attaches to an external OpenAI-style server: `run --endpoint URL [--tokenize-url] [--served-model]`, remote tokenizer sizing via `/tokenize`, KLD refused in this mode | **DONE** (this commit). Selftest 139 pass; plumbing check against `stub_openai.py` ran (smoke, needle 32K x4). Not yet run against real Qwen. | none | |
| P1-2 | Read the deployed Qwen revision and its template/tool parser; confirm which checkout the service executes | **DONE** (read-only, 2026-11-29; commit `9e4b628`). Running frontend is fork `main@8489ecb` (37/37 runtime files byte-equal); `0594e77c` is only an ancestor, its link to the engine UNVERIFIED; Mac checkout `fcf43ee` is not the deployed code. See `docs/ws-a-qwen-baseline.md` section 1 and `findings-qwen.md` sections 1-2. | none | Thinking default on, effort map low/medium/xhigh, T<=0 greedy: fixes the methodology in section 3. |
| P1-3 | Equal-semantics protocol: same tasks, each model's own template and tool schema; thinking/effort matched to what OmniRoute/Menagerie send; caps per task | **DONE with OPEN** items (a)-(f) (commit `9e4b628`). Protocol in `docs/ws-a-qwen-baseline.md` sections 2-3 from code reads (Menagerie `6a022be`, OmniRoute `1f4b0638`); no request logs read, production effort UNVERIFIED. Open: (a) production effort needs an OmniRoute request log; (b) Inkling effort for the secondary arm; (c) live service vs window; (d) greedy reproducibility under `SPEC=dflash2` + `MAX_SEQS=4`; (e) margins for a model-vs-model comparison; (f) third repository set. | P1-2 | Primary arm greedy + effort low; secondary arm client-default. User confirms (b), (e), (f). |
| P1-4 | Qwen's 262144 limit and tokenizer sizing | **Sizing note** (section 2.3, 3 item 6-7): `/tokenize` on the raw prompt sizes the filler, the served prompt is larger by template and tools overhead (`/tokenize` with `messages`+`tools` gives the exact count); contexts above 262144 or above `max_model_len` minus 16 minus the task cap are `capacity_refused`. The script reads `max_model_len` into `$OUT/models.json` in preflight. Not yet exercised against the real endpoint. | P1-1 | The row stays READY until a real preflight has run. |
| P1-5 | Qwen quality run `full3` on deployed config, 3 repeats for noise floor | **READY to run via `tools/inkling2-quality/run-qwen-baseline.sh`; BLOCKED on the window / live-service decision** (not executed; commit of this FEAT). 3 primary repeats (greedy, same seed 2000, `--split qualification`) and 1 secondary repeat by default (`SECONDARY_REPEATS` env). | P1-1..4, window | The script aborts if the service is busy. |
| P1-6 | Speed/latency/VRAM/energy for Qwen as deployed | **READY to run via the same script; BLOCKED on the window.** Captures per-request `timings`, `/metrics` before/after, `nvidia-smi` samples (power, memory), `speed-summary`. TTFT and ITL are not captured (non-streaming). | window | |
| P1-7 | Decision matrix with raw evidence | BLOCKED | P1-5, P1-6, P2 | Do not use cross-model KLD or top-1. |

Open question: measuring the deployed Qwen needs it serving. The harness can run against the live service without stopping it (production traffic shares the 4 slots, so latency numbers would be contaminated). Quality numbers are unaffected. Plan: quality against the live service at low priority, speed/latency in a window. Decide with the user only if a window is needed beyond the already agreed ones.

### P2 Freeze preliminary Inkling profile
| WP | Task | Status | Depends |
|---|---|---|---|
| P2-1 | Choose KV and prompt-attention defaults from P0 | BLOCKED | P0-6 |
| P2-2 | Gates T (enforced), S, U, A with three-valued verdicts, pre-registered in `docs/quality.md` before data | **DONE** (CPU only; commit `855348f`). Margins T 2 pp, S/U/A 5 pp are proposals the user confirms; G1-G4 unchanged. | none | |
| P2-3 | Fixture splits: development, regression, qualification, holdout; `run --split/--label`, holdout-once ledger | **DONE** (CPU only; commit `8fcbc93`). Splits are not repository-disjoint (two repositories); third repository set OPEN. See section 4. | P2-2 | Holdout runs once per label. |
| P2-4 | Cluster-variance power script on existing results | **DONE** (CPU only; commit `8fcbc93`). `inkling2-quality split-power`; `results/2026-11-29-ws-a-power/split-power.md`, ESTIMATE (archived KV-format results, not Qwen data). | P2-3 | One `full3` run does not reach 80% power for G1, T or needle G2 at effect 0; pool qualification seeds. |
| P2-5 | Cross-model compare, endpoint run options, speed/power capture, Qwen run script | **DONE** (CPU only; this FEAT's commit, see `git log` on the branch). `compare-models`, `run --effort/--temperature default`, `speed-summary`, `run-qwen-baseline.sh` (not executed). | P2-2, P2-3 | Feeds P1-5 and P1-6, then the P1-7 decision matrix. |

### P3 Concurrent inference
| WP | Task | Status | Depends |
|---|---|---|---|
| P3-1 | Basalt capability survey (deeper read, `docs/ws-b-concurrency.md`) | **DONE (CPU)**. Corrects the first read: window cap 320 rows, `serve/parking.py` is model-level (conversation parking is `pool_park`), `--slot-full-context` is not available for Inkling at the pin, chunk-interleaved prefill exists only in qwen4exp. Gaps (inferred or read, none measured): G1 prefill stalls all decoding slots, G2 no per-request context guarantee (`room` ends the newest request), G3 cross-agent prefix reuse not live, G4 no fairness control, G5 no pool/slot metrics, G6 graph-per-composition churn and 384 MiB reservation above one slot, G7 KV patches unproven with several sessions, G8 expert-union cost unknown with spilled experts, G9 cancel is engine-wide STOP in prefill. KV audit risks R1-R10; R1: the batch parity tests use one shared cache for both segments, so session isolation is not demonstrated. | none | GPU plans B0-B6 in the doc. |
| P3-2 | Load generator | **DONE (CPU)**: `tools/inkling2-load/`, selftest 41/41 on the Mac against a stub (stub timings are not measurements). | none |
| P3-1a | GPU: B0 parity rerun after patch 0022, then B1 `batch_identity` and `--diag-batch-check` per KV format at `--slots 1,2,4,8` | BLOCKED on window and lease | window |
| P3-1b | GPU: B2 contamination (secrets, cache on/off) | BLOCKED on P3-1a | P3-1a |
| P3-1c | GPU: B3 cancellation in prefill and speculative decode | BLOCKED on P3-1a | P3-1a |
| P3-1d | GPU: B4 capacity accounting per format and slot count (startup lines only, no requests) | READY for a short window | window |
| P3-3 | Measure on GPU | BLOCKED | P2-1, window |
| P3-4 | MoE expert-reuse profiling across sessions and verification rows; adaptive batching hypothesis | BLOCKED | P3-3 baseline |
| P3-5 | Implement missing capabilities | BLOCKED | P3-1 gap list |

### P4 Native-weight 1M context
| WP | Task | Status | Depends |
|---|---|---|---|
| P4-1 | Under-load PCIe bandwidth, NUMA/topology, NVMe bandwidth, striping | plan written (`docs/ws-e-obs-memory.md`), not run. Note: `--expert-profile-save` and `--vram-elastic` are Qwen4exp-only at the pin; Inkling sweeps use `--expert-cache` and `--expert-profile`. | window | |
| P4-2 | Expert placement sweep with Basalt's elastic placement: resident expert count vs KV positions vs tok/s; profile routing popularity on coding workloads | BLOCKED | P2-1, window |
| P4-3 | Long-context quality at 32K to 1 Mi with real source corpora, depth deciles | BLOCKED | P4-2 |
| P4-4 | Historical-KV tiering feasibility arithmetic | **DONE** (`docs/ws-e-obs-memory.md`, `tools/kv-tier-arith`). Whole-history KV over PCIe needs 224-1909 GB/s vs 31.5 theoretical: infeasible; at most 1.3-11% of history per window could cross. Estimate-based (25 GB/s achievable assumed, dense reads). | none | Conclusion: 1M must come from resident KV (capacity), not streaming. Revisit after P4-1. |

### P5 Menagerie agentic evaluation
| WP | Task | Status | Depends |
|---|---|---|---|
| P5-1 | Menagerie survey | **DONE** (`docs/ws-c-integration.md` Part 2; static read of clone HEAD 6a022be) | none |
| P5-2 | Agentic harness | **SKELETON DONE** (`tools/inkling2-agentic`, selftest passes, docker sandbox default, candidate task bundle loads via `--task`). 12+ candidate tasks proposed, none run. | P5-1 |
| P5-3 | Run Qwen vs Inkling, single and concurrent | BLOCKED | P1, P2, P3 |

### P6 Integration
| WP | Task | Status | Depends |
|---|---|---|---|
| P6-1 | OmniRoute survey | **DONE** (`docs/ws-c-integration.md` Part 1, 17 gaps with file:line; draft `inkling` provider patch on a local OmniRoute branch `inkling-provider-profile`, 57 targeted tests pass, full suite/lint/typecheck/live not run, not pushed). High gaps: unknown window resolves to 128000, silent `max_tokens` clamp, fallback carries no reason/precision signal. Open decisions for the user: unknown-window rejection, output-clamp signal, fallback contract and header, port. | none |
| P6-2 | Routing policy and accurate capability advertising; no silent downgrade | BLOCKED | P6-1, P3 admission API |
| P6-3 | `services.inkling2-rtx` | **review done, module fixes committed** (c567569: readiness, restart, graceful stop, state dir, start limits). Not built or applied on the host. Apply only to a staged copy of host config in a deploy window. | none |
| P6-4 | Metrics endpoint and Grafana dashboards | **DONE as design + sidecar** (`tools/inkling2-metrics`, Grafana JSON, Prometheus examples; selftest passes on the Mac). Basalt patches still needed for admission rejections, truncation, tool-call failures, KV fragmentation. Not validated against a live Basalt or GPU. | P3-1 | |

### P7 Speculative and hardware work
| WP | Task | Status | Depends |
|---|---|---|---|
| P7-1 | DSpark acceptance study (context, KV format, prompt-attention precision, workload, concurrency); greedy-equivalence check against non-speculative | BLOCKED | P2-1, window |
| P7-2 | Adaptive depth policy | BLOCKED | P7-1, P3 |
| P7-3 | Bounded NVFP4-key offline study | **CLOSED, negative result** (`docs/ws-d-nvfp4-key-study.md`, `results/2026-11-28-nvfp4-key-study/`). Pre-registered rule applied, CPU only, one real 32K dump with calibration/held-out split by position. Best plain variant has held-out attention-logit KL 4.30x kivi5 (sensitive-visit allocation 3.92x); nothing within 3.8x. No CUDA work authorized. Caveat: held-out is disjoint positions of one prompt, not another sequence, which favors the variants, so the conclusion is robust to it. | none |
| P7-4 | SM120 instruction verification and fresh profile under concurrent load | BLOCKED | P3-3 |

### P8 Reliability and promotion
Fault-injection, cancellation, disconnect, eviction, park/restore, restart and cross-session isolation tests; sanitizer runs; 72 h soak; holdout run; promotion report. All BLOCKED on P2, P3, P6. **Amended:** the 72 h soak is removed (A1). P8 is: targeted fault-injection and lifecycle tests, replay of OmniRoute workload fixtures, opt-in canary stages 1-5 with user authorization per stage, tested Qwen<->Inkling switch and rollback, holdout run once.

### F: Workload data (added by Amendment A1)
| WP | Task | Status |
|---|---|---|
| F-1 | Workload characterization from OmniRoute PostgreSQL (7 days, 18,618 Qwen requests, aggregates only) | **DONE** (`docs/ws-f-workload.md`, `results/2026-11-29-workload/`, `tools/inkling2-workload`). Findings: input p50 57K / p99 119K / max 174K, only 10 requests (0.05%) above 128K; output p50 516, mean 1.9K; in-flight requests p99 4 (max 13), distinct conversations p99 3 (max 4-5), 10-way parallel fan-out in 28 clusters; arrivals clustered (CV 9.5); prefix: observed cache-read 62.2% of prompt tokens on Qwen, 92% potential within a session; 90% of requests offer ~71 tools, 99% of replies contain a tool call, stream 92%, `reasoning_effort=high` on 71% of parseable bodies, `max_tokens` 32K when set, no `response_format` use; cancellations 0.03%, 502s 0.5%. Limits: one operator, about 4 busy days. |
| F-2 | Replay fixtures | spec generator and sanitized replay exporter done (selftest 10 pass); replay driver with LAN-only guard READY (CPU), depends on `tools/inkling2-load` (merged) |
| F-3 | Canary deployment plan: OmniRoute opt-in routing, explicit service switch with lease, rollback test, stage criteria | after P6 |

### A: Cross-cutting
| WP | Task | Status |
|---|---|---|
| A1 | Regroup patches into four categories and mark upstream candidates | **DONE as index** (`docs/patch-index.md`); no files moved because the flake selects patches by prefix and directory. | |
| A2 | Consolidated status document updated at every milestone | OPEN |

## 3. Change log
| Date | Commit | Entry |
|---|---|---|
| 2026-11-29 | 94f1d6a | Ledger created. Harness gains `--endpoint`, `--tokenize-url`, `--served-model` and remote tokenizer sizing; `stub_openai.py` added for plumbing checks. |

## 4. Rejected and closed (from earlier work, carried forward)
Decode glue fusion (patches-fuse), expert-tile tuning (patches-expert), W4A4 decode experts, L2 persisting, 2:4 sparsity, 2-bit experts. Reopen only with a materially different hypothesis.

## 5. Unresolved defects
None recorded yet for Phase II. The earlier kivi5 prompt-ring bug is fixed by patch 0022 and its parity passes.
| 2026-11-29 | next | P3-1 survey: Basalt at the pin already batches Inkling (up to 64 slots) with prefix cache, parking and Prometheus. Reframed P3 as qualification of our KV patches under multiple sessions. |
| 2026-11-29 | 14639eb+ | WS-E merged (patch index, metrics sidecar, KV-over-PCIe verdict). P0-1 kivi5 exact KLD pulled: INCONCLUSIVE vs 1.10 target, point estimate 1.024. |
| 2026-11-29 | next | Amendment A1 applied: soak removed, canary stages, GPU-cost checklist, workload-data work package F. |
| 2026-11-29 | d1dd17a | WS-C merged (OmniRoute/Menagerie surveys, agentic harness skeleton, Nix module fixes). WS-A planner: deployed Qwen is fork main 8489ecb, not 0594e77c. |
| 2026-11-29 | a7e0a53 | WS-D merged: P7-3 closed, no NVFP4-key variant within 3.8x of kivi5. |
| 2026-11-29 | 5e6bd73 | WS-B merged: Basalt batching survey, KV multi-session audit (isolation not demonstrated), load generator, GPU plans B0-B6. |

## 6. Evidence-driven priority adjustments (from F-1, 2026-11-29)
- The 1M-context goal stays the mission's stated target, but real use is 46K-69K typical and 119K at p99. Capacity work should first guarantee ≥ 4 concurrent sessions at ≥ 128K each plus burst of 10 requests, then pursue 1M.
- Qualification concurrency level: 4 sessions (above the observed p99 of 3), burst 10 requests. 8 and 32 agents remain stress cases, not typical load.
- Prefix retention across turns (92% of prompt tokens repeat within a session) matters more than raw prefill speed: gap G3 (cross-agent prefix reuse not live) and the conversation cache settings are now first-order for P3 and canary.
- P1-3 evidence: real clients send stream=true, `reasoning_effort=high` (71%), tool_choice=auto with ~71 tools, parallel_tool_calls, max_tokens 32K. The Qwen vs Inkling protocol must mirror these, including a high-effort setting, not "low". Open: confirm Basalt honors `reasoning_effort` and `stream_options.include_usage`.
- Canary stage 3 should be sized at ≤ 3 concurrent conversations.
| 2026-11-29 | 1274e2f | WS-F merged: production workload characterization. Priorities adjusted (section 6). |
| 2026-11-29 | 8ef929b | WS-A merged: deployed-revision findings (fork main 8489ecb), equal-semantics protocol, gates T/S/U/A, fixture splits, split-power ESTIMATE, `compare-models`, `run-qwen-baseline.sh` (written, not executed). No Qwen number exists. WS-F evidence answers open item (a): clients send reasoning_effort=high on 71% of parseable bodies. |
| 2026-11-29 | 4b6c99e+ | kivi5 full2 vs fp8 pulled: FAIL (codeedit width; crossfile 9/2 signal; T proposal upper +2.52). |

## 7. Amendment A2 (Phase II decision resolution, 2026-11-29)
Supersedes conflicting priorities. Measured facts and decisions are separated from hypotheses.

### 7.1 Decisions (approved by the user)
| ID | Decision |
|---|---|
| D-1 | Context: four distinct values, never conflated: architectural limit, qualified deployment limit, currently available capacity, requested input + reserved output. A profile with no configured/discovered/qualified limit is unavailable for capacity-aware routing and returns an actionable error. No 128000 default. |
| D-2 | Output: an explicit `max_tokens` is never silently clamped. Route to an eligible alternative, reject with a capacity error, or clamp only when the client permitted it. Clamping reports `X-OmniRoute-Requested-Max-Tokens`, `X-OmniRoute-Effective-Max-Tokens`, `X-OmniRoute-Output-Clamped: true` (reuse an existing equivalent if present) and is recorded in telemetry. |
| D-3 | Fallback is opt-in per model/profile. Allowed only if the alternative meets context, output reservation and quality/capability policy, nothing has been committed to the client, and no externally visible tool execution happened. Never restart a partial stream on another model; never duplicate tool execution. Headers `X-OmniRoute-Fallback`, `-Requested-Model`, `-Served-Model`, `-Fallback-Reason`. Engine switching on the single GPU goes through the lease and readiness and never kills an engine with outstanding requests. |
| D-4 | Port: Inkling on `127.0.0.1:18081`, NixOS-configurable. Host check 2026-11-29 00:39 PST (`ss -ltn`): 18081 free; 18080 is held by the running campaign's Basalt server (not by a service), 8010 (Qwen) is down with `qwen27b.service` inactive. Recheck at deploy time. |
| D-5 | Gates: T 2.0, S 5.0, U 5.0, A 5.0 pp, one-sided 95%, definitions and directions unchanged; G1-G4 unchanged. Reports distinguish demonstrated regression from insufficient evidence. Rare correctness failures (contamination, uncontrolled OOM) are zero-tolerance requirements, not margins. |
| D-6 | Third corpus: `pallets/click`, BSD-3-Clause, pinned stable release revision, license verified at that revision, notices kept, manifest extended (revision, paths, hashes, provenance), original mutations, deterministic unit-test scoring, dev/qualification/holdout kept separate. |
| D-7 | Qwen baseline runs against the live service at low priority, no stopping Qwen; isolated, shared-load and production observations are reported separately. Screening comparison first. |
| D-8 | Prefix reuse is the principal optimization workstream; target >= 85% effective reuse on workload replay (hypothesis, denominators to be matched against Qwen's 62.2%). |
| D-9 | Targets: one 57K, four 57K, four 119K, four 128K sessions, ten-request burst, prefill beside decode, shared-prefix agent group. |
| D-10 | Frozen: NVFP4-key research, IQ3_S, historical-KV PCIe streaming, further E2M1 variants, 32-agent work, 1M native-weight context, isolated kernels without a workload bottleneck. |
| D-11 | Qualification seeds may be pooled under a predeclared plan; cluster-level (not prompt-repeat) independence; target 80% power; holdout not re-evaluated until a candidate passes. |

### 7.2 Measured facts (2026-11-29, host read-only)
| Fact | Evidence |
|---|---|
| `full3` is running now (driver pid 1505806, started about 00:31 PST; engine pid 1517360 `--kv fp8 --max-context 275456`, binary `/nix/store/70ss1vdl...-basalt-inkling2-kivi-tests-0.5.7`). GPU 22,033 MiB, 457 W, 99% util. `qwen27b.service` inactive, lease file `/run/arcane-gpu/5090.lock` present. | `ps`, `nvidia-smi`, `systemctl` over ssh |
| **Patch 0022 discrepancy resolved.** `docs/kv-kivi.md` and `kv-kivi-run-plan.md` still say 0022 never ran on a GPU; that text is stale. Two parity runs exist. Pre-fix `kivi5/parity-kivi.txt` (22:12): kivi5 and kivi5i4 FAIL at `pos0=127` (ratio 0.242 and 0.235, gate 4e-3), exit 1. Post-fix `kivi5bb/parity-kivi.txt` (22:44): 25/25 prompt-parity cases within gate (pos0=127 ratio 3.99e-4 kivi5, 4.21e-4 kivi5i4), kivi5/kivi5i4/k5v4 all `pass`, exit 0. The campaign engine uses the same store path `70ss1vdl...-0.5.7`. | `~/inkling-evidence/kivi5/parity-kivi.txt`, `~/inkling-evidence/kivi5bb/parity-kivi.txt` |
| Limits of that evidence (open): the store path is named, but the log does not print which binary ran it; the 0022 patch revision inside that store path was not rebuilt from source to confirm. B0 is therefore "passed on the campaign binary as recorded", and is re-run in the B-series window with the binary path and sha256 logged. Parity is not extended to multi-session isolation (R1 stands). | `kivi5bb/parity-kivi.txt` head |

### 7.3 Next actions (order per directive section 7)
1. Let `full3` finish (do not touch the queue). Pull results; P0-4 provenance audit.
2. B0 with logged binary hash, B4 capacity accounting, B1, B2 in one authorized window each; hypothesis and stop condition recorded beforehand.
3. CPU-side meanwhile: OmniRoute D-1..D-3 changes against the existing provider branch (mock tests), Click corpus and manifest, power simulation, cache-trace derivation from local OmniRoute history, protocol compatibility tests against source and stub.
4. Restore Qwen, verify readiness, then the live low-priority Qwen baseline.
| 2026-11-29 | next | Amendment A2 recorded; patch 0022 discrepancy resolved from host artifacts (docs stale, evidence exists, binary identity partly inferred). |

## 8. Provisional KV format selection (user decision, 2026-11-29; supersedes AD-3 ordering)
| Format | Role | Condition |
|---|---|---|
| NVFP4 f6 | Leading production candidate; used now for concurrency, prefix-cache and integration development | Format-specific parity (B0) and session isolation (B2) on NVFP4 f6 first; full3 result and new gates T/S/U/A still apply |
| fp8 | Conservative reference and fallback profile | If NVFP4 f6 fails qualification, fp8 is the candidate; gates are not lowered |
| kivi5i4 | Priority challenger | Targeted screening KV-S1 below; full qualification only if screening justifies it |
| kivi5 | Kept for investigation, deprioritized | Only revisited if full3 resolves its task-level regressions (full2: codeedit width FAIL, crossfile 9 worse / 2 better) |
Final selection order: coding correctness, semantic tool-call reliability, session isolation, validated tasks per GPU-hour, concurrent context capacity, latency and energy, numerical fidelity. No promotion on KLD or kernel speed alone. Open-ended KV format research closes after this comparison; effort moves to prefix reuse, concurrency, speculative decoding and the Qwen comparison.

full3 runs to completion (user decision reversed the earlier stop request; nothing was interrupted: the stop attempt failed for lack of root and changed nothing on the host).

### KV-S1: kivi5i4 targeted screening
- Hypothesis: kivi5i4 is non-inferior to fp8 on crossfile, codeedit, toolcall (semantic gates S/U/A) and truncation T, i.e. the kivi5 crossfile signal does not carry over when V is int4 (keys are identical to kivi5, so a key-side cause would reproduce).
- Evidence before running (measured, `~/inkling-evidence/kivi5bb/`): one-slot capacity 728,056 positions (fp8 524,288, NVFP4 747,110); wiki KLD 0.00512 / top-1 97.06% (fp8 0.00431 / 97.05%, kivi5 0.00485 / 96.92%); post-0022 prompt parity at pos0=127 4.21e-4 (gate 4e-3). V int4 NMSE 1.058e-2 vs 8.70e-3 for kivi5's V (`docs/kv-kivi.md`). No exact KLD, no task run.
- Smallest experiment: one run, `--profile full3 --tests crossfile,toolcall,codeedit`, seed 1234, same harness clone, binary, pack and max-context as full3, so prompts are identical (verified for crossfile: 120/120 plan hashes equal full3 fp8's, host dry run 2026-11-29). 300 prompts, ESTIMATE 1,920 s; hard budget 3,600 s. Compared against full3 `fp8` with `fp8-rerun` as noise floor; no fp8 rerun is duplicated. GPU power sampled every 5 s.
- Script: `tools/inkling2-quality/run-kivi5i4-screen.sh` (waits for full3 `done.flag`, takes `flock` on the lease, writes `~/inkling-evidence/quality/kivi5i4-screen/`). Needs root like full3; not yet launched.
- Reading rules: G1 here pools only the three screened families (stated in the report). Any gate FAIL on crossfile or codeedit with the kivi5 direction ends the challenge (keys implicated). INCONCLUSIVE on width alone: no expansion before the pooled-seed power plan says one more seed can resolve it. PASS on all: expand to the qualification split.
| 2026-11-29 | next | Section 8: KV selection revised (NVFP4 f6 lead, fp8 fallback, kivi5i4 challenger, kivi5 deprioritized); KV-S1 screening script and protocol. |

### full3 trim (user decision, 2026-11-29 01:34 PST)
Scope reduced to the formats under selection. Root watcher `f3-trim` (systemd-run, script `/home/celes/f3-trim.sh`, copy of the version in this entry's commit message context) killed the out-of-scope items as they started; log `~/inkling-evidence/quality/full3/TRIMMED.txt`: kivi5 run (pid 1858954) at 01:34:56 after ~15 min (partial `full3/kivi5/`, not usable), k8v4 (pid 2253014) at 01:35:06 during startup. Kept: fp8 (complete 01:20, 30 codeedit / 72 contradiction / 120 crossfile / 57 needle / 48 retention / 145 toolcall), nvfp4-f6 (started 01:35), fp8-rerun, prompt-attention pair (pre-f16, pre-fp8 on shipped NVFP4). `cmp-kivi5` and `cmp-k8v4` will fail by design. Open: toolcall has 145 of 150 planned items in fp8 (suspected 256K capacity refusals; P0-4 audit checks). A first watcher attempt spun without PATH under systemd-run and touched no process.
| 2026-11-29 | next | full3 trimmed to fp8, nvfp4-f6, fp8-rerun, prompt-attention pair. |

### full3 scoped driver (2026-11-29, supersedes /tmp/f3.sh, f3-trim and run-kivi5i4-screen.sh)
`tools/inkling2-quality/campaign-full3-scoped.sh` runs the scoped set in one resumable driver: fp8 (complete, skipped), nvfp4-f6 (in flight from the old driver, waited for), fp8-rerun, kivi5i4 (crossfile, toolcall, codeedit only; KV-S1 protocol above), compares nvfp4-f6 and kivi5i4 vs fp8 with the fp8-rerun floor, then the prompt-attention pair (`PREFILL=0` skips it). Same harness clone, seed, max-context, binary and pack as full3. Per item: provenance file (sha256 of binary and pack, harness rev, env), 5 s GPU power/memory/temperature samples, `flock` on the lease, hard budget 4,500 s, no automatic retry. Log `full3/campaign.log`. On start it stops the old driver (its running child is unaffected) and the f3-trim watcher.
- 2026-11-29 (user decision): fp8-rerun dropped. Basis: full2 fp8 rerun had 0 of 339 items discordant (`results/2026-11-28-quality-full2/cmp-*/compare.json`, `results/2026-11-29-kivi5-full2/cmp-full2-kivi5/compare.json`), greedy, same engine. Not shown on full3's new v3 toolcall prompts (assumption: determinism is an engine property). `compare --floor-cited <evidence>` added; validity `ok` accepts a cited floor and the report prints it. Host compares run without a floor (frozen clone); they are recomputed on CPU with `--floor-cited` after the pull.
- **P0-3 NVFP4 f6 vs fp8 (full3): PASS** (`results/2026-11-29-full3/cmp-nvfp4-f6/compare.{md,json}`, computed on the host from raw KLD rows with the repo harness at this commit, `--floor-cited` full2 0/339). G1 -0.24 pp (lower -3.01). G2 all pass; crossfile -5.00 pp, lower -10.00 (at the edge), 9 worse / 3 better, exact p_loss 0.073; toolcall +1.38 (10/12); codeedit 0.0 (1/1); needle +7.02 (fp8 truncated 6 needle replies). T 1.2% vs 1.2%, upper +1.24: pass. S +1.38, lower -4.14: pass. U n/a (no data in this profile). A pass. G3, G4 pass (KLD growth 1.13x). 5 capacity_refused (the 256K toolcall items: confirms the 145/150 count). Reading: the crossfile deficit (about -5 pp, 9-to-2/3 discordance) appears in NVFP4 f6 full2, NVFP4 f6 full3 and kivi5 full2, so it is not specific to kivi5's key layout; it is the main open quality risk for every compressed format. Investigate the crossfile failing items before canary (P0-5).
- **P0-5 crossfile failure overlap (full3, CPU, `tools/inkling2-quality/analysis/crossfile_overlap.py` on host results, 2026-11-29 02:45):** paired vs fp8, NVFP4 f6 is 9 worse / 3 better, kivi5i4 7 worse / 3 better (kivi5i4 crossfile complete, rest of its run still in progress). Only 3 items fail under both compressed formats and pass fp8 (32-003, 64-039, 128-013). 3-file items dominate the losses (60/60 split of 2- and 3-file items). Failure mode: NVFP4 f6 picks the decoy in 6 of its losses, kivi5i4 in 4; the rest are finish=length or wrong without decoy. No depth trend beyond small n (f6 0.95/0.925/0.90 at 32/64/128K; kivi5i4 0.95/0.95/0.925; fp8 1.0/0.95/0.975). Reading (hypothesis): the two formats, with different key quantizers, flip mostly different borderline decoy-discrimination items; consistent with small attention perturbations on near-tie items, not a format-specific systematic fault. Test: rerun the 16 discordant items with fp16 KV to see whether fp8 itself is on the boundary there.

### full3 final (campaign done 2026-11-29 04:27 PST; artifacts `results/2026-11-29-full3/`)
Comparisons recomputed on the host from raw rows with the repo harness (`--floor-cited` full2 0/339; `--common-tests` added for screening runs).
| Comparison | Verdict | Key numbers |
|---|---|---|
| NVFP4 f6 vs fp8 | **PASS** | see P0-3 entry above; crossfile -5.0 pp (9/3), lower at the -10 edge |
| kivi5i4 vs fp8 (KV-S1 screen: crossfile, toolcall, codeedit) | **INCONCLUSIVE on validity only**: every gate passes (G1 0.00, lower -3.39; crossfile -3.33, lower -7.50, 7/3; toolcall +2.76, lower -2.76, 10/14; codeedit 0.00, 1/1; T 1.0% vs 1.0%, upper +1.36; S +2.76, lower -2.76; A pass); the validity rule wants >= 300 paired items and the screen has 295 by design (5 capacity-refused 256K toolcall items). G3, G4 n/a (not in the screen). | Not relabeled PASS. Under the KV-S1 rule (pass on all gates) the screen justifies expansion to the qualification split. |
| kivi5i4 vs NVFP4 f6, head-to-head (reported only) | no gate difference | G1 +1.36 pp (lower -1.36), crossfile +1.67 (4/6), toolcall +1.38 (8/10), codeedit 0/0, T 1.7% vs 1.0% |
| FP8 vs f16 prompt attention (both shipped NVFP4) | **PASS** | G1 +2.12 pp (lower -0.46); toolcall +3.45 (9/14); crossfile +0.83 (4/5); T 1.0% vs 0.0%; S, A, G3, G4 pass (KLD 0.0049-0.0088, growth 0.89x) |
Measured run wall time and power (5 s samples, `*.gpu.csv`): kivi5i4 screen 32.9 min at mean 518 W (~0.28 kWh, 300 prompts); pre-f16 47.7 min at 517 W; pre-fp8 41.1 min at 517 W (same 429 items: FP8 prompt attention 14% less wall time and energy in this run; one run, not a benchmark).
Readings: (1) NVFP4 f6 stays the lead candidate. (2) kivi5i4 is at least as good as NVFP4 f6 on every screened family and has 728,056 vs 747,110 positions per slot; it earns the qualification-split expansion. (3) FP8 prompt attention shows no quality cost here; it can be the default for NVFP4 f6 development, subject to tool-call qualification. (4) The crossfile deficit is the shared open risk (P0-5 analysis above).
| 2026-11-29 | next | full3 final: NVFP4 f6 PASS, kivi5i4 screen all gates pass (validity n 295/300), FP8 prompt attention PASS. |

### B-series on NVFP4 f6 (user: continue with NVFP4 f6, 2026-11-29)
Driver `tools/inkling2-gpu/b-series-nvfp4f6.sh` (root, lease, provenance with sha256 of engine, parity binary, batch_identity.py and pack; 5 s GPU samples; per-step timeouts; B0 FAIL stops the run). Binary: the kivi-tests 0.5.7 store path full3 qualified f6 on. Env `BASALT_NVFP4_WRITER=f6 BASALT_NVFP4_READER=d1`, f16 prompt attention (as qualified).
- B0: `inkling2_kv_nvfp4_parity --extended --writer f6`.
- B4: startup lines at `--batch 1,2,4,8,16` with `--max-context 1048576`; `--batch 4 --spec 1`; `--batch 4 --max-context 163840` (128K + 32K output per slot) for nvfp4 and fp8.
- B1: `batch_identity.py --slots 1,2,4,8 --tokens 512` on unaligned fixtures cut from `inkling2/prefill.ids` (2,557 / 5,193 / 100 ids), default speculation and `--spec 1`; `--diag-batch-check --batch 4 --max-new 600`.
Pass rules as `docs/ws-b-concurrency.md` B0/B1/B4. B2 (contamination) follows only if B1 passes. Status: READY, not launched.
**B1 NVFP4 f6: PASS** (runs 07:53 and 11:07 PST, both identical outcomes; artifacts of the 11:07 run in `results/2026-11-29-ws-b-nvfp4f6/bi*.{txt,json}`). `batch_identity.py --slots 1,2,4,8 --tokens 512` on unaligned 2,557 / 5,193 / 100-id fixtures: every slot IDENTICAL to the one-slot reference at every slot count (15 slot comparisons per mode), with default speculation and with `--spec 1`; `BATCH IDENTICAL`, exit 0. `--diag-batch-check --batch 4`: 8,400 windows, 0 differ. Aggregate decode on these short fixtures (not a load result): default speculation 337 / 423 / 531 / 738 tok/s at 1 / 2 / 4 / 8 slots; `--spec 1` 194 / 288 / 397 / 544. Speculation adds 36-74% throughput here at a 34% pool cost (B4). Risk R1 (session isolation across distinct caches in one window) is addressed for token identity; contamination with shared prefixes and the prompt cache is B2.
**B2 NVFP4 f6: READY** (`tools/inkling2-gpu/b2-contamination-nvfp4f6.sh`, not launched). Holds the lease for the whole run. Server `serve.server --parallel 8 --max-context 65536 --kv nvfp4` (f6 env) on 127.0.0.1:18090; load tool `8x64Ki`, 4 turns, `--canary`, 60,000-char shared prefix, greedy, mixes homog:coding and hetero, prompt cache on (default) and off (`--prompt-cache 0`). Exact check: `batch_identity.py` with fixtures sharing a 4,007-id prefix plus different tails, `--prompt-cache 6` and `0`. Pass: 0 foreign secrets, 0 missing own codes, cache-on later turns show cached_tokens > 0, all IDENTICAL. Load tool selftest passed on the host (stub, CPU). Not covered: parking/restore under pool pressure (R4), deferred.
**B2 NVFP4 f6 (2026-11-29 11:22-11:31 PST, `results/2026-11-29-ws-b-nvfp4f6/b2/`):**
- **Secret probe PASS:** 4 cells (homog:coding and hetero x prompt cache on/off), 8 agents x 4 turns at 64Ki, 60,000-char shared prefix, greedy, reasoning none, max_tokens 1024: 128/128 requests ok, **0 foreign secrets, 0 missing own codes**; cache-on later turns 48/48 with cached_tokens > 0 (cache-off 0/48, as expected). Earlier attempts archived on the host as `b2.aborted-1118` (prompts above the 64Ki context because the char/token estimate was low; correctly refused with 400; `--calibrate` added) and `b2.aborted-1122` (max_tokens 512 with thinking: 24/32 replies cut before the code line; one reply looped `cache_cache67` under greedy decoding on the synthetic prompt, open observation).
- **Exact check: cache off PASS (16/16 IDENTICAL); cache on DIFFERS (0/16), including one slot with no other session.** Not cross-session: divergence starts at generated token 0-11 whenever a prompt reuses a cached prefix (log: `4006 reused + 1 read`) vs the cold reference (`0 reused + 4007 read`). Discriminating runs, same fixtures, `--prompt-cache 6`: **fp16 IDENTICAL, fp8 IDENTICAL, NVFP4 shipped writer DIFFERS, NVFP4 f6 DIFFERS.** The cached and cold paths give different greedy tokens on NVFP4 only, independent of the writer.
- **Defect candidate DC-1 (open, high):** NVFP4 cached-prefix reuse is not equivalent to cold prefill. Hypotheses, not yet distinguished: (a) the NVFP4 prompt path attends its own chunk at a different precision than what it stores (fp8 shows no such gap), so history read back from the cache (prefix reuse, and also earlier chunks of a >4,096-token prompt) is seen differently from in-chunk history; (b) a checkpoint save/restore or rotation mismatch for NVFP4 rows (cf. the patch 0012 class of bug). Consequence: full3 qualified NVFP4 f6 on cold prompts; production serves 62-92% of prompt tokens from cache, so NVFP4 quality on the warm path is unqualified. Next: source read of NVFP4 prompt attention (in-chunk vs cached rows) and checkpoint restore (CPU); then a warm-path quality run vs cold on the same items.
**DC-1 narrowing (2026-11-29 11:35-11:50 PST, GPU ~6 min, CPU source read of pin + patches 0001..0022 at `/tmp/dc1-src` on the host; parity-test hunks of 0011/0012/0015/0019/0020 rejected, engine files applied):**
- Readers do not matter: NVFP4 with `BASALT_NVFP4_READER=legacy` and `b2` (decode kernels without the d1 code) also DIFFER with `--prompt-cache 6`. The decode-reader hypothesis is refuted. (A first reading that d1 quantizes Q was wrong: that is the experimental x1 reader.)
- The warm prompt path also diverges: NVFP4 f6 reference tokens with cache off vs on: `conv` (cold both times) identical; `struct` (warm: 4,006 reused + 601 read on the prompt path) first differs at token 11; `prose` (4,006 + 301) at token 9. Cold reads of the same 4,607/4,307 tokens are chunked too (2 chunks), so chunked history from the NVFP4 cache alone does not explain it.
- fp8 and fp16: a fully cached repeat equals the cold reference (exact check IDENTICAL), so the checkpoint/reuse machinery itself is exact for those formats.
- Read from `prompt.cpp:711-790`: on full visits NVFP4 writes the chunk into the cache (`ap.k_cache = c.k`) before `attention_prompt` reads it, so in-chunk rows are read in stored form (hypothesis (a) of DC-1 unlikely); sliding-window visits stage fp8 for NVFP4 (`fp8 = ... nvfp4 && c.ring`), so SWA layers are not NVFP4.
- Remaining hypotheses: (b) the state restored from a conversation checkpoint differs for NVFP4 (cells, scales or the f6/rotation metadata of a format-specific region); (c) something in the NVFP4 write depends on the chunk geometry (chunk start/size), so the same position gets different bytes cold vs warm. Discriminator: dump the cache bytes of positions 0..4,006 after a cold and after a warm read of `struct` and diff (CPU), or diff `BASALT_KV_DUMP` pre-quantisation rows for the suffix.
- Practical next test (what matters for production): quality on the warm path, i.e. run the qualified items twice through one server with the prompt cache on and score the second pass against the cold pass and fp8.
**DC-1 root cause found (2026-11-29 ~12:10 PST, source read + token tests):**
- Token level, cache off vs on, references from `batch_identity` (`results/.../b2/exact-pc0-*.json`, `exact-pc6-*.json`): **fp8 and fp16 warm == cold for all fixtures (1-token, 600-token and 300-token suffixes); NVFP4 f6 differs (struct at token 11, prose at 9)**. Readers legacy/b2/d1 all differ. DC-1 is NVFP4-specific (and by construction also k8v4/kivi*).
- `BASALT_KV_DUMP` is not usable for warm chunks (patch 0010 documents a cold prompt from 0; fp8, token-identical, shows large dump differences): that line of evidence was discarded. Also invalid: comparing generate-mode and serve-mode dumps.
- **Cause (read, `src/models/inkling2/session.cpp:1208-1209` of pin + 0001..0022):** `running_state` saves each sliding-window ring as `kKvHeads * cells * row_bytes()`, and since patch 0001 `row_bytes()` is a full visit's row (`visit_row_bytes(false)`, 80 B under NVFP4). Rings are E4M3 (128 B rows) under nvfp4, k8v4, kivi5, kivi5i4, k5v4. A checkpoint therefore kept only 62.5% of each window ring (NVFP4); on mount the rest held what the session wrote after the checkpoint. fp8/fp16/int8 have equal ring and full rows, hence exact. Upstream `6035661e` is not affected (`row_bytes()` is one size there). `running_bytes()` already sizes the buffers with `kv_bytes_of` (ring row), so the fix only changes the two regions.
- **Fix: `patches/0023-inkling2-checkpoints-save-the-whole-window-rings-under-nvfp4.patch`**, added to `nix/kivi.nix` (kivi/kivi-tests attrs). Not yet in `patches-prefill` builds (FP8 prompt attention), which need the same change. Build started on the host 12:1x PST.
- **full3 is not affected:** all 608 NVFP4 f6 prompts in full3 were cold (`pp=N/0c` in `full3/nvfp4-f6/server.log`, 0 with cached tokens). The crossfile deficit is not this bug. Production would be affected (62-92% of prompt tokens from cache).
- Gap in the existing test: `checkpoint_round_trip` runs on the default KV format and checks save/restore/save byte identity, which a symmetric short save passes. Regression coverage: the B2 exact check (`--prompt-cache 6`, NVFP4) must be IDENTICAL after 0023.
- **0023 verified (2026-11-29, `results/2026-11-29-0023/`, build `/nix/store/nwhah35p...-basalt-inkling2-kivi-tests-0.5.7`, sha256 in `provenance.txt`):** `--prompt-cache 6` exact check IDENTICAL: NVFP4 f6 16/16 (1, 2, 4, 8 slots), kivi5i4 8/8; NVFP4 f6 references with cache off and on equal the 0022 build's cold tokens (cold path unchanged, so full3 results carry over to this build); B0 parity `--extended --writer f6` exit 0, all format checks pass. **DC-1 closed.** This build is now the NVFP4 f6 working binary. Open: add 0023 to the `patches-prefill` series (FP8 prompt attention); extend `checkpoint_round_trip` to non-default KV formats.
| 2026-11-29 | next | DC-1 found by B2 exact check, root-caused (window rings checkpointed at full-row size), fixed by 0023, verified. |

### Integration and protocol (2026-11-29, CPU)
**OmniRoute (branch `inkling-provider-profile` in `/tmp/inkling-ws-c/OmniRoute`, 3 commits on `release/v3.8.52`; copy `docs/ws-c-omniroute-inkling.patch`; not pushed, not deployed):**
- D-1 unknown window: `open-sse/services/capacityPolicy.ts` + final gate in `chatCore.ts`: for strict providers (default `inkling`; `OMNIROUTE_STRICT_CAPACITY_PROVIDERS` replaces the set) a window known only from the generic 128000 catch-all is refused with 503 `context_window_unknown` and an actionable message. Other providers unchanged.
- D-2 output clamp: `enforceOutputTokenBudget(..., policy)`: strict providers refuse an explicit output limit above the room left (window minus input, or the model output cap) with 400 `output_exceeds_capacity`; with `X-OmniRoute-Allow-Output-Clamp: true` the limit is reduced and reported in `X-OmniRoute-Requested-Max-Tokens`, `-Effective-Max-Tokens`, `-Output-Clamped: true` (streaming and non-streaming) and logged. Open: emit the clamp into the call-log telemetry columns (only logged today); recommend adding `vllm` (Qwen) to the strict set at deploy so a fallback leg does not clamp silently.
- D-3 fallback: `X-OmniRoute-Fallback`, `-Requested-Model`, `-Served-Model`, `-Fallback-Reason` (previous leg's outcome kind) when a later combo leg serves. Read from `comboAttemptLoop.ts`: a leg is abandoned only when it returned no response, so a committed stream is never restarted elsewhere; OmniRoute executes no tools, so no tool is duplicated. Fallback is explicit (combo membership). Not done: engine switching on the single GPU (the lease) as a fallback action; no automatic switch exists or is added.
- Port: profile default `http://127.0.0.1:18081/v1`; `services.inkling2-rtx.port` default 18081 (`nix/module.nix`, checks updated; `checks.module-eval` builds on the host). 18081 was free on esnixi (checked `ss -ltn`, 2026-11-29 00:39 PST).
- Tests: `tests/unit/strict-capacity-policy.test.ts` 11 pass; context/output/header/chatCore/combo/fallback suites 3,252 of 3,254 pass; the 2 failures (`chatcore-sanitization` memory extraction, `combos-pagination-limit-clamp`) fail identically on the clean tree; `typecheck:core` 45 errors, all in untouched files. Not run: full `test:unit`, lint, build, live.

**Basalt protocol compatibility (source read of pin + patches, `serve/`):**
| Item | Finding |
|---|---|
| `reasoning_effort` | `frontend.py:90-106`: none/off/minimal/low/medium/high/xhigh(->max)/max and 1..100 accepted; unknown values are a 400. `high` (71% of production bodies) supported. |
| `stream_options.include_usage` | Not read; usage (prompt, completion, total, `prompt_tokens_details.cached_tokens`) is always attached to the final chunk that carries `finish_reason` (`api/openai.py:110-118`), not sent as a separate `choices: []` chunk. OmniRoute's `extractUsage` reads usage from any chunk (`open-sse/utils/usageTracking.ts:738`), so it is compatible; strict OpenAI clients that only read the trailing usage chunk would also find it on the last chunk. |
| Streaming tool calls | Per-call `index`, first delta with `id`, `type`, `function.name`, then argument deltas (`api/openai.py:96-106`). |
| Finish reasons | `stop`, `length`, `tool_calls` (only when every streamed call finished); cancel maps to `stop`. |
| Context exhaustion | 400 `invalid_request_error`, message "request exceeds the context window ... never truncated"; **patch 0024 adds `code: context_length_exceeded`** (measured behaviour of the unpatched server seen in B2 attempt 1). |
| Session identity | `handler.py:131-138`: `x-llm-flow-id`, `x-claude-code-session-id`, `x-session-id`, `x-session-affinity`, `x-grok-*` headers pick the slot; otherwise admission is prompt-only. Open: which header OmniRoute forwards upstream. |
| Output cap | `--fit-max-tokens` off by default: an oversize request is refused, not clamped (consistent with D-2). |
