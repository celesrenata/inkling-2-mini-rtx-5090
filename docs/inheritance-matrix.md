# Inheritance matrix

Every upstream component considered for Inkling 2 Mini on one RTX 5090 (SM120), with a classification and evidence.

- Qwen = `mkyt/qwen3-27b-5090` @ `3f259077600c616255d5326c2a84e36a2bbcf832` (MIT). Paths are under `engine/src/` unless noted.
- Basalt = `jesdga95/basalt` @ `6035661ec669231b1c94ff07544a9fe76282972c` (MIT). Paths are repo-relative.
- Granite = `celesrenata/granite-4-rtx-4070-ti-super` (HEAD `9b0371c3` as seen through the GitHub API; license not reported by the API, so reuse terms are unverified; it is the project owner's own repo).
- Evidence is from reading source only. Nothing was built or run, and no GPU was used. Line numbers refer to the commits above. Upstream performance numbers are the authors' claims and were not reproduced.

Classes: **Reuse directly** (copy or consume as is, keeping the MIT notice), **Adapt** (idea or code transfers with changes), **Already solved upstream** (a working upstream implementation exists for Inkling, so we do not rewrite it), **Experimental** (usable only after our own measurement), **Incompatible** (does not fit our target), **Unnecessary** (not needed for a single-card Inkling engine).

## 1. Qwen: Blackwell kernels

| Item | Class | Evidence | Note |
|---|---|---|---|
| NVFP4/FP8/BF16 `mma.sync` PTX wrappers (`mma_fp4_16864`, `mma_e4m3_16832`, ldmatrix, cp.async) | Reuse directly | `mma.cuh:51-123` | Exact PTX and fragment maps for SM120. The 507 vs 1,007 TFLOPS FP8 claim (`mma.cuh:51-69`) is the author's. |
| PDL helpers (`pdl_wait`, `launch_pdl`) | Reuse directly | `launch.cuh:1-107`, `kernels.cu:659-663` | Rule: every PDL kernel waits before reading predecessor output. |
| Batch-invariance design rule (one reduction order for decode and verify rows) | Reuse directly (rule), Adapt (code) | `skinny.cu:150-152,520-545,609-620`, `attention.cu:446-449` | Also Qwen `docs/decisions.md:164-173`: differing split-K flipped FP4 roundings. |
| NVFP4 skinny decode GEMM (M=1..64) | Adapt | `skinny.cu:1-172` | Dense projections only. No MoE or grouped variant in Qwen (no MoE kernel names in `skinny*.cu`, `gemm_mma.cu`, `kernels.cu`). |
| Prefill GEMM on mma.sync + TMA | Adapt | `gemm_mma.cu:1-40,464` | Fused GLU epilogue is SwiGLU-specific. Needs driver TMA plumbing. |
| Split-KV tensor-core decode attention | Adapt | `attention.cu:264-300,441-536` | Hard-coded head_dim 256, 24/4 GQA, 64-token pages (`common.h:43-44`, `kernels.h:370`). Inkling is 128/24/8. |
| FP8/FP4-MMA attention (`attention_tc8_kernel`, FP4 prefill mode 3) | Experimental | `attention.cu:954-971,1236-1256,1496-1530` | Extra rounding of Q and P to E4M3. No accuracy eval seen. Needs its own Inkling quality gate. |
| NVFP4 KV row format (128 B e2m1 + 16 B e4m3 scales per head row at head_dim 256) | Adapt | `attention.cu:40-102`, `kernels.h:15-18` | Only NVFP4 attention KV reference in Qwen. Basalt PR #702 is the Inkling-shaped version (see section 2). |
| Tensor-core flash prefill attention | Adapt | `attention.cu:899-1000` | No sliding-window support in what was read (unverified). |
| Two-term activation quant (W4A4x2) | Experimental | `skinny_a4x2.cu:1-20,229-300` | lm_head only. Inkling head is Q8_0 in Basalt (`model.hpp:79-80`). |
| CUDA-graph-safe launch design (fixed splits, device-resident positions) | Adapt | `attention.cu:297-300`, `kernels.h:403-410` | Graph capture itself is in `model.cc` (not read). Basalt already captures decode graphs. |
| Lanes and tree verify | Adapt | `kernels.h:20-60`, `attention.cu:2176` | Coupled to Qwen DSpine. Qwen measured tree verify at +4/+6/-4% (`docs/decisions.md:184-187`), so not needed. |
| GDN (`gdn.cu`), vision, video (`video_*.cc`, `video_nvdec.cu`) | Incompatible | `gdn.cu`, `vision.cu`, `video_nvdec.cu` | Qwen hybrid architecture and NVDEC. Inkling has no GDN. |
| RMSNorm and quant helpers | Adapt | `kernels.cu:78,266,377` | Qwen uses a zero-centered `(1+w)` norm. Inkling norm form not checked. |
| `embed_gather`, `add_pos`, `swap_bytes` | Unnecessary | `kernels.cu` | Trivial. |

## 2. Basalt: Inkling CUDA kernels

Paths under `src/models/inkling2/kernels/` unless noted.

| Item | Class | Evidence | Note |
|---|---|---|---|
| `attn_mma.cuh` PTX primitives (`ldsm_x2/x4/x4_t`, `mma16816`) | Reuse directly | `attn_mma.cuh:7-24` | FP16 `mma.m16n8k16` only. No block-scaled MMA anywhere in Inkling attention. |
| Shared-KV tensor-core decode attention, FP16/FP8 | Already solved upstream | `attn.cu:379-~800`, commit `35103984` (#626, merged) | Fixes verify-row KV re-reads. |
| INT8 KV cache and MMA reader | Already solved upstream; Adapt as template for NVFP4 | `attn.cu:808-1225`, `include/basalt/models/inkling2/kernels.hpp:22`, `prep.cuh:23-175`, commit `95024237` (#606) | Row = 128 int8 + 2 fp16 scales padded to 144 B. Best template for an NVFP4 hook. |
| NVFP4 attention KV for Inkling | Adapt (backport open PR #702) | Basalt `gh` PR #702 (OPEN, CONFLICTING); `src/models/inkling2/adapter.cpp:57-66` accepts only fp16/fp8/int8 at HEAD | Not in the clone. PR claims 80 B per head, 10.0 KiB per position, sliding-window rings stay FP8, Hadamard transform on K and Q. Unverified by us. |
| Block-scaled FP4 tensor-core QK/PV | Experimental | no fp4 in `attn*.cu`, `prep.cuh`, `caches.hpp` (grep) | Needs Q quantized to FP4. Changes numerics. |
| Slice/plan/occupancy selection (`mma_probe_plans`, `slices.hpp`) | Reuse directly | `attn.cu:1682-1919`, commit `2c5a0813` (#773) | Re-probe if smem sizes change. |
| Relative-bias, sink and gate epilogue; combine kernel | Reuse directly | `attn.cu:1067-1115,1227-~1342` | Inkling attention is not stock softmax. Any new KV format must keep it. |
| Prompt attention | Adapt (only if prompt-side KV is NVFP4) | `attn_prompt.cu:44-78,221-257` | Needs a third unpack branch. |
| Expert kernels (NVFP4, MXFP8) | Already solved upstream; Reuse directly | `experts.cu:119-236`, `expert_tile.cuh` (not read) | `kFf=1152` hard-coded (`experts.cu:15`). |
| `prompt_ops.cu` sort/combine; `stage_to_ring` | Reuse directly; `stage_to_ring` Adapt if KV row size changes | `prompt_ops.cu:26-97,98-107` | |
| Scalar split/fused INT8 kernels | Unnecessary | `attn.cu:179,1344-1637` | Only for short-context INT8. |
| Parity tests (`inkling2_kv_int8_parity`, `kernels_parity`, `experts_parity`) | Reuse directly as templates | `CMakeLists.txt:275-299`, `kv_int8_parity.cu` | Best template for an NVFP4 KV parity test. All need a GPU. |
| Whole Basalt engine as a drop-in generic engine | Incompatible | `kernels.hpp:19-25`, `experts.cu:15` | Geometry is compile-time (24x128, 8 KV heads, width 2304). Fine for Inkling, not generic. |

## 3. Basalt: expert placement and CPU execution

| Item | Class | Evidence | Note |
|---|---|---|---|
| `plan_spill` (which experts live in RAM) | Reuse directly | `src/models/inkling2/spill.cpp:11-105`, `spill.hpp` | Pure host logic. Profile strongly preferred (`data/profiles/inkling2-24x128.prof` exists in tree; contents unverified). |
| CPU expert orchestration (doorbell thread, graph-captured) | Reuse directly; tune `pool_workers` and affinity (Adapt at config level) | `src/models/inkling2/cpu_experts.cpp:174-224,273-282,287-289` | Spin thread burns one core up to 20 ms after each visit. |
| Optional peer-card path | Unnecessary | `cpu_experts.cpp:59-60,140-150` | One card. |
| AVX2 expert kernels (NVFP4, MXFP4, IQ, K-quants) | Reuse directly | `src/kernels/cpu/native_expert.cpp:189-320`, `nvfp4_avx2.cpp`, `mxfp4_avx2.cpp` | Selected by `cpu_avx2_ok()` (`expert_layout.cpp:42-60`). Zen 2 throughput unmeasured, so Experimental until measured. |
| AVX-512, VBMI, AVX-VNNI kernels | Incompatible (never run on Zen 2, harmless) | `expert_layout.cpp:22-41,61-71` | Host `lscpu` shows avx2, bmi2, fma, no avx512, no VNNI. |
| PR #860 (AVX-512 without VBMI) | Unnecessary | PR #860 file list; `expert_layout.cpp:35-39` | Zen 2 has no AVX-512 at all. |
| `CopyHeat` visit-aware promote/demote | Already solved upstream; constants Experimental | `copy_heat.hpp:15-112`, `model.cpp:536-538,1340-1362` | Half-life 320, visit power 0.75, +25%/+16 swap margin are Basalt-tuned. |
| Loan (idle prompt arena holds hot experts) | Reuse directly (one session only); Experimental | `loan_layout.hpp:20-29`, `model.cpp:1387-1420` | Disabled when sessions != 1 (`model.cpp:1389`). |
| Elastic promote/demote as KV grows | Already solved upstream | `model.cpp:~531,1000-1038`, `spill.hpp:81-98` | Our decision is only `--max-context` and `--kv`. |
| Expert profile reader | Reuse directly | `src/core/expert_cache.cpp:14-66` | Rejects layer/expert shape mismatch (`:36-44`). |
| `expert_tier.cpp` / rest of `expert_cache.cpp` | Unnecessary | `src/core/expert_tier.cpp` | Appears to serve the generic/qwen4exp path. Use by inkling2 unverified. |
| `qwen4exp/prefill/cpu_experts.cpp` | Unnecessary | `src/models/qwen4exp/prefill/cpu_experts.cpp` | Qwen-family path. |

## 4. Qwen: memory management

| Item | Class | Evidence | Note |
|---|---|---|---|
| Named pools, planned then committed once | Reuse directly | `memory.h:1-60`, `memory.cc:215-234` | Rename `q27`/`Q27_*`. Depends on `common.h` helpers. |
| VRAM budget (`make_budget`, NVML-aware free) | Adapt | `memory.cc:236-266` | 30.3 GiB cap and 0.6 GiB margin were measured on WSL2/Windows. Re-measure on NixOS. |
| Memory-plan check and log | Reuse directly | `memory.cc:268-285` | Plan-only construction needs an Inkling constructor that sizes without allocating (Adapt). |
| CUDA VMM pool with release/restore | Reuse directly (mechanism) | `memory.cc:94-213`, `memory.h:18` | Basalt already uses VMM for elastic KV (`session.cpp:~370`), so Experimental whether we need ours. |
| Refcounted `PagePool` | Reuse directly | `prefix_cache.h:305-364` | Pure host C++. Page = 64 tokens (`kernels.h:370`). |
| Block-major KV layout | Adapt | `model.cc:76-78,585`, `docs/decisions.md` P7-13 | Slice count tied to 16 attention layers. Inkling has 8 full visits. |
| Copy-on-write for prefix reuse | Reuse directly (full-attention); open for sliding window | `prefix_cache.h:289-295`, `model.cc:705-725` | Window contents at the resume point are not covered. |
| Checkpoint prefix cache for GDN state | Incompatible in design; plumbing Adapt | `prefix_cache.h:366-377`, `model.cc:613-752` | Inkling has no recurrent state across tokens (assumed, see model-contract). Page-hash prefix cache is the fit. LRU, COW and boundary heuristics transfer. |
| Parking areas in the KV pool | Incompatible / Unnecessary | `model.cc:190-198,2031-2165` | Exists to store ~190 MiB GDN state. `reserve_range` is the reusable core. |
| Lending (KV blocks to NVDEC) | Unnecessary | `model.cc:2072-2116` | Video decode only. |
| Admission and `KvFull` handling | Adapt | `docs/architecture.md` section 10; `model.cc:592-611` | Server/scheduler code not read. `MIN_SEQ_TPS` model is Qwen-measured: Experimental. |
| KV sizing order (weights, activations, lanes, then KV = remainder) | Reuse directly | `model.cc:199-231` | Numbers Adapt. |
| Activation arena sized from worst-case chunk | Adapt | `model.cc:86-120` | |
| Weight prefetcher (threads, pinned slots, event-gated release) | Reuse directly | `prefetch.cc:1-102` | Depends on `prefetch.h` (not read). Basalt has its own loader, so only needed for a standalone engine. |
| `frontend/plan.py`, `launch.py` memory planning | Adapt | `frontend/plan.py:1-57`, `launch.py:118-247,296-322` | Needs `Engine.plan` binding. Basis for `inkling2-memory-plan`. |

## 5. Speculative decoding

| Item | Class | Evidence | Note |
|---|---|---|---|
| DSpark drafter (checkpoint's own `mtp.safetensors`) | Already solved upstream | `src/models/inkling2/dspark.{hpp,cpp}`, `kernels/dspark.cu`, `docs/models/inkling2.md:185-193` | On by default in Basalt. Kernel contracts at `dspark_kernels.hpp:34-95` are the spec if we build our own. |
| Batched multi-session DSpark | Adapt | `dspark.cpp:1053-1386` | Only for concurrent sessions. |
| Inkling DFlash2 drafter | Experimental | `dflash2.{hpp,cpp}`, `kernels/dflash2.cu`, PR #763 (merged) | No DSpark-vs-DFlash2 number found. Qwen service uses DFlash2, but weights are Qwen-specific. |
| `DraftPolicy` | Reuse directly | `include/basalt/spec/draft_policy.hpp:19-92`, `src/spec/draft_policy.cpp` | Pure host C++. Re-tune priors (`kShape`, `kPriorQ`) for the 5090. |
| `SuffixDrafter` prompt lookup | Reuse directly, gated behind the policy | `include/basalt/spec/suffix_drafter.hpp`, `docs/changelog/0.5.6.md:19` | Qwen found lookup not worth enabling by default (`docs/decisions.md:188-190`). |
| `spec::Controller`/`CostModel` | Unnecessary | `include/basalt/spec/controller.hpp:24-70` | Superseded by `DraftPolicy`. |
| Stochastic speculation, PRs #823, #824, #825, #826 | Experimental | open PRs, authors' benchmarks (#824-#826 on an RTX 5070) | Defer. Coding traffic is mostly greedy or low-temperature (assumption). Land order #824, #825, #826; #823 independent. |
| PR #825 VRAM reclamation | Adapt, low priority | PR #825 | Incompatible with designs that do not use `DsparkWeights::finish()`. |
| Qwen DSpine drafter (`draft.{h,cc,cu}`) | Incompatible | `engine/src/draft.h:1-60` | Qwen dims (hidden 5120, mask id 248070). Design already solved by DSpark. |
| Qwen adaptive verify width (`ConfCalib`) | Adapt (idea) | `spec.h:60-72`, `draft.h:325-351` | Prefer Basalt `DraftPolicy`. |
| Qwen recursive rejection sampling and `scripts/spec_sampling_test.py` | Reuse directly (test method), Adapt (kernels) | `sampling.cu:386-400`, `scripts/spec_sampling_test.py` | Chi-square harness is model-agnostic. |
| Qwen draft-vocab restriction | Adapt (method) | `tools/draft_vocab.py` | Not needed: DSpark uses full vocab with a 2-bit screen. |
| Qwen GDN verify without state write plus replay | Incompatible | `docs/decisions.md:174-178` | Whether Inkling's loop/short-conv state needs replay under verify is unverified. Basalt handles it (`dspark.cpp:894-918`). |
| Granite `train_eagle.py` | Unnecessary now; Adapt if a custom head is ever needed | `scripts/eagle/train_eagle.py` | Inkling ships its own drafter. |
| Granite `eagle_gpu.cu`, `speculative_verify`, `draft_lookup` | Incompatible | Granite `eagle_gpu.cu` (1076 lines), `speculative_verify.cc` (63), `draft_lookup.cc` (35); directory not recorded by the reader | Granite dense dims. |
| Granite EAGLE perf-spec method | Reuse directly (method) | `docs/eagle-2x-performance-spec.md` | Numbers are Granite/4070 Ti Super specific. |

## 6. Benchmark and validation

| Item | Class | Evidence | Note |
|---|---|---|---|
| Qwen `scripts/bench_agentic.py` | Reuse directly (skeleton); `/metrics` names Adapt | `bench_agentic.py:105-146,220-318` | Cold/warm TTFT, agent sessions, long context. Extend to 1M. |
| Qwen `scripts/bench_concurrent.py` | Reuse directly | `bench_concurrent.py:66-98` | Pass `--concurrency 1,2,4,8,16,32`. Overlap-window metric is right for batched decode. |
| Qwen `scripts/needle_test.py` | Reuse directly; Adapt sizes and JSON output | `needle_test.py:49-54` | Defaults stop at 180K. |
| Qwen `scripts/quality_gsm8k.py` | Reuse directly | `quality_gsm8k.py:53-60` | Change `--model`. |
| Qwen `scripts/quality_tools.py` (BFCL, `--context`) | Reuse directly | `quality_tools.py:83-282` | Closest to the coding service. Needs network once. |
| Qwen `scripts/soak_test.py` | Adapt | `soak_test.py:150-407` | Container-memory sampler is docker-specific. `longbatch` is useful. |
| Qwen `scripts/bench_energy.py` | Adapt (optional) | `bench_energy.py:47-79` | NVML energy counter. |
| Qwen `scripts/bench_roofline.py` Telemetry class | Reuse directly (pattern) | `bench_roofline.py:23-82` | Rest is in-process. |
| Qwen in-process tools (`bench_decode`, `bench_spec`, `prefix_cache_test`, `decode_consistency`) | Incompatible (code); Adapt (idea) | `bench_decode.py`, `prefix_cache_test.py:25-30` | Tied to Qwen engine binding and `Q27_*` env. |
| Qwen `lend_test.py`, `park_test.py` | Unnecessary | `lend_test.py`, `park_test.py` | NVDEC lending and parking. |
| Basalt `tools/quality_suite/` (KLD vs BF16 reference, 417 conversations) | Adapt | `tools/quality_suite/common.py:1-4`, `docs/precision/quality-suite.md` | Token roles are Gemma-4 markup; Inkling needs a new map. Needs a BF16 reference path (fit on one 5090 unverified). |
| Basalt `tools/ppl_gate.py` | Adapt | `ppl_gate.py:238` (`--architecture inkling2`) | Basalt-binary specific. |
| Basalt `tools/greedy_identity.py`, `batch_identity.py` | Adapt | `greedy_identity.py`, `batch_identity.py` | Extend `--slots` beyond 8. |
| Basalt `tools/serve_soak.py` | Adapt (pick one of this or Qwen soak) | `serve_soak.py:1-8` | `/slots` is Basalt-specific. |
| Basalt `data/bench/` fixtures and `data/bench/inkling2/` | Reuse directly if tokenizer ids match | `data/bench/` | Contents of `inkling2/` unverified. |
| Basalt `gpu_identity.py`, community gate/sync/calibrate | Unnecessary | `tools/gpu_identity.py`, `tools/community_gate.py` | Single card; community workflow. |
| Granite `reference/granite/golden.py` | Adapt | `golden.py:82-91,373-460` | Framework only. Granite docs state no real golden outputs exist yet (`docs/golden.md:1-4`). |
| Granite `scripts/conc_bench.py` | Adapt | `conc_bench.py:67-78` | Concurrent output must equal sequential output token for token. |
| Tasks per GPU-hour | none upstream | n/a | New work. See `benchmark-plan.md`. |

## 7. Integration and deployment

| Item | Class | Evidence | Note |
|---|---|---|---|
| `gpu_launch.py` + `arcane-gpu-lock.service` + `/run/arcane-gpu/5090.lock` | Reuse directly | `nix-flakes-refactored/esnixi/gpu_launch.py:1-10`, `esnixi/vllm-idle.nix:4-30` | Blocking exclusive `flock`. A second service waits silently until Qwen exits. Lock is 0660 root:vllm. |
| Flake input pattern | Reuse directly | `nix-flakes-refactored/flake.nix:41-43` | `qwen27b.url`, `inputs.nixpkgs.follows`. Paths are in the host's flake repo, not in this repo. |
| Wrapper module shape (`my.engines.<name>`, custom `execStart`) | Adapt | `esnixi/qwen3-engine.nix:38-139` | Becomes `my.engines.inkling2` (proposal). |
| Upstream NixOS module | Adapt (pattern) | `qwen3-27b-5090/nix/module.nix:28-411` | Options are Qwen-specific (`WEIGHTS`, `SPEC`, `Q27_LIB`). Basalt env vars: Incompatible. |
| Qwen engine derivation | Adapt | `qwen3-27b-5090/nix/engine.nix:1-55` | cmake, ninja, `cuda_nvcc`, `doCheck=false`. |
| GPU name check `qwen27b-gpu-check` | Adapt | `module.nix:~391-407` | Requires name matching `*RTX*5090*`. |
| nginx vhosts 2701/9091 | Reuse directly if Inkling takes the same port; otherwise Adapt | `esnixi/vllm-proxy.nix:42-70` | Proposal is a second loopback port and vhost so the Qwen contract stays untouched. |
| OmniRoute `openai-compatible` provider node | Reuse directly | `OmniRoute src/app/api/provider-nodes/route.ts:140-228` | No code needed. A registry entry is Unnecessary for an experiment. |
| Menagerie | Unnecessary (no change) | `menagerie/nix/modes/aar/tools/aar/omniroute.py` (consumes OmniRoute model ids; no 5090 provider config) | |
| Basalt Nix packaging | Experimental | no `*.nix` file in the Basalt clone (`find -name "*.nix"` empty); `Dockerfile` header for layout | Needs `-DBASALT_MODELS=inkling2` (`CMakeLists.txt:84`, README.md:32-35, PR #731), CUDA arch 120 (`CMakeLists.txt:3-5,46-49`), install-root layout (`bin/ serve/ tools/ data/ .venv/`, Dockerfile header). |
| Basalt HTTP server (`serve/handler.py`) | Reuse directly | `handler.py:441,485,507,665-675` | OpenAI, Anthropic, Responses, `/metrics`. Auth behavior unverified. |
| Basalt `/models/unload` (#698) | Unnecessary / careful | PR #698 | Could free VRAM while bypassing the flock lease. |
| Basalt DQ8 pack | Incompatible | issue #859 (OPEN) | Use the `NVFP4-MX8` pack. |
| vLLM for Inkling on a 5090 | Incompatible (today) | vLLM issue #69081 (DSpark on SM120 fails) | Recipe lists no RTX 5090. Issue list was a truncated search. |
| SGLang for Inkling on a 5090 | Incompatible (today) | SGLang issue #51896 | Three SM100 gates. |
| llama.cpp for Inkling | Experimental | llama.cpp PRs #32695, #33186, #33198; issues #32778, #33091, #32710 | Support is in open PRs. |
