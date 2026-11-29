# KV format sweep: engine modes and GPU run plan for the top candidates
**No engine change was made in this task and nothing in this plan has run on a GPU.** The task produced an offline CPU sweep (`kv-format-sweep.md`, `results/2026-11-28-kv-sweep/`). Every number below that is not a quoted pass condition is a **hypothesis** until measured. The offline proxy cannot show propagation through attention-residual mixing or the 3x core loop, nor final-model KLD (`kv-format-sweep.md` section 9); this plan is how those are measured.

**Nothing is run unless the orchestrator opens the GPU window.** This plan never stops, starts or restarts `qwen27b.service`. The orchestrator owns the GPU; every GPU command runs under `flock --exclusive --nonblock $LOCK`, which fails at once if the lock is held. Results go to `results/YYYY-MM-DD-kv-<mode>/`, with the exit code appended to each log.

## 0. Candidates and what each needs in the engine
Ranking and numbers: `kv-format-sweep.md` section 1 (proxy medians, shipped bytes/position over 8 visits x 8 kv heads; legacy 10,240).

| order | candidate | proposed `--kv` mode | engine pieces that must exist |
|---|---|---|---|
| A | #3 `i5s16e/i4s16e|r128` (int5 K per 16 with E4M3 scale, int4 V) | `--kv i5i4` | Writer for K int5 row (88 B: 80 B codes + 8 B scales, in the 80 B pad plus 8 B) and V int4 row (72 B); row stride change from 80 B to 88 B / 72 B (K and V pools differ); reader unpack for 5-bit and 4-bit rows; K rotated with the existing 128-point WHT and Q rotated at logits time (existing r128 path); capacity and `KV pool` accounting. Smallest change from today's code; baseline for every other candidate |
| B | #2 `lm5/i4s16e|r128` (Lloyd-Max K) | `--kv lm5i4` | Everything in A, plus a per-visit 32-entry fp16 codebook (fitted offline from a calibration prompt or from the prefill), stored in constant or shared memory, and a nearest-level writer. Do A first; B is A plus a table |
| C | #1 `g128b5a/i4s16e|r0` (KIVI per-channel groups) | `--kv kivi128` | K stored unrotated (`r0`, Q unrotated); per-group per-channel scale and offset store (128 x 2 x fp16 per group per kv head); fp16 open-group buffer (128 positions x 256 B per kv head per visit, 2 MiB total) and a group-seal kernel on every 128th position; reader that picks the open buffer or the quantized store per key (`j >= (p // 128) * 128` is open); partial groups in prefill chunks and speculative verify windows; rollback of the open group on rejected speculation. Largest engine change; best proxy KL |
| D | #4 `mse+ctr/mse|r0` | `--kv nvfp4ctr` | Existing NVFP4 rows and the `mse` writer; per-visit per-head per-channel mean (2 KiB per visit) known before keys are written (frozen after prompt prefill, or calibrated offline); reader adds `q.mu` to every logit of the head (sink-correct, `kv-format-sweep.md` section 4) and unrotated Q. Reuses today's NVFP4 reader |
| E | #5 `mse+qw+gainq@cal-even/mse|r0` | `--kv nvfp4gq` | Existing NVFP4 rows; 2 B per-row fp16 gain in the pad; query-weighted scale search with per-visit weights [8, 128] calibrated offline; reader multiplies each key's logit by its gain. Calibration set must come from several prompts (the sweep used one) |

