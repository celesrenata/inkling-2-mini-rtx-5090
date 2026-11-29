# Project Inkling: full status brief for an outside decision-maker (2026-11-29)

Self-contained. Repository: https://github.com/celesrenata/inkling-2-mini-rtx-5090 (main). Every number is measured on our hardware unless marked **estimate**. Raw evidence is under `results/<date>-<topic>/`; the docs named in brackets hold detail.

## 1. Goal and constraints
- Replace the deployed Qwen3.8-27B coding model (OmniRoute and Menagerie coding agents) with Thinking Machines' **Inkling 2 Mini** on **one RTX 5090** (SM120, 32 GB). Priorities in order: coding correctness, useful long context, large KV pool, agentic throughput, concurrency, single-stream speed, reliability, energy.
- The project brief targets a validated 1,048,576-token context, KV pool at least Qwen's, coding non-inferior to Qwen, 8+ concurrent agents, correct speculative decoding, zero uncontrolled OOMs. Stretch: 400+ tok/s code, 750+ structured, 1M shared KV positions.
- Rules we keep: never fabricate measurements; preserve trained precision (Inkling's experts are trained natively in NVFP4 for layers 0-19 and MXFP8 for 20-23); no silent context reduction; production Qwen keeps running except in agreed GPU windows.

## 2. Hardware and environment (measured)
- Host `esnixi`, NixOS, kernel 7.3.3, driver 620.70.06. RTX 5090 32,607 MiB, power limit 575 W, SM clock about 2.84-2.87 GHz under load, 56-68 C. PCIe link reads Gen1 x16 at idle (Gen4 max; under-load link not measured: NVML unavailable inside the bench process).
- Ryzen 9 3900X (12C/24T, AVX2, no AVX-512), 125 GiB RAM (host RAM read 48.6 GB/s by `basalt-bench --hardware`). Two separate 3.6 TB NVMe (striping not verified).
- Production: `qwen27b.service` (mkyt qwen3-27b-5090 engine rev 0594e77c, KV nvfp4, DFlash2, MAX_SEQS 4, 262K) holds about 29-30 GiB and the GPU lease `/run/arcane-gpu/5090.lock`. Every GPU experiment below ran in a window with it stopped and was followed by a readiness check after restart.
- Build: Nix flake in this repo, built on the host only (`--builders ""`, low priority). The Mac is aarch64 and cannot build the CUDA flake.

## 3. Engine choice and what exists
- **Backend: Basalt** (github.com/jesdga95/basalt, pinned 6035661e, MIT) plus our patch series. Basalt already implements Inkling 2 Mini on SM120 (48 layer visits, DSpark drafter, elastic expert placement, native context). We did not build a standalone engine. Architecture decision AD-1 (pin+patches vs fork vs standalone) is formally still open for the user; in practice we run pin+patches.
- Model contract verified from the HF config and Basalt code (`docs/model-contract.md`): hidden 2304; 24 physical layers = 6 prelude + 12 core run 3x + 6 coda = 48 visits; **8 full-attention visits, 40 sliding-window (1024)**; 24 Q heads, 8 KV heads, head dim 128; 128 experts top-8 (ff 1152); short conv taps 4; context 1,048,576; **no RoPE** in the main model (relative bias, learned per-head sinks, attention-residual mixing, loop controllers); query/relative-bias scaled by `tau(p) = 1 + 0.1 ln(max((p+1)/8192, 1))`. DSpark drafter keeps its own KV in fp16.
- Pack: `Inkling-2-Mini-NVFP4-MX8.basalt` (19.6 GB, sha256 28ec7072...; experts 14.6 GiB + dense 1.14 GiB resident, embedding on host).
- Patch series (all selectable at run time, defaults unchanged unless stated):
  - `patches/0001-0002` Basalt PR #702 NVFP4 KV; `0003-0009` NVFP4 decode readers (A..D3, experimental X1); `0010` K/V/Q dump; `0011-0012` NVFP4 writer variants + a bug fix; `0013-0015` **k8v4** KV; `0016-0022` **kivi5 / kivi5i4 / k5v4** KV.
  - `patches-prefill/0201` FP8 block-scaled prompt attention (`BASALT_PROMPT_ATTN=fp8`).
  - `patches-fuse/0201-0203` decode glue fusion (rejected); `patches-expert/0201-0202` expert-tile tuning (rejected).
  - `patches-ultra/0101-0104` + `patches-iq/0201-0202`: load and decode ISTA-DASLab GSQ-RCO IQ3_S GGUF experts.
- Tooling: `tools/inkling2-quality` (long-context task harness, exact full-vocabulary KLD, same-engine reference matrix, power simulation), `tools/nvfp4-accuracy` (offline CPU format evaluator on a real K/V/Q dump).

## 4. Baseline performance (pinned Basalt, 2026-11-27, fp8 KV, DSpark on, single runs)
| conv tok/s | struct | prose | prefill 16K | 64K | 128K |
|---:|---:|---:|---:|---:|---:|
| 356 | 730 | 278 | 21,270 | 17,097 | 12,074 |
fp16 and int8 KV were within noise at short context. Draft acceptance: conv 63%, struct 88%, prose 44%.

## 5. Where time goes (nsys/ncu, `docs/profile.md`)
- **Decode window at 32K** (8 verify rows, 9.43 ms): routed experts about 5.3 ms (56%), per-visit glue kernels about 2.5 ms, dense Q8 projections 1.7 ms, attention reads 1.1 ms. Expert kernels run at 63-66% of DRAM peak, SM about 14% (memory-bound, W4A16 by design).
- **262K window** about 12 ms; full-attention decode about 2.8 ms after our reader d1.
- **Prefill at 262K**: 34.5 s, of which prompt attention 23 s (66%), running f16 MMA at about 147 TFLOPS.

## 6. Speed work and outcomes
| Work | Result | Status |
|---|---|---|
| NVFP4 decode reader d1 (bit-exact) | full-attention kernel at 262K 713 -> 341 us (-51%), 49% faster than fp8's; window 14.58 -> 11.60 ms at 262K, 18.9 -> 13.3 ms at 524K | **adopted for NVFP4** |
| Experimental x1 (FP4 QK on mxf4nvf4) | 234 us, but about 5% kernel error | experimental only |
| FP8 block-scaled prompt attention | kernel 2.1x at every depth; 262K prompt 34.5 -> 23.1 s (-33%); prefill 128K 11.5K -> 15.1K tok/s | quality: see section 8 |
| Expert decode tuning (5 variants) | none faster; 16-byte-piece variants 40-50% slower; one variant traps on sm_120 | rejected |
| Decode glue fusion (combine v2, controller fusion, combine-in-attention) | bit-exact; no gain; one mode 20% slower. Under CUDA graphs + PDL, launches are not the cost | rejected, line closed |
| W4A4 decode experts | not built: decode is memory-bound (estimate 0-5%) | not pursued |
| L2 persisting, 2:4 sparsity, 2-bit experts | ruled out by arithmetic (reuse distance, no sparse checkpoint) | not pursued |
Observation: with NVFP4 KV, short-context conv decode is about 304-307 tok/s vs 356 with fp8 on the older baseline binary, from lower draft acceptance (55% vs 63%). An investigation found the drafter KV is fp16 in both, and the acceptance spread across fp16/fp8/int8 KV on one build is wider than the gap; treated as sampling noise, not established (no controlled multi-seed run yet).

## 7. KV formats: accuracy, capacity, speed
All on the official pack. "Positions" = KV pool at `--max-context 1048576` with all experts resident (about 27.8-28.4 GiB free at start).

| Format | Bytes/position (8 full visits) | Positions | Wikitext KLD (100x512 vs dequantized-BF16 base) | Exact KL(fp16 KV || format), 32K / 64K / 128K / 256K | Full-attention kernel 262K, 8 rows |
|---|---:|---:|---:|---|---:|
| fp16 | 32 KiB | 288,768 | not run | 0 (reference) | 962-969 us |
| fp8 | 16 KiB | 524,288 | 0.00431 | 0.0064 / 0.0058 / 0.0053 / 0.0059 | 652-685 us |
| k8v4 (fp8 K, NVFP4 V) | 13 KiB | 616,038 | 0.00505 | 0.0056 / 0.0054 / 0.0052 / 0.0062 | 568-585 us |
| **kivi5** (K 5-bit per-channel asym, 128-token sealed groups; V NVFP4 f6) | about 10.25 KiB + open buffers | 703,480 | **0.00485** | **pending (running)** | 384-416 us |
| kivi5i4 (same K, V int4) | about 9.75 KiB | 728,056 | 0.00512 | not run | 378-382 us |
| k5v4 (K int5 per 16 ch, V NVFP4) | about 10.25 KiB | 691,404 | 0.00514 | not run | 390-408 us |
| NVFP4, writer f6 | 10 KiB | 747,110 | 0.00643 | 0.0069 / 0.0078 / 0.0060 / 0.0080 | 338-339 us (d1) |
| NVFP4 shipped | 10 KiB | 747,110 | 0.00665 | 0.0077 / 0.0089 / 0.0071 / 0.0073 | same |

Key findings:
1. **FP8 KV is not near-lossless**: KL(fp16 || fp8) is about the same size as KL(fp8 || NVFP4). The earlier "NVFP4 vs FP8 gap" was two errors of similar size. fp16 vs fp16 rerun is exactly 0 at every depth (deterministic engine). The old top-256 KLD estimator agrees with exact KL within about 2%.
2. **Keys carry the logit error.** Offline on a real 32K coding dump: k8v4 has exactly fp8's attention-logit KL; all of NVFP4's logit error comes from K. NVFP4 K NMSE is 13x fp8's. FP16 block scales gain 1%, scale search 10-23%, V rotation nothing.
3. **Per-channel keys work** because there is no RoPE: kivi5's K reaches attention-logit KL 0.0025 offline (fp8 0.0026, NVFP4 0.038) under NVFP4's byte budget. It needed new layout code (sealed groups, an fp16 open buffer, checkpoint changes); a prompt-path bug (ring overwritten before prompt attention read it, hit by ordinary multi-chunk prompts) was found by GPU parity and fixed (patch 0022); parity now passes everywhere.
4. A writer bug (prompt path ignoring the writer mode while Q was rotated by it) made no-rotation modes look 30x worse; fixed (0012). With the fix, K rotation is a minor knob.
5. Offline sweep of NVFP4-compatible tweaks inside the 10 KiB row: centering 0.43x the logit error of shipped NVFP4, query-weighted scale + per-row gain 0.48x, recent-key fp8 mirror helps; none approaches kivi5. Per-channel smoothing or a scale+offset around NVFP4 codes (fits the 8 pad bytes) is **not yet tested**.
6. NVFP4 values are fine; kivi5 already uses NVFP4 V.

## 8. Task-level quality (`docs/quality.md`)
Harness: paired, greedy, no LLM judge; needle retrieval with distractors, cross-file questions, contradiction detection, tool calls (v2: semantic argument checks), code edits scored by unit tests, instruction retention, teacher-forced KLD at 32K-256K. Gates, pre-registered and confirmed by the user: G1 composite one-sided 95% lower bound >= -5 pp; G2 per test >= -10 pp; G3 contradiction recall/false positives; G4 teacher-forced KLD <= 0.0100, top-1 >= 95%, growth <= 2x. Cluster bootstrap over prompts.

| Run (profile) | Verdict | G1 | What failed |
|---|---|---|---|
| NVFP4 shipped vs fp8 (full, 404 items) | FAIL | -1.49 pp, bound -7.83 | width; G4 at 256K by 0.00002 |
| NVFP4 f6 vs fp8 (full) | FAIL | -0.74, bound -5.54 | width |
| k8v4 vs fp8 (full) | FAIL | -0.25, bound -4.96 (pass) | needle on width |
| **NVFP4 f6 vs fp8 (full2, 339 items, caps raised)** | **PASS** | -1.47, bound -4.28 | none (crossfile -5 pp, bound exactly -10) |
| k8v4 vs fp8 (full2) | FAIL | -2.06, bound -5.31 | toolcall -8.3 pp (6 worse / 1 better, p 0.06) |
| FP8 prompt attention vs f16 (full2, nvfp4 KV) | FAIL | +0.29, bound -2.39 | toolcall -5 pp (7 worse / 4 better) |
- In `full`, 63 of 68 discordant needle items involved a reply hitting the token cap; `full2` raised caps and truncation fell to 0-6 replies.
- Toolcall v2 (60 items) is the weakest, noisiest test: fp8 itself scores 85%. A failure analysis found **all 66 failing replies across six runs are genuine model errors** (not scorer strictness). It ranks formats opposite to their logit accuracy, so it is noisy on 60 items; a 150-prompt version (`full3`, 429 gated items) is running now.
- Contradiction detection, code edits and retention: no loss in any format.

## 9. Ultra-context (ISTA GSQ-RCO IQ3_S experts, `docs/ultra-context.md`)
- Converted and loaded; new GPU decode kernels for IQ/Q2 expert formats (bit-exact dequant vs llama.cpp on CPU; GPU parity passes).
- Experts 8.88 GiB instead of 14.6; **1,048,576 KV positions with fp8 or NVFP4 KV and all experts on the GPU** (pool reported at the requested maximum; true ceiling higher, about 1.5M NVFP4, estimate).
- Quality cost large: wikitext KLD 0.0424 (6.4x the native pack), top-1 91.5% (-5 pp). No DSpark drafter in that pack, so decode about 180 tok/s plain. Not a default; at most an opt-in profile for exceptional jobs.

## 10. What has NOT been done (gaps against the project brief)
- **Qwen baseline on our harness**: the deployed Qwen3.8-27B was never benchmarked with our quality suite or speed fixtures. Promotion requires non-inferiority to Qwen, not only to fp8 Inkling.
- No end-to-end Menagerie/agentic task evaluation, SWE-bench-like suites, or tasks-per-GPU-hour.
- **Concurrency**: everything measured at one slot. No 2-32 concurrent-agent tests, no mixed workloads, no admission tests.
- No 512K or 1M real request with quality measurement (one 524K random-token request ran; pool readouts only at 1M).
- Prefix caching, session parking/restore, CPU expert spill, tiered memory, power/energy: not measured.
- DSpark: default settings only; no acceptance-by-context or controlled acceptance study; DFlash2 not evaluated.
- Integration: NixOS module `services.inkling2-rtx` exists, disabled by default, loopback only; flake patch for the host config prepared as a file (`docs/nix-flakes-refactored-integration.patch`), not applied. OmniRoute/Menagerie routes not configured. No soak, fault injection or sanitizer runs.
- Basalt upstream: our patches are not upstreamed; PR #702 is still open upstream.

## 11. Running right now
- GPU window (qwen27b stopped): exact-KLD matrix for kivi5 (fp16 vs kivi5 at 32K-256K, 3 streams) then full2 for kivi5; then automatically `full3` for fp8, kivi5, k8v4, NVFP4 f6, an fp8 rerun, and FP8 vs f16 prompt attention (about 10 h total).

## 12. Candidate profiles (draft, pending section 11 results and the Qwen comparison)
| Profile | KV | Prompt attention | Capacity | Evidence |
|---|---|---|---|---|
| Accuracy / default coder | fp8 (or k8v4) | f16 | 524K (616K) | reference |
| Performance / long context | kivi5 if its matrix and full2/full3 confirm, else NVFP4 f6 | FP8 if toolcall holds in full3 | 704K (747K) | kivi5 wikitext KLD 0.00485; NVFP4 f6 passed full2 |
| Massive context | NVFP4 f6 or kivi5i4; IQ3_S pack only for exceptional 1M jobs | FP8 | 747K / 1M+ | IQ3_S quality poor |

## 13. Decisions needed
1. Whether to adopt kivi5 as the long-context default (after pending results), or NVFP4 f6 (already passed full2), or k8v4.
2. Whether FP8 prompt attention (-33% TTFT at 262K) is acceptable given a possible tool-call loss.
3. Whether to try NVFP4 keys with per-channel affine scaling in the 8 pad bytes (keeps the NVFP4 container; offline test first) or stop format work at kivi5.
4. Priority order of the gaps in section 10: Qwen comparison, concurrency, 1M real-request quality, agentic end-to-end tests, integration and deployment.
5. Whether the IQ3_S path is worth keeping given its accuracy cost.
6. AD-1: keep pin+patches, fork Basalt, or upstream the patches.
7. Gate policy: keep the -5/-10 pp margins as they are, and whether to add the proposed truncation-rate gate (+2 pp).

## 14. Pointers
`docs/kv-precision.md`, `nvfp4-accuracy.md`, `nvfp4-review-brief.md`, `kv-format-sweep.md`, `kv-k8v4.md`, `kv-kivi.md`, `kld-ground-truth.md`, `quality.md`, `quality-toolcall-v2-analysis.md`, `prefill-attention.md`, `decode-fusion.md`, `expert-decode.md`, `profile.md`, `ultra-context.md`, `benchmarks.md`, `model-contract.md`, `upstream-review.md`, `inheritance-matrix.md`, `architecture-decisions.md`, `integration.md`.
