# Next steps

> **Historical planning document.** Inkling is now deployed on `esnixi`; Qwen remains installed as rollback. The current production state is [`status-2026-11-30-ratfire2.md`](status-2026-11-30-ratfire2.md). The authorization and experiment items below are retained as the pre-deployment plan and must not be read as a statement that production is absent.

## Needs GPU access (user must say yes first, per the user's instruction)

The GPU belongs to `qwen27b.service`, which holds a blocking exclusive `flock` on `/run/arcane-gpu/5090.lock`. Any GPU use means stopping that service for a window.

- Run the GPU parity tests of the pinned build: `inkling2_kv_int8_parity`, `inkling2_kernels_parity`, `inkling2_experts_parity` (wrapper `inkling2-parity`, which refuses without `INKLING2_ALLOW_GPU=1`). They are built already; running them needs the GPU.
- Fetch the `Inkling-2-Mini-NVFP4-MX8.basalt` pack (19.6 GB) onto the host.
- Measure PCIe link speed under load, VRAM free, clocks and power.
- Run Basalt's `avx_bench` on the 3900X and a spill-depth sweep, with the Qwen service stopped, to get CPU expert throughput and usable RAM.
- Baseline benchmarks and quality gates from `benchmark-plan.md`.
- Test NVFP4 KV (the `patches/` series for PR #702, compiled but never run) against fp8, starting with `inkling2_kv_nvfp4_parity`.
- Long-context quality gate for NVFP4 vs fp8 KV: `tools/inkling2-quality`, design in `quality.md`, host commands in `quality-run-plan.md`. Built and self-tested on CPU only; needs the user to confirm the gates and a GPU window.

## Needs user authorization

- Stopping `qwen27b.service`, and when.
- Applying the `nix-flakes-refactored` change (flake input plus wrapper module). It is prepared as `docs/nix-flakes-refactored-integration.patch` and explained in `docs/integration.md`; that repo has pre-existing staged edits, so it was not touched.
- Fetching the model pack onto the host (19.6 GB on `/var/lib/vllm`, btrfs).
- Choosing a loopback port and an OmniRoute provider node for Inkling.
- Choice in `architecture-decisions.md` AD-1 (pinned Basalt plus patches vs fork vs standalone).
- Drive use: `nvme1n1` is unmounted and was not inspected. Nothing should touch it without approval.

## Needs no GPU or authorization
Done in the build phase: flake skeleton and wrappers, a host build with no GPU use, the PR #702 rebase as a patch series, the section 7 items in `model-contract.md`, and the integration patch. Still open and not needing the GPU:
- Token-role map and fixtures for Inkling in the quality suite.
- A memory planner (`inkling2-memory-plan`): Basalt has none for this model (`basalt-plan` exists only in the qwen4exp build; `--gpu-plan` prints only the GPU choice). It would be new code in this repo, and not started.
- Read the PR #702 resolution (`patches/README.md`) against the pin's elastic KV pool by someone who knows that code.
- The drafter's tensor names and shapes: `mtp.safetensors` has no index, so `model-contract.md` section 7 item 1 stays partly open until its header is read (a small range request, not the weights; not done without a go-ahead).
## First NVFP4 attention KV design sketch

Goal: store the 8 full-attention visits' K and V in NVFP4 (E2M1 codes, E4M3 scale per 16 values) and cut KV from 16 KiB per position (fp8) to about 10 KiB. This is a sketch grounded in source reading. PR #702 already proposes an implementation, so the first task is to evaluate and rebase it, not to write this from scratch.

**Starting points**

- Basalt `attn_mma.cuh:7-24` holds only the primitives (`ldsm_x2/x4/x4_t`, `mma16816` = `mma.sync.m16n8k16` FP16). No block-scaled MMA exists in Inkling attention today.
- Basalt's INT8 reader (`attn.cu:808-1225`, `kernels.hpp:22`, `prep.cuh:23-175`) is the nearest analogue. Row = 128 int8 + two fp16 scales, padded to 144 B. Tiles arrive by `cp.async.cg` in 16 B pieces, expand to FP16 in shared memory, then `mma16816`.
- Basalt's `include/basalt/kernels/kv_fp4.cuh` already has NVFP4 K/V row helpers (E4M3 scale per 16, E2M1 codes) and a normalized 256-point Hadamard transform, built for Qwen3.8-27B.
- Qwen's NVFP4 attention (`attention.cu:40-102,965-966,1236-1256,1496-1530`, `mma.cuh:71-80`) uses 144 B per token per head at head_dim 256: 128 B of codes plus 16 B of scales. It runs QK^T on FP4 MMAs in prefill and FP8 MMAs in decode, with Q and P rounded to E4M3. Its cost in accuracy is not evaluated in the files read.

**Step 1: row format and writer (low risk)**

- Per head row of 128 values: 64 B E2M1 codes + 8 B E4M3 scales (one per 16 values). 72 B pads to 80 B so 16 B `cp.async.cg` pieces still align. That gives 80 B x 8 heads x 2 (K, V) x 8 visits = 10,240 B = 10.0 KiB per position, in line with PR #702's claim (unverified).
- New branch in `kv_cache_row_bytes` (`kernels.hpp:23`), writer `store_kv` (`prep.cuh:159`), `stage_to_ring_kernel` (`prompt_ops.cu:98`), flag in `AttnArgs` (`kernels.hpp:133-134` has `fp8`, `int8` only) and in `adapter.cpp:57-66`.
- Keep the sliding-window rings at FP8. They are small (about 162 MiB for 40 visits in fp16, derived) and the PR does the same.

**Step 2: reader, FP16 MMA path (bandwidth win only)**

- Copy the INT8 reader's structure: fetch 4 pieces of 16 B per row plus one scale piece instead of 8 pieces (`mma_prefetch`, `mma_load_register_tile`, `attn.cu:827-856,903-925`).
- Expand E2M1 to FP16 in place of `unpack16_int8_h2` (`attn.cu:~123-160`), using `cvt.rn.f16x2.e2m1x2` on sm_120a if available (Basalt's expert path already uses an sm_120a E2M1 conversion, `CMakeLists.txt:262`; availability inside attention was not tested).
- Scale handling: the INT8 reader accumulates QK in two partials per 64-channel scale group (`attn.cu:1019-1042`). NVFP4 has one scale per 16 channels, which is one per `m16n8k16` k-step, so either pre-apply the E4M3 scale at expand time or keep 8 partials. Whether E2M1 x E4M3 stays exact in FP16 is not verified. Check overflow.
- Keep the Inkling epilogue intact: relative-bias term, per-head sink, gate, and the combine kernel (`attn.cu:1067-1115,1227+`).
- Reuse `mma_probe_plans` and `slices.hpp` (`attn.cu:1682-1919`). Re-probe because shared-memory sizes change.
- Prompt-side attention (`attn_prompt.cu:221-257`) needs a third unpack branch if prompt KV is written as NVFP4.

**Step 3: validation before any speed work**

- Clone `kv_int8_parity.cu` (`check_attention_mma`, `same_output`, `cpu_attention`) for NVFP4 with a CPU reference.
- Quality gates from `benchmark-plan.md` section 4 against fp8 KV, before and after the Hadamard transform. Use Basalt's KLD suite.
- Stay close to the INT8 batch-invariance property: one reduction order for decode and verify rows (Qwen `attention.cu:446-449`).

**Step 4 (experimental, only after steps 1 to 3 pass)**

- Block-scaled FP4 MMA for QK (`mma.kind::mxf4nvf4.block_scale`, wrapper `mma_fp4_16864`, Qwen `mma.cuh:71-80`). This needs Q quantized to FP4, changes numerics, and is not bit-comparable with the INT8 path. Qwen's tc8 route (E4M3 Q and P) is the other option. Both need their own Inkling quality evidence.

**Risks**

- PR #702 is OPEN and CONFLICTING. It touches 20 files, and the pinned commit may not accept it cleanly.
- The Hadamard transform on K and Q changes numerics across the whole attention path (PR text, unverified).
- Capacity gain is 6 KiB per position (16 to about 10 KiB): at 262,144 tokens, about 1.5 GiB. It matters mostly at long contexts and at high concurrency, and in turn frees VRAM that becomes more card-resident experts. The decode-speed benefit has not been measured.