Ordering: A, then B and D (small deltas on A or on today's reader), then C (largest change), then E. Stop building a later step when an earlier one fails the gates of section 3 at the same bytes (a candidate that loses to the earlier one does not need the later one).

## 1. Builds and fixtures (CPU, no GPU)
For each mode, in this order, before any GPU time:
1. Offline-parity fixture. Run the kernels or writer on the host CPU build on a few thousand rows exported from `tools/nvfp4-accuracy` (`kv_sweep_quant.parse_format(name)` -> `quant_k`, `quant_v`) and compare. Pass: dequantized rows equal to the tool's output within fp16 rounding (the same style as `inkling2_kv_nvfp4_parity` in `kv-k8v4-run-plan.md`, section 2). A failure here is a finding about the engine or the tool, not a gate to loosen.
2. Byte accounting: the `KV pool` line of the engine log must report the capacity predicted by the shipped bytes in the report (nvfp4 747,110 positions in a 10,248 MiB pool, **verified** in `kv-precision.md`; any mode at 10,240 B/pos should match it within the fixed bytes).
3. `ctest -L cpu` for the build.

## 2. GPU steps per mode (one mode at a time, under the lock)
Each step has a pass condition written before the run. Variables as in `kv-k8v4-run-plan.md` section 0 (`$PACK`, `$BASE`, `$LOCK`, `$OUT`).

1. **Reader parity on GPU** against the CPU fixture: kernel output vs offline output on the same rows. Pass: exit 0, `finite=1`, max_abs and max_rel within the tolerances recorded for the mode in the fixture step (proposed `max_abs < 0.002`, `max_rel < 0.05` as for k8v4, not measured).
2. **Wikitext KLD**: `flock ... basalt-bench --model $PACK --quality 100 --kld-base $BASE -- --kv <mode>`. Compare with fp8 (KLD 0.00431, top-1 97.05%) and nvfp4 (0.00665, 96.43%), **verified** in `kv-precision.md`. Pass for the step: run completes with finite KLD and KLD <= 0.00665 (not worse than shipped NVFP4). The offline proxy predicts a gain (KL ratio vs legacy 0.065x to 0.48x on keys only); wikitext at short context may show less.
3. **Teacher-forced KLD at 32K, 128K, 256K** against fp8: command shape of `nvfp4-accuracy-run-plan.md` section 4 (`run --profile full --tests kld --context 32K,128K,256K ... --max-context $MAXCTX`, `MAXCTX=267264`, same value for all runs compared). Reference values (**verified**, `results/2026-11-27-quality-full/compare/compare.md`): nvfp4 against fp8 KLD 0.00636 / 0.00862 / 0.00509 / 0.01002 and top-1 0.9883 / 0.9844 / 0.9873 / 0.9886 at 32K / 64K / 128K / 256K. k8v4 numbers in `results/2026-11-28-k8v4/`. Pass gates already used: **KLD <= 0.0100 at every context up to 256K and top-1 >= 95%**. This step decides whether the proxy ordering holds at long context (tau 1.139 at 32K versus about 1.35 at 256K is not in the proxy).
4. **Task suite** (the suite and comparison logs used for k8v4, `results/2026-11-28-k8v4/cmp-k8v4.log`): pass gate **composite lower bound >= -5 pp** against fp8, plus the per-gate G1 to G4 reading used for k8v4. Treat failure to establish non-inferiority and demonstrated degradation as different outcomes (report both lower bounds).
5. **Capacity**: `--max-context 1048576`, read the `KV pool` line; compare with nvfp4 (747,110) and fp8 (524,288).
6. **Decode cost per verify window** at 32,768 / 131,072 / 262,144 as in `kv-precision.md` ("Decode cost per verify window"), at least three runs per cell, against fp8 (9.50 / 9.59 / 13.87 ms) and nvfp4 (9.56 / 9.54 / 14.39 ms) (**verified** single runs). Particular watch items from `kv-format-sweep.md` section 8: 88 B rows lose the 16-byte vector load; the Lloyd-Max table lookup (B); group-boundary logic and the seal kernel (C).
7. **Speculative decode end to end** with batch windows and CUDA graph replay (as k8v4-run-plan section 7), mandatory for C (open group and rollback).

## 3. Decision rules
* A mode moves to the next stage only if it passes the previous stage's condition and its KLD at 256K is <= 0.0100.
* The proxy ranking is a pre-filter. If the long-context KLD ordering disagrees with the proxy ordering, the GPU result wins and the proxy limit (`kv-format-sweep.md` section 9) is recorded as the reason, not tuned away.
* Calibrated candidates (B, E) are evaluated on prompts not used for calibration. In-sample numbers are not reported as results.
* Recent-key mirror (not a candidate here, measured at 10,240 B + ring): `mse/mse|r128+rec1024f8kv` gave rel 3.407e-02 and KL 1.376e-02 offline with 64 B/pos at 256K. It can be combined with any mode after steps 1 to 3 pass; its engine pieces are a fp8 ring of the last N positions and a two-store read per key.

## After the window
Copy `$OUT` to `results/YYYY-MM-DD-kv-<mode>/`, add a README with commands and store paths, update `kv-format-sweep.md` with the GPU numbers next to the proxy numbers, and leave `qwen27b.service` as found.
