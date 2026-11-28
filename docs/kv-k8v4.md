# `--kv k8v4` for Inkling 2 Mini: E4M3 keys, NVFP4 values
**Nothing here has run on a GPU.** Patches 0012 to 0015 were compiled on the host and checked with `ctest -L cpu` only. Tags: **verified** = read from a file in `results/` or from a build log; **estimate** = arithmetic or reasoning, not measured; **hypothesis** = a prediction the GPU window must confirm. GPU steps: `kv-k8v4-run-plan.md`.
## Format
| | Keys (K) | Values (V) |
|---|---|---|
| Element | E4M3, unit scale (no per-row scale), byte-identical to `--kv fp8` keys | E2M1 with E4M3 scale per 16 elements (the `--kv nvfp4` value row) |
| Rotation | none (Q is not rotated either, `AttnPrep::nvfp4` stays false) | none |
| Row per head | 128 B | 80 B (64 B codes + 8 B scales + 8 B zero pad) |
| Writer rule | `BASALT_NVFP4_WRITER` rotation part is ignored | scale part (`legacy`, `f6`, `mse`) applies |
K and V are two separate buffers, so their cells differ in size. Sliding-window rings stay FP8, as under `--kv nvfp4`. The new flag is `k8v4` on `AttnPrep`, `AttnArgs` and `AttnPromptArgs`; `fp8`, `int8` and `nvfp4` are false for it.
| Format | B per head and position | KiB per position (8 full visits) |
|---|---:|---:|
| fp8 | 256 | 16 |
| k8v4 | 208 | 13 (13,312 B) |
| nvfp4 | 160 | 10 |
Source: byte arithmetic of the row sizes above, and `nvfp4-accuracy.md` (16, 13 and 10 KiB). The constants are asserted by the CPU test `inkling2_kv_nvfp4_ref_test` (**verified**: passed in the builds below).
## What the offline evidence says
Source: `results/2026-11-28-nvfp4-writer/offline/report.md`, CPU tool on a 32,768-position dump, 8 full visits, 63 sampled positions. Reference fp16. **Verified** (CPU analysis, one dump, one prompt).
| format | K+V B/pos/head | K NMSE | V NMSE | rel output error (median) | logit KL (median) |
|---|---:|---:|---:|---:|---:|
| fp8 | 256 | 7.034e-04 | 7.029e-04 | 1.825e-02 | 2.647e-03 |
| k8v4 | 208 | 7.034e-04 | 8.697e-03 | 3.559e-02 | 2.647e-03 |
| legacy (nvfp4) | 160 | 9.053e-03 | 8.697e-03 | 6.949e-02 | 3.841e-02 |
- Logit KL of k8v4 equals fp8 (0.00265) against 0.0384 for legacy NVFP4: the keys carry the logit error and k8v4 keeps them at fp8 precision.
- Output error is 0.0356 for k8v4, 0.0183 for fp8, 0.0695 for legacy NVFP4. What remains in k8v4 comes from V.
- Rotating V (`v128`, `v16`) gave no gain (0.99x of legacy), which is why V is not rotated.
- The offline tool measures one layer's attention output and logits, not model KLD. How offline numbers map to wikitext or teacher-forced KLD is a **hypothesis**: the run plan states the expectation before the run.
The GPU rows of `nvfp4-accuracy.md` for `r0`/`r16` are invalid because of the writer bug below; the `f6`/`mse` rows are not established either.
## Writer rotation bug (patch 0012)
Cause (read from code): `attn_prepare_kernel` in `ops.cu`, the prompt path, called `store_kv_nvfp4` without the writer argument. Patch 0011 had added `int writer = 0` as a default parameter and missed that site. Prompt-path rows (any read longer than 16 tokens) were always written `legacy+r128` while Q was rotated by the selected writer's rotation. With `r0` or `r16` the dot products were scrambled; `f6` and `mse` were ignored for prompt rows. Decode-window rows used the writer correctly.
Fix: pass `a.writer`, remove the default (a missed site now fails to compile; confirmed: with only the default removed, the host build stopped with one error at `ops.cu(315)`), a test override `kv_writer_set_test_override`, and `check_prepare_paths` in the parity binary, which runs `attn_prepare` and `decode_prepare` per mode (built, not run). Default writer bytes are unchanged. Re-run needed: `kv-k8v4-run-plan.md` part 1.
## Capacity (estimates)
- Measured with fp8 and nvfp4 in the 10,248 MiB pool with the official pack (`kv-precision.md`): fp8 524,288 positions, nvfp4 747,110.
- k8v4: about 645K positions (**estimate**: 524,288 x 16 / 13 ratio; `nvfp4-accuracy.md` gives the same figure). `nvfp4-accuracy.md` also gives about 1.33M for the IQ3_S pack's 16,842 MiB pool; that figure was not re-derived here. The engine's `KV pool` line at `--max-context 1048576` is the measurement (run plan part 5).
## Reader (patch 0014)
New kernel `attn_k8v4_kernel<16/32>` in `attn_k8v4.cu`: reader d1 with a 128 B key slot decoded exactly by `__nv_cvt_fp8x2_to_halfraw2` and the 80 B NVFP4 value slot. Same chunk (64), quad softmax and row-sum tree as d1, so key logits use the same decoded operands as the fp8 reader (**design intent, not measured**). Prompt reader: `KvKind::K8v4` in `attn_prompt.cu`.
Resource usage, from `cuobjdump --dump-resource-usage` on `bin/basalt` of the FEAT-003 build (read only, nothing run; **verified** for that build):
| Kernel | Registers | Static shared | Dynamic ring | Total shared |
|---|---:|---:|---:|---:|
| `attn_k8v4_kernel<16>` | 180 | 22,848 B | 26,624 B | 49,472 B |
| `attn_k8v4_kernel<32>` | 199 | 27,264 B | 26,624 B | 53,888 B |
No spills (stack 0, local 0). Prompt kernels (all `KvKind`, including K8v4): 166 to 168 registers, 1,024 B static shared; the dynamic `Smem<K8v4>` is `static_assert`ed at most 227 KiB. The plan's trigger for fallback B (load K straight from global, ring for V only) was a BM32 total above about 50,000 B. BM32 is at 53,888 B, so the trigger is met on paper, but the plan says the GPU result decides, and nothing was changed. Occupancy per SM is not computed here (**estimate** from the plan: one BM32 block per SM).
## Reused from upstream, and why the qwen4exp k8v4 is not
In the pin, `--kv k8v4` exists only for qwen4exp (`src/models/qwen4exp/cli/options.cpp`): INT8 K and rotated Q4_0 V, 816 B per cell, its own kernels. Different format and different kernels, so none of it is reused. Reused: the option name and the principle of unrotated K so scores stay exact. From our series: the E4M3 key store, `store_kv_nvfp4` for V, the d1 reader structure, `nvfp4_decode.cuh`.
## Not composed, not covered
- Prompt FP8 attention (`patches-prefill/0201`): `git apply --check` passes on 0001..0006, 0010..0015 (checked on a fresh clone), but its FP8 prompt path returns false when neither `fp8` nor `nvfp4` is set, so under k8v4 the f16 prompt kernel runs and `BASALT_PROMPT_ATTN` has no effect.
- DSpark: drafter KV stays fp16/int8.
- Sliding-window rings: FP8, unchanged.
- Fused decode kernel: taken only for `int8`; `attention_window` throws if `k8v4 && int8`.
- Decode-fuse2 (`mix_norm`): `mn.kv_k` is null for k8v4 full visits, which switches off the mix-norm L2 read-ahead for them (perf only; speed effect is a **hypothesis**, not measured). The only edit in `prepare_kernel` is the store site (`prep::store_kv_row`).
- Existing issue noticed, not fixed: `session.cpp` `running_state` saves ring checkpoints with `row_bytes()`, which under `--kv nvfp4` is the 80 B NVFP4 row though rings are 128 B FP8 rows. Under k8v4 `row_bytes()` is 128, so rings are right.
## Verification done (host only)
| Check | Result |
|---|---|
| `git am` of 0001..0006, 0010..0015 (12 patches) on a fresh clone of `6035661e` | all applied |
| `basalt-k8v4-tests` build, check phase `ctest -L cpu` | `/nix/store/h5b51nnlmwcqnnh0avqhhgzbahbla5yf-basalt-inkling2-k8v4-tests-0.5.7`: 100% passed, 94 of 94; total test time 76.20 s |
| `basalt-nvfp4kv-writerfix-tests` | `/nix/store/3x4dgvv6fl6linxvp2c0hfkgw9gzawkf-basalt-inkling2-nvfp4kv-writerfix-tests-0.5.7`: 100% passed, 94 of 94; total test time 75.61 s |
Builds ran on the host with `nice -n 19 ionice -c3 nix build --builders "" --max-jobs 1 --cores 4`, about 10 minutes each at that priority. `pool_native_test` (CPU expert pool, untouched by these patches) failed once in the first 0014 run (MISMATCH, 96 experts) and passed on an unmodified second run; cause not investigated, treat as flaky. The parity binary `inkling2_kv_nvfp4_parity` is built and was never run. Gates in it (max_abs < 0.002, max_rel < 0.05, k8v4-vs-fp8 max_rel < 2e-3, graph-capture bit equality) are proposals; the nonzero-output assertion of the graph check is a guess.
## Limits
No GPU result exists for quality, speed, occupancy or capacity. The decode lane map of the K slot was not analysed for shared-memory bank conflicts. The depth-0 k8v4 line of `--bench` reads a ring through the k8v4 reader and is not a production case.
