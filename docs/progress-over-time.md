# Project Inkling — progress over time

Every number below is measured on the host (RTX 5090, esnixi, 575 W cap) unless marked **estimate**. Sources: the dated docs in `docs/`, `results/`, `docs/execution-ledger.md`, and the git history.

A note on the three rows of KV formats (fp8 / kivi5 / NVFP4 f6): fp8 = the conservative reference, kivi5 = the challenger, NVFP4 f6 = the production pick. Numbers from different builds or seeds are not directly comparable.

## 1. When (timeline)

| Date | What happened |
|---|---|
| 2026-11-27 | Phase I0 recon: inheritance matrix, model contract, hardware characterization. Basalt pinned (`6035661e`), flake skeleton, service module skeleton. |
| 2026-11-27 (16:20-17:21) | Baseline parity: fp8 / int8 / fp16 on the 5090; fp8 vs NVFP4 KV (KLD, decode at depth); kernel-alone read bench (fp16/fp8/int8/nvfp4). |
| 2026-11-27 (17:31-19:53) | NVFP4 readers A/B/C (patches 0003-0005): A (exact prmt decode), B (cp.async, 2-stage, **-17%** vs PR #702 reader), C (KH=32 half-chunk ring). ncu: occupancy-limited, never launch-bound. |
| 2026-11-27 (20:11-22:09) | `inkling2-quality` built (corpus, stats, clients, mocks, selftests). CPU-only proofs for reader D. |
| 2026-11-27 (21:17-22:02) | Readers d1/d2/d3 (patches 0006-0008): d1 = quad-softmax kernel in a new sm_120a unit. X1 (experimental FP4 QK). |
| 2026-11-28 (00:26-00:53) | Reader d1 on GPU (**-51%** full-attention kernel at 262K), d1 engine sweep, nsys breakdown. Ultra-context series (PR #750 + #799): IQ3_S pack, estimates only. |
| 2026-11-28 (09:04-10:35) | Writer fix (0012), k8v4 format (0013-0015), NVFP4 writer variants (patch 0011: mse/f6). FP8 prompt attention (patch 0201). |
| 2026-11-28 (11:36) | k8v4 on GPU: G1/G3/G4 pass, 616,038 positions, KLD 0.00505. |
| 2026-11-28 (12:24-12:37) | Decode-fusion (patches-fuse 0201-0203): bit-exact, **no gain**, line closed. Exact full-vocabulary KLD harness. |
| 2026-11-28 (14:37) | NVFP4 format ranking on real dump (keys carry the error; k8v4 = fp8 logits). |
| 2026-11-28 (17:21) | NVFP4 writer GPU result: **f6 passes G4** (256K TF KLD 0.00956 vs 0.01002), rotation essential (r0/r16 broken). |
| 2026-11-28 (18:00-19:00) | Qwen comparison (WS-A): harness `--endpoint` mode, remote tokenizer sizing. |
| 2026-11-29 (00:00-16:22) | Quality: fp8 vs f6 full2 (f6 pass), kivi5 exact KLD matrix (INCONCLUSIVE), kivi5 full2 (FAIL on width). Engine: 0023 (checkpoints under NVFP4), 0024 (clean context-overflow 400), 0025 (prompt quantum: stall 5.9 s → 0.4 s, 4x128K TTFT p50 -31%), 0026 (parking, no gain, stays off), 0027 (thinking-reopen guard), 0028/0029 (prefix-cache observability). |
| 2026-11-29 (19:01-21:12) | Frozen candidate build (0001-0006, 0010-0029, 0201). Real canary task: tests for `iq.runner.only_hashes`, 14 s, 10 requests, 4 tests passing. Menagerie route windows published. |
| 2026-11-29 (21:24-23:00) | **Operation RATFIRE** (Phase III): stride checkpoints (0030): divergent re-read 40,899 → 1,987 tokens; message-boundary checkpoints (0031); slot-keeps-all checkpoints (0032): 4x16Ki reuse 23% → 78%, agg tok/s 397 → 534 (+35%); experts (0037): U=3, gate_up+down 160-163 → 131 µs (-19%); batch spec min/max (0041): tokens/window 2.98 → 3.18. |
| 2026-11-30 (00:00-03:00) | RATFIRE II: layer-sensitivity study (**rejected** IQ3_S); int8 drafter KV path (A-mse + 0042); patch 0042 (`BASALT_DSPARK_KV=int8`: drafter 4 KiB → 2.5 KiB/position, combined 12.5 KiB). A1M's 4-slot pool: 983,040 positions (one slot can reach 262,144). |
| 2026-11-30 (04:30-10:00) | A-mse (A1M) validated: KLD 0.0082 vs 0.0066 (native), 983,040 guaranteed positions (4 x 245,760), no throughput loss. **F6 rule**: A-f6 replaces A-mse on layers 20-23 (scale rule: `f6`, not `mse`). |
| 2026-11-30 (12:28-12:54) | A-f6 deployed to production (runtime drop-in): 4 x 245,760, needle 27/30 vs 28/30 (watch), crossfile equal. Six slots at 262,144 (system-482): 6 x 262,144, 958,416 positions, 16 Ki coding 592 → 684 tok/s (+16%). |
| 2026-11-30 (13:01) | Final: production on esnixi, declarative `system-482`, 156 commits ahead of origin. |

## 2. The wins (measured)

| Change | Measurement | Source |
|---|---|---|
| NVFP4 reader B (0004) | full-attention kernel 590 µs vs 713 µs legacy (-17%), vs 665 µs fp8 reference (-11%) | `docs/kv-precision.md` |
| NVFP4 reader d1 (0006) | full-attention kernel at 262K: **713 → 341 µs (-51%)**, 49% faster than fp8; engine 262K window 14.58 → 11.60 ms (-20%), 524K 18.9 → 13.3 ms (-29%) | `docs/kv-precision.md` |
| FP8 prompt attention (0201) | kernel 2.1x at every depth; **262K prompt 34.5 → 23.1 s (-33%)**; prefill 128K 11.5K → 15.1K tok/s | `docs/prefill-attention.md` |
| 0025 prompt quantum (4096) | prefill stall 5.9 s → 0.4 s; 4x128K TTFT p50 27.7 → 19.0 s (-31%); identical tokens | `docs/execution-ledger.md` |
| 0030 stride checkpoints | divergent re-read 40,899 → 1,987 tokens (128 ms vs 2,063 ms) | `docs/status-2026-11-30-ratfire.md` |
| 0032 slot-keeps-all checkpoints | reuse 23% → 78%; 4x16Ki agg 397 → 534 tok/s (+35%); TTFT p50 0.80 → 0.21 s | `docs/status-2026-11-30-ratfire.md` |
| 0037 expert tile U=3 | gate_up+down 160-163 → 131 µs (-19%); end to end 1x/4x coding +5%, 4x struct +7% (587 → 628 tok/s) | `docs/status-2026-11-30-ratfire.md` |
| 0042 int8 drafter KV | drafter 4 KiB → 2.5 KiB/position; A1M pool: 1,048,576 one-slot / **983,040 four-slot** (4 x 245,760) | `docs/ratfire2-08-capacity-and-drafter-kv.md` |
| A-f6 (all-NVFP4, f6 rule) | layers 20-23 requantized: **1.78 GiB freed**; pool 10,597 → 12,421 MiB; A1M → A-f6: code edits 89/90 over 3 seeds (vs A-mse 27/30 on seed 2000); tool call 86.2% (equal to native); KLD 0.0083 vs 0.0066 (native) | `docs/ratfire2-12-a-f6.md` |
| Six slots at 262,144 | coding 592 → 684 tok/s aggregate (+16%), struct 662 → 769 (+16%), 66/66 ok; worst case 6 x 183k: no errors, ~2.5x latency | `docs/ratfire2-14-six-slots.md` |

## 3. Quality (gates, pre-registered)

Gates: G1 composite, G2 needle/crossfile/contradiction/toolcall/codeedit, G3 (strict), G4 KLD (top-1, growth), T truncation, S/U/A. One-sided 95%, tri-state.

| Stage | Config | Result |
|---|---|---|
| NVFP4 legacy vs fp8 (2026-11-27) | wiki KLD 0.00665 vs 0.00431 (+54%); top-1 96.43% vs 97.05% | `docs/kv-precision.md` |
| Reader d1 on GPU (2026-11-28) | bit-identical; same KLD | `docs/kv-precision.md` |
| k8v4 on GPU (2026-11-28) | **G1 / G3 / G4 pass**; 616,038 positions; KLD 0.00505 | `docs/kv-k8v4.md` |
| f6 writer on GPU (2026-11-28) | G4 pass (256K TF KLD 0.00956 vs 0.01002); G2 FAIL on width (bounds); wiki KLD 0.00643 vs fp8 0.00431 | `docs/nvfp4-accuracy.md` |
| FP8 prompt attention (2026-11-28) | FAIL from G2 codeedit (one reply, out of 24); G1 pass, G2 rest pass, G4 pass (0.00875/0.00829/0.00488/0.00776) | `docs/quality.md` |
| kivi5 full2 (2026-11-29) | FAIL on width (codeedit -3.33 pp, crossfile -5.83 pp, both bound-fail); G1 pass; G4 pass | `docs/execution-ledger.md` |
| NVFP4 f6 vs fp8 full3 (2026-11-29) | **PASS**: G1 -0.24 pp, G2 all pass, G3 pass, G4 pass, T pass, S pass | `docs/execution-ledger.md` |
| P3 targeted screen (2026-11-29) | greedy 11/14, sampling 10/14, 270 tool-call items 85.9% (32K 88.8, 64K 84.8, 128K 75.0); 0 empty length-ended replies | `docs/status-2026-11-29-night.md` |
| A1M (A-mse) (2026-11-30) | code edits 90/90, tool call 86.2% equal (n=145), needle 27/30 | `docs/ratfire2-10-short-qualification.md`, `ratfire2-12-a-f6.md` |
| A-f6 deployed (2026-11-30) | 4 x 228K concurrent ok, crossfile equal, needle 27/30 vs 28/30 (watch); **aggregate 592/662 (4) → 684/769 (6) at 16 Ki**; KLD 0.0083 | `docs/ratfire2-13-af6-deployed.md`, `ratfire2-14-six-slots.md` |

## 4. Honest losses (measured, closed)

| Attempt | Result |
|---|---|
| Expert decode tuning (5 variants) | none faster; 16-byte-piece variants 40-50% slower; one traps on sm_120 → rejected |
| Decode glue fusion (bits 1, 2) | bit-exact, no gain → rejected; bit 4 not applicable to NVFP4 KV |
| Decode combine (mask 2/4/6) | bit-exact, no gain, mask 4 +20% → rejected |
| L2 bulk prefetch of expert rows | -4% alone, worse with U=3 → off |
| U=6 for the 8-entry gate/up | one CTA an SM cancels it → off |
| MXFP8 wide stages (0040) | exact, -4% on MXFP8 layers, under 0.5% overall → off |
| kivi5 (preferred challenger) | KLD matrix INCONCLUSIVE (ratio 1.024); full2 FAIL on width (codeedit, crossfile) → deprioritized |
| kivi5i4 | screen passed; not pursued further |
| IQ3_S hybrids (H1/H2/H3, G1/G2/G3) | every IQ layer costs speed; prefill 18.5k → 11.9k tok/s (G2); **no hybrid beats native or A-f6** → rejected |
| Parking (0026) | no measurable reuse gain (37.7% vs 37.9%), worse tail latency → stays off |
| NVFP4 key study (WS-D) | no variant within 3.8x of kivi5 KL → CLOSE |
| W4A4, L2 persisting, 2:4 sparsity, 2-bit experts | ruled out by arithmetic / not built (decode is memory-bound) |

## 5. Capacity

All positions = KV pool at `--max-context 1048576` with all experts resident (~27.8-28.4 GiB free at start). The A1M/A-f6 figure is the production four-slot guarantee, not the one-slot probe.

| Format | Bytes/position (8 full visits) | Positions (1M requested) | KLD |
|---|---:|---:|---:|
| fp8 | 16 KiB | 524,288 | 0.00431 |
| k8v4 (fp8 K, NVFP4 V) | 13 KiB | 616,038 | 0.00505 |
| kivi5 (5-bit K, f6 V) | 10.25 KiB | ~728,056 (estimate 728,900) | 0.00485 |
| NVFP4 (legacy) | ~14 KiB | 747,110 | 0.00665 |
| NVFP4 f6 | ~14 KiB | 747,110 (same pool) | 0.00643 |
| IQ3_S (ultra-context, estimates) | 8.88 GiB experts | ~1,048,576 target | 0.0424 (6.4x native) |
| A-mse + int8 dKV (0042) | 12.5 KiB combined | 1,048,576 (one slot) / **983,040** (four slots, A1M) | 0.0082 |

Production (4 x 245,760 = 983,040 positions, 11,605 MiB pool); six slots (6 x 262,144 = 1,572,864 configured vs 958,416 available).

## 6. Latency / throughput

| Stage | Metric | Value |
|---|---|---|
| Baseline (1x) | coding | 256 tok/s agg, TTFT p50 0.72 s |
| 4x coding (fresh baseline, RATFIRE) | agg 371 tok/s, TTFT p50 1.12 s |
| 4 slots, 4x128K, pre-0025 | 8/8 ok, TTFT p50 25.9 s, agg 39 tok/s |
| 4 slots, 4x128K, quantum 4096 | TTFT p50 19.0 s (-31%), identical tokens |
| 4x16Ki coding, 0032 checkpoints | 534 tok/s aggregate, reuse 78%, TTFT p50 0.21 s |
| 4x16Ki coding, U=3 | 628 tok/s (+7% over 0032 baseline) |
| Production a.m. (4x163,840) | 4x57K 10.7 s p50; 4x119K 22.8 s p50 |
| A-f6, 4 x 245,760 | 4 x 228K concurrent ok, 16 Ki coding 592/662 (4 concurrent) |
| Six slots, 262,144 | 16 Ki coding 684 tok/s, struct 769 tok/s (+16%); 6/6 ok at 153.6k |

## 7. Deployment state

| Date | What |
|---|---|
| 2026-11-29 | Frozen candidate (0001-0006, 0010-0029, 0201); canary plumbing on OmniRoute (`experimental/inkling`); first Menagerie task (tests on `iq.runner.only_hashes`, 14 s, 10 requests, passing) |
| 2026-11-30 a.m. | RATFIRE: 4 x 163,840 (655,360 configured), checkpoint gap closed (stride/msg/slot_all), U=3, batch spec 1..7 — runtime drop-in, NOT persistent |
| 2026-11-30 p.m. | RATFIRE II: A-f6 (all-NVFP4, f6 rule, int8 drafter KV), 4 x 245,760 → **system-482**, declarative (`nvfp4f6-6x256k-af6`), 1.64x oversubscribed, 156 commits ahead of origin |

## 8. Decode by workload type

These are the `basalt-bench` fixture families: `conv` (conversation), `struct` (structured output), and `prose` (free-form prose). Values are tokens/second. The baseline and KV-format rows are single cold runs unless noted; treat small differences as noise.

| Configuration | Conv | Struct | Prose | Conv acceptance | Source |
|---|---:|---:|---:|---:|---|
| FP8 KV baseline | 356 | 730 | 278 | 63% | `docs/kv-k8v4.md` |
| k8v4 (fp8 K / NVFP4 V) | 330 | 713 | 269 | 60% | `docs/kv-k8v4.md` |
| NVFP4 KV + d1 | 306 | 744 | 267 | 55% | `docs/kv-k8v4.md` |
| kivi5 (provisional) | 304 | 728 | 274 | not recorded | `docs/kv-kivi.md` |
| IQ3_S ultra-context pack | 180 | 176 | 182 | no drafter | `docs/ultra-context.md` |
| Decode-fusion mode 0 | 304 | 752 | 271 | not recorded | `docs/decode-fusion.md` |
| Decode-fusion mask 6 | 283 | 705 | 246 | not recorded | `docs/decode-fusion.md` |

### Workload-type observations

| Workload | What the measurements show |
|---|---|
| Conv / coding-like | Lowest single-stream rate and most draft-sensitive. FP8: 356 tok/s at 63% acceptance; NVFP4+d1: 306 at 55%. A separate d1 run measured 307 tok/s at 56.4% acceptance vs FP8 356 at 63.2%. |
| Struct | Highest single-stream fixture rate. FP8: 730 tok/s; NVFP4+d1: 744 tok/s. In concurrent service tests, the 4-stream structured result was 569 tok/s aggregate before RATFIRE and 642 after checkpoint work. |
| Prose | FP8: 278 tok/s; NVFP4+d1: 267 tok/s. Acceptance was 44% in the early baseline summary. The IQ3_S pack has no drafter, so its 182 tok/s is plain decode and is not an apples-to-apples speculative comparison. |

## 9. Prefill metrics

### Single-request prefill by context length

| Profile / format | 16K tok/s | 64K tok/s | 128K tok/s | 262K result | Source |
|---|---:|---:|---:|---:|---|
| FP8 KV baseline | 21,270 | 17,097 | 12,074 | not in this table | `docs/benchmarks.md` |
| k8v4 | 20,495 | 16,307 | 11,486 | not recorded | `docs/kv-k8v4.md` |
| NVFP4 KV, d1 | 20,469 | 16,305 | 11,508 | 34.50 s / 7,590 tok/s | `docs/profile.md`, `docs/kv-k8v4.md` |
| NVFP4 + FP8 prompt attention | — | — | **15,074** | **23.08 s / 11,360 tok/s** | `docs/prefill-attention.md` |
| IQ3_S ultra-context | 12,876 | 11,054 | 8,664 | not run at 262K | `docs/ultra-context.md` |
| Quality-harness smoke profile | — | — | — | 18,800 tok/s at 32K | `docs/quality.md` |

### Prompt-attention breakdown at 262K

| Component | Time / share |
|---|---:|
| Total prefill, f16 prompt attention | 34.5–34.6 s |
| Full-attention prompt kernel | 23.0 s; ~66% of prompt; 58% of all GPU kernel time |
| FP4/Q8 prefill GEMMs | ~5.9 s |
| Sliding-window prompt attention | 1.40 s; ~4% of prompt; ~94 TFLOPS |
| FP8 prompt attention total | 23.08 s |
| FP8 prompt-attention speedup | 2.08–2.15x per full-attention kernel; end-to-end -33% at 262K |

### Prefill under concurrency

| Profile | Live prompt load | Result |
|---|---:|---|
| 4 × 128K, quantum off | 4 sessions | TTFT p50 25.9 s; 8/8 successful |
| 4 × 128K, quantum 4096 | 4 sessions | TTFT p50 19.0 s (-31% vs the comparable 27.7 s run); decoder gap 5.88 s → 0.41 s; tokens identical |
| 4 × ~157K, A-mse + int8 drafter KV | 629K positions | 47.96 s concurrent prefill; 4/4 successful; 13.1K aggregate tok/s |
| 4 × 132.7K, native + int8 drafter KV | 531K positions | 38.8 s concurrent prefill; 4/4 successful |
| 4 × ~228K, A-f6 production | ~913K positions | 81.3 s concurrent prefill; 4/4 successful |
| 6 × 153.6K, six-slot A-f6 | 922K positions | 70 s prefill; 6/6 successful |
| 6 × 183.4K, overflow | 1.10M wanted | 73.8–92.5 s prefill; 6/6 successful; RAM spill/waiting made completion ~186–218 s vs ~80 s |

## 10. Throughput and draft acceptance over time

| Stage | Coding / conv | Struct | Prose | Acceptance / tokens per window |
|---|---:|---:|---:|---|
| Initial FP8 baseline | 356 | 730 | 278 | conv 63%, struct 88%, prose 44% |
| NVFP4 + d1 baseline | 306 | 744 | 267 | conv ~55% |
| RATFIRE fresh 1 stream | 256 coding | 305 | — | 2.7–3.4 tokens/window; 57–65% |
| RATFIRE fresh 4 streams | 371 coding aggregate | 569 aggregate | — | 2.6–3.9 tokens/window; mostly 55–62% |
| A-mse + int8 drafter KV | 348 / 588 (1x / 4x coding) | 327 / 644 | — | acceptance 0.671 vs native 0.659 |
| A-f6 + int8 drafter KV | 350 / 606 (1x / 4x coding) | 342 / 677 | — | toolcall 86.2%; code edit 89/90 |
| Six-slot A-f6 | 4x coding 592 → 684 (6x) | 4x struct 662 → 769 (6x) | — | 66/66 successful |

### Production-workload draft metrics

| Workload sample | Acceptance | Tokens/window | Decode rate |
|---|---:|---:|---:|
| 399 real coding/tool/retrieval requests, 32–195K prompts | median 78% (p25 73%, p75 81%) | 4.55 | 508 tok/s at 32–64K; 438 tok/s at 64–195K |
| Synthetic word replay | median 45% | 2.0 | ~285 tok/s; not representative of code |
| 4-stream trace: coding | 71% | 3.00 | — |
| 4-stream trace: reasoning | 61% | 2.53 | — |
| 4-stream trace: struct | 69% | 2.81 | — |
| 4-stream trace: tool loop | 59% | 2.33 | — |

## 11. Quality and coding metrics

| Profile | Code edit | Tool call | Needle / crossfile | KLD | Top-1 |
|---|---:|---:|---:|---:|---:|
| Native production | 90/90 | 86.2% | reference | 0.00659 | 96.47% |
| A-mse + int8 dKV | 27/30 on seed 2000; 57/60 pooled | 87.6% | 27/30 needle; crossfile within 1.3 pp (A-mse screen) | 0.00817 | 96.01% |
| A-f6 + int8 dKV | **89/90** over 3 seeds | **86.2%** (n=145) | needle/crossfile not run on A-f6; A-mse proxy was within 1.3 pp | 0.00831 | 96.00% |
| FP8 prompt attention | — | — | — | 0.00875 / 0.00829 / 0.00488 / 0.00776 at 32/64/128/256K | 98.6–99.0% |
| IQ3_S | not run | not run | not run | 0.04237 | 91.45% |

## 12. Prefix reuse, service latency and reliability

| Metric | Result |
|---|---:|
| Qwen workload replay: prompt tokens | 7.30M total; 2.89M cached |
| Basalt replay reuse | 39.6% (Qwen same requests 45.7%); 223/223 successful |
| 2-hour replay without parking | 37.9%; ideal 46.8%; TTFT p50 1.47 s / p95 3.48 s |
| 2-hour replay with parking patch 0026 | 37.7%; TTFT p95 4.16 s; no reuse gain; parking disabled |
| Checkpoint fix 0032 | reuse 23% → 78%; 4x16Ki coding 397 → 534 tok/s; TTFT p50 0.80 → 0.21 s; 12/12 outputs identical |
| 10-request burst at 32K | 20/20 successful; TTFT 4.0 / 7.1 s; 188 tok/s |
| 128K concurrency target | 4/4 sessions successful; 8/8 turns successful |
| First real Menagerie task | 14 s; 10 requests; 4 tests passing; one tool-side editor error recovered |

## 13. Caveats

- Most `basalt-bench` decode rows are single cold runs; no error bars were collected. Treat small differences as noise.
- `agg tok/s` includes different prompt/decode accounting depending on the tool; compare only within the same table and fixture.
- The FP8/NVFP4/k8v4/kivi5 rows use different builds and some are provisional. The kivi5 row was initially provisional because pre-0022 prompt parity failed at a mid-group boundary; it was fixed by patch 0022.
- A-f6's code-edit qualification is strong but not a formal full-suite result; A-f6 needle/crossfile and four-slot-near-full quality were still open in the source docs.
- 1M capacity is not the same as a 1M measured request: the IQ3_S 1M pool readout had no 1M request, and A1M's 1,048,576 number was a one-slot probe; the four-slot guarantee is 983,040.
