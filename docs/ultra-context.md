# Ultra-context profile: ISTA GSQ-RCO IQ3_S weights with NVFP4 KV
**Nothing in this document ran on a GPU.** The pack was built on the host CPU (no CUDA, `qwen27b.service` untouched). Every capacity figure below is an **estimate** computed from the pack's byte counts and the measured official-pack baseline. Run steps are in `ultra-context-run-plan.md`.
## Status in one paragraph
Decode for the pack's IQ/Q2_0 experts is implemented in `patches-iq/0201..0202` (flake attrs `basalt-iq`, `basalt-iq-tests`). It was built and its CPU tests pass in the nix build; **no GPU kernel has run**. The GPU parity test `inkling2_experts_iq_parity` is built and unrun, so correctness and speed on the card are unknown. `plan()` now refuses, naming layer and types, any layer whose expert types are not supported. Run steps are in `ultra-context-run-plan.md`.
## Provenance and licenses
| Item | Source | Size / hash | License |
|---|---|---|---|
| Base model | `thinkingmachines/Inkling-2-Mini` | official NVFP4/MXFP8 release | apache-2.0 (HF metadata) |
| GSQ-RCO IQ3_S GGUF | `ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF` (HF rev `f0da1097`) | 11,425,259,648 B, sha256 `8a351537...a4cb`; matches HF lfs oid | apache-2.0 (HF metadata) |
| DSpark Q8_0 drafter GGUF | same repo | 404,128,576 B, sha256 `7cca0010...8c48`; matches lfs oid | apache-2.0 (HF metadata) |
| Converted pack | built here | `~/inkling-models/Inkling-2-Mini-GSQ-RCO-IQ3_S.basalt`, 12,834,661,410 B, sha256 `83b21e7f70b59c13dfa5f9c451a976aab59947d516df39d41616fcde88aab093` | derived from the above |
| Converter and engine port | Basalt PRs #750 and #799 on pin `6035661e` | `patches-ultra/0101..0104` | Basalt is MIT per `quality.md`; the PRs' own license was not checked |
The README and allocation txt on the host are not LFS files, so there is no oid to compare; the README size matches HF. HF license fields were read from the HF API, not from the model cards' text.
## Conversion (CPU only)
Command, run as `celes` under `nice -n 19 ionice -c3` in a nix-shell with numpy, safetensors and regex:
```
python3 convert.py --gguf ~/inkling-models/ista/Inkling-2-Mini-GSQ-RCO-IQ3_S.gguf \
  --sections-from ~/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt \
  --out ~/inkling-models/Inkling-2-Mini-GSQ-RCO-IQ3_S.basalt --workers 4 --name Inkling-2-Mini-GSQ-RCO-IQ3_S
```
Exit 0, 126.1 s (converter), 127.19 s wall. `--sections-from` supplied the vision projector and tokenizer files from the official pack. **No drafter is embedded**: the PR converter writes none, `--dspark` is deepseek41 only, and this tree has no loader for the Q8_0 DSpark GGUF. Not run: `--verify` (unavailable for inkling2 here) and any engine load. Sections (bytes): experts 9,523,298,304; gguf 2,632,988,064; vision/mmproj 641,805,664; meta 8,479,778. Official pack: experts 15,670,484,992; gguf 3,257,070,592. Log: `.agents/tasks/ultra-context/convert.log` (not in git).
## Tensor map
Read back from the pack (`convert.log`) and from the code. Sizes are on-disk bytes.
| Group | Format | Bytes | Where it lives (code reading, not a GPU observation) |
|---|---|---:|---|
| Routed experts, 24 layers x 128 | gate/up and down types stored as in the GGUF, no requantization | 9,523,298,304 (8.869 GiB) | GPU-resident when they fit; CPU spill path exists but refuses Q2_0 gate/up (none in this file) |
| Gate/up per layer | IQ2_XXS 6, IQ2_XS 2, IQ3_XXS 6, IQ1_S 3, IQ3_S 4, IQ2_S 3 layers | | only 4 of 24 layers are IQ3_S |
| Down per layer | IQ4_NL 21 layers, Q2_0 3 layers (0, 1, 3) | | |
| Attention projections and `attn_rel`, `attn_sink` | Q8_0 (176 tensors) | 686,380,032 | GPU |
| Routers (`ffn_gate_inp`), norms, convs, clips, biases | F32 (334 tensors) | 34,277,376 | GPU |
| Loop-control tensors | BF16 (part of the 146 BF16 tensors) | about 56.6 MB (1,900,357,632 minus the two 921,867,264 B tables) | GPU |
| `token_embd.weight` | BF16 [2304, 200058] | 921,867,264 | host RAM (the embedding is host-resident in Basalt; ISTA's "10.50 GB GPU weights" figure assumes this too) |
| `output.weight` | BF16 [2304, 200058] | 921,867,264 | placement not determined from the code; see the capacity range below |
| Vision projector | copied from official pack | 641,805,664 | not used for text runs |
Per-layer gate/up and down types are in `convert.log` (lines after `# experts v6`); they match ISTA's allocation file layer by layer.
## Expert formats and decode handling
Per layer (from `convert.log`, same as ISTA's allocation file). Block sizes from `ggml_common.h`.
| Gate/up (up has the same type) | ggml type | Layers | Down | ggml type | Layers |
|---|---:|---|---|---:|---|
| IQ2_XXS | 16 | 3, 4, 5, 7, 18, 19 | IQ4_NL | 20 | 21 layers (all except 0, 1, 3) |
| IQ2_XS | 17 | 12, 14 | Q2_0 | 42 | 0, 1, 3 |
| IQ3_XXS | 18 | 8, 11, 13, 17, 20, 22 | | | |
| IQ1_S | 19 | 0, 1, 2 | | | |
| IQ3_S | 21 | 9, 10, 15, 21 | | | |
| IQ2_S | 22 | 6, 16, 23 | | | |
- **Decode (new):** `iq_gate_up` and `iq_down` (`experts_iq*.cu`) stage the quantized bytes with `cp.async` and decode them in registers with `iq_tile_decode.hpp`, feeding the existing f16 `mma.sync m16n8k16` dataflow. Gate/up chunks are one 256-value superblock, down chunks 128 values (IQ4_NL 4 blocks, Q2_0 2 blocks). Codebooks are copied to shared memory at kernel start. Shapes: Small (8 entries x 64 rows x 3 stages, 128 threads) for fewer than 128 pairs, Mid (16 x 128 x 2, 256 threads) otherwise. No Wide shape.
- **Prefill:** unchanged by this work, still the MMQ path (`moe_mmq.cu`) from the earlier reading; `mmq::fits()` may still refuse on the 5090.
- **Numerics:** weights are exact fp16, the round-to-nearest of the ggml `dequantize_row_*` value (bitwise equal on the CPU test for all 8 formats). Activations and the hidden vector are f16 (`xh_` is f16 for these types). Accumulation is four fp32 chains added as (c0+c1)+(c2+c3), scale 1. This is **not** bitwise equal to llama.cpp's q8_1 dot path or to the MMQ prefill path; it avoids quantizing activations to int8. CPU emulation of the tile dataflow stays within 6.5e-4 (relative to max |ref|) of a double reference on f32 weights (synthetic blocks, CPU, not a GPU result).
- **Tile resources (ptxas build output, not performance):** Small kernels use 158 to 233 registers with no spills (IQ1_S Small is 233). Mid gate/up kernels are capped at 128 registers; four spill: IQ2_XXS (4 B stores, 36 B loads), IQ2_XS (32/160), IQ3_XXS (8/136), IQ3_S (8/136). Down kernels use 88 to 121 registers, no spills. Static shared memory includes codebooks (IQ1_S 16 KB, IQ2_S 8 KB, IQ2_XS 4 KB). Full table: `.agents/tasks/iq-decode/resource-usage.txt` (not in git). Whether the spills matter is unknown until a GPU timing exists.
- **KV composition:** no new workspace. The kernels reuse `ex_h_`, `ex_tk_` and `xh_`, so the capacity estimates below are not reduced by decode scratch (the MMQ prefill scratch question remains).
- **Tests:** `iq_tile_decode_cpu` and `iq_expert_cpu_e2e` run in `basalt-iq-tests` (`ctest -L cpu`); `inkling2_experts_iq_parity` (gpu label) compares against a CPU reference for every pack (gu, down) pair, rows 1..16 and 40, and checks row-alone vs batched and fused vs separate finish bitwise. Its bounds have not been exercised.
- **License:** the decode follows llama.cpp (MIT, commit `3cf03257f219afbe7334045ff7c6a06ac68c627d`: `ggml-common.h`, `ggml-quants.c`, `dequantize.cuh`, `vecdotq.cuh`); see `THIRD_PARTY_LICENSES`.
## Drafter (DSpark) decision
The ISTA Q8_0 DSpark GGUF is **not used**: the tree has no loader for it. The drafter is grafted from the native checkpoint into a copy of the pack with `tools/convert/dspark_graft.py` (undoable, see the run plan). Speculative decode speed with the graft is unmeasured.

## Predicted capacity at `--max-context 1048576` (estimates)
Measured baseline with the official pack (`kv-precision.md`): 27.84 GiB free at start, experts 14.62 GiB + dense 1.14 GiB resident, KV pool 10,248 MiB = 524,288 fp8 or 747,110 nvfp4 positions. Neither reaches 1,048,576.
Arithmetic (MiB):
- Free 28,508; experts 14,971; dense 1,167; pool 10,248. Unexplained remainder (workspace, graphs, reserve): 2,122. Assumed unchanged.
- Expert bytes: official pack section is 14.594 GiB against 14.62 GiB resident (+0.17%). Same factor on the new section: 8.869 GiB gives about 8.88 GiB = 9,097 MiB resident.
- Dense: not determinable from here. Two cases. (A) same as official, 1.14 GiB. (B) 0.74 GiB, the Q8_0 + F32 + control bytes alone, if both BF16 tables are off the GPU. If `output.weight` is on the GPU, case A is the safer bound.
- Pool density from the baseline: fp8 51.16 positions/MiB, nvfp4 72.90 positions/MiB. This assumes pool size scales linearly with positions, which the sliding-window layers' fixed part may violate.
| Case | Pool (est.) | fp8 positions (est.) | nvfp4 positions (est.) |
|---|---:|---:|---:|
| A: dense 1.14 GiB | 16,122 MiB | about 825,000 | about 1,175,000 |
| B: dense 0.74 GiB | 16,531 MiB | about 846,000 | about 1,205,000 |
| Needed for 1,048,576 | | 20,496 MiB | 14,383 MiB |
Estimated outcome: nvfp4 KV reaches 1M positions with all experts resident, with about 1,700 to 2,100 MiB of pool to spare in these cases. fp8 does not (about 80% of 1M). The estimate depends on the pool being sized from free memory, as in the baseline where both KV formats got an identical 10,248 MiB pool. If the engine's planner reserves more for IQ expert workspace (the MMQ kernels' scratch), the margin shrinks; that is unknown until a card-plan readout exists.
Expert weight bytes drop by about 5.7 GiB (14.62 to about 8.88), which is the source of the extra pool.
## Precision differs from training (quality caveat)
Inkling is trained natively in NVFP4 (layers 0 to 19 experts) and MXFP8 (layers 20 to 23 experts). GSQ-RCO is a post-training requantization into integer formats from IQ1_S to IQ4_NL and Q2_0, mixed per layer. The official pack remains the reference. The profile must be quality-gated against it before use: ISTA's published AIME25, GPQA-D and LiveCodeBench v6 retention (99.2% of native average for IQ3_S: 98.33, 86.20, 79.05 against 99.33, 86.87, 79.62) is their claim on their stack, not our measurement, and says nothing about Basalt's kernels, 1M-context retrieval or NVFP4 KV on top. Gates and harness: `quality.md`, `quality-run-plan.md`. Note also that only 4 of 24 layers are IQ3_S; 3 gate/up layers are IQ1_S, so layer-level damage is possible even if the average holds.
## Brief option: all-NVFP4 experts (WhiskyAKM/Inkling-2-Mini-NVFP4-GGUF, apache-2.0 per HF metadata)
Not implemented. It requantizes the MXFP8 experts of layers 20 to 23 to NVFP4 (post-training, so it also departs from the trained precision). Estimate from the measured 15,670,484,992 B expert section: NVFP4 is 4.5 bits per weight and MXFP8 8.25, so a layer is about 573 MB in NVFP4 and about 1,051 MB in MXFP8; four layers save about 1.91 GB, **about 1.78 GiB of VRAM** (about 1,820 MiB of pool, roughly 93k fp8 or 133k nvfp4 positions by the linear density above). The experts would stay in a format the current decode path accepts, but this tree has no GGUF NVFP4 loader, so it needs one. Reported GGUF size 15.2 GB leaves most of the dense and embedding difference unexplained here.
## Risks
- The decode kernels have never run on a GPU; the parity test is the first gate.
- `mmq::fits()` depends on the card's shared-memory size at run time (`moe_mmq.cu:196-220`); prefill may refuse on the 5090.
- Prefill and decode speed with IQ kernels is unmeasured. The new decode kernels use f16 `mma.sync` with in-register decode; Mid gate/up kernels spill in four formats.
- No drafter unless grafted (see above); decode speed without it will be lower than the official pack's default.
- Quality: see above. IQ1_S and Q2_0 layers are the likeliest weak points.
- The pack's `gguf` section differs from the official one by 624 MB beyond the two embedding tables; the dense estimate range reflects that.
## Needs the user's yes
- A GPU window: stopping and restarting `qwen27b.service` and holding `/run/arcane-gpu/5090.lock`.
- Gates for the quality comparison (`quality.md`) and the 1M-context request.
- A loader for the WhiskyAKM pure-NVFP4 GGUF, if that option is wanted.

## GPU result, 2026-11-28 (`results/2026-11-28-ultra/`)
Build `basalt-iq` / `-tests`. Parity: `inkling2_experts_iq_parity`, `inkling2_experts_parity`, `inkling2_kernels_parity`, `inkling2_kv_nvfp4_parity` all exit 0.

Capacity at `--max-context 1048576`, IQ3_S pack: 28.37 GiB free at start, experts 8.88 GiB and dense 1.14 GiB on the GPU, KV pool 16,842 MiB, **1,048,576 positions with fp8 and with nvfp4 KV, all experts resident**. The pool reports the requested maximum for both, so the true ceiling is higher (about 1.07M fp8 and about 1.5M nvfp4 by the measured pool densities; estimate). No 1M request was run.

| | official pack, nvfp4 KV | IQ3_S pack, nvfp4 KV |
|---|---:|---:|
| conv / struct / prose tok/s | 306 / 744 / 267 | 180 / 176 / 182 |
| draft acceptance | 54.7 / 85.1 / 43.4% | none (no drafter in the pack) |
| prefill 16K / 64K / 128K tok/s | 20,469 / 16,305 / 11,508 | 12,876 / 11,054 / 8,664 |
| wikitext KLD mean vs BF16 base | 0.00665 | **0.04237** |
| top-1 agreement | 96.43% | **91.45%** |
| PPL | 7.0803 | 7.2849 (+3.1% vs base 7.0633) |

Reading: IQ3_S reaches 1M with all experts on the card, but its KLD is 6.4x the native pack's and top-1 drops 5 pp. Our measured divergence is much larger than ISTA's published 99.2% benchmark retention suggests; the two measure different things, and this one measures the distribution change directly. Decode is slower mainly because the pack has no DSpark drafter (plain decode) and prefill is slower from the IQ dequant path. Not a default profile. If used at all, only for massive-context jobs, after the long-context quality suite and with a drafter added.
