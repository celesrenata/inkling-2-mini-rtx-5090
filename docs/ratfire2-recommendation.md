# Operation RATFIRE II: frontier and production recommendation (2026-11-30)

> **Outcome:** the A-f6 / int8-drafter recommendation was deployed. This document remains the evidence and decision record; for the current operational state see [`status-2026-11-30-ratfire2.md`](status-2026-11-30-ratfire2.md).

Evidence: `docs/ratfire2-00` to `ratfire2-12`, results under `results/ratfire2/`. All numbers are measurements on esnixi's RTX 5090 unless marked as an estimate. The opening production row describes the pre-deployment baseline; the deployed configuration is the A-f6 candidate described below.

## 1. Measured frontier
Throughput: aggregate tok/s on the fixed greedy fixtures (1x coding / 1x struct / 4x coding / 4x struct, 16 Ki). Positions: the engine's own KV pool readout with 4 slots, all full. Quality: wikitext KLD vs the BF16 base; qualification code edit (seeds 2000-2002, n=90); qualification tool call (seed 2000, n=145).

| profile | weights | drafter KV | positions (4 slots) | agg tok/s | KLD | code edit | tool call | status |
|---|---|---|---|---|---|---|---|---|
| **production** | native | fp16 | 655,360 (163,840) config; pool holds 773k at 1 slot | 332 / 313 / 579 / 642 | 0.0066 | 90/90 | 86.2% | running |
| **NDKV** | native | int8 (0042) | **825,752 (206,438)** | 333 / 322 / 578 / 638 | native (target unchanged) | answers byte-identical to production (30/30, seed 2000) | native | ready |
| **A-f6 + int8 dKV** | layers 20-23 MXFP8 -> NVFP4 (f6) | int8 | **983,040 (245,760)** | 350 / 342 / 606 / 677 | 0.0083 | 89/90 | 86.2% | candidate |
| A-mse + int8 dKV (A1M) | layers 20-23 NVFP4 (mse) | int8 | 983,040 | 348 / 327 / 588 / 644 | 0.0082 | 27/30 (seed 2000) | 87.6% | superseded by A-f6 |
| H1 / H2 / H3 | NVFP4 + some ISTA IQ layers | fp16 | pool +0-1.2 GiB over A | 350-292 / ... / 603-506 | 0.0098-0.0141 | not run | not run | rejected: slower and worse than A |
| G1 / G2 (full ISTA IQ3_S + native DSpark) | IQ | fp16 | about 1.08M (estimate) | 252-284 / ... / 559-578 | 0.0406-0.0417 | not run | not run | rejected |

Run-to-run noise on the throughput cells is about +-5%; A-f6's higher numbers are within it except perhaps 4x struct.

## 2. What was learned
1. **The native DSpark drafter transfers to compressed targets** (acceptance 0.62-0.69 on every pack vs native 0.65). Acceptance never limited a candidate; drafter adaptation and training are not justified by this evidence.
2. **GSQ-RCO IQ3_S is not a good fit for this engine and workload.** Its KLD is 6x native whatever the dense weights, and its IQ kernels run at 24-35% of DRAM peak with 6-10x native's instructions per byte (Nsight Compute), so the third fewer bytes per token turn into -9% decode and -36% prefill. The kernel ceiling even if fixed is about 20-30% of expert time. Per-layer sensitivity shows the damage is in the low-bit layers (IQ1_S 0-2, IQ2_XXS 3/18/19, IQ2_XS 12/14); IQ3-class core layers are nearly free, but mixing them in still costs speed with the current kernels.
3. **The cheapest bytes are the four MXFP8 expert layers.** Requantizing them to NVFP4 from their own MXFP8 values frees 1.78 GiB, runs on the existing NVFP4 kernels at equal or better speed, and costs KLD +0.0017. The scale rule matters for code edits: f6 (Four Over Six) 89/90 vs mse 27/30 on the shared seed.
4. **The drafter's KV cache was the cheapest capacity of all.** Patch 0042 (7 lines) lets the existing int8 drafter cache run under NVFP4 main KV: 4 KiB -> 2.5 KiB a position, target output unchanged by construction and in every check (29/30, 28/30, 10/10 fixture replies identical; code-edit answers 30/30 identical; checkpoint parity identical).
5. **Four slots spend about 816 MiB of the pool on their own rings**, and the engine caps context at 1,048,576. The 1M-position four-slot target is not reached by any measured profile; A-f6 reaches 983,040 (94%).
6. Production today is configuration-limited, not memory-limited: its own pool holds 773k positions at one slot.

## 3. Recommendation
**Step 1 (low risk, recommended now): adopt NDKV at 4 x 204,800.** Same native pack, engine `basalt-ratfire-dkv` (= production engine + 0042), `BASALT_DSPARK_KV=int8`, `--max-context 204800` (all-full guarantee 206,438). +25% context per slot (819,200 positions vs 655,360) with the target model untouched, no measured speed change, and identical outputs. The only new code is 0042.

**Step 2 (needs a decision): A-f6 for the 4 x 240 Ki profile.** 983,040 positions guaranteed (4 x 245,760), all experts resident, equal speed, code edit 89/90 and tool call equal to native. It is a different target model (KLD 0.0083 vs 0.0066, about half of code-edit answers differ in text while passing). Before it replaces native for all traffic it should have: needle/crossfile on A-f6 (run only on A-mse: within 1.3 pp), a run with all four slots near 245k at once, and a period of real Menagerie traffic. A reasonable middle path is to keep NDKV as the default and serve A-f6 only when a session needs more than 206k.

Not recommended: any IQ/GSQ-RCO profile; further IQ kernel work for speed; tree verification and drafter training (acceptance is not the bottleneck; not investigated beyond that, see section 6).

## 4. Deployment (prepared, not applied; needs an authorized window)
Declarative (persistent), host configuration:
```nix
services.inkling2-rtx = {
  profile = "nvfp4f6-4x200k-dkv";                      # step 1;  "nvfp4f6-4x240k-af6" + the A-f6 modelPath for step 2
  ratfire = { enable = true; enginePackage = inkling.packages.x86_64-linux.basalt-ratfire-dkv; };
  # modelPath unchanged for step 1; step 2: /var/lib/vllm/models/ratfire2-A-f6-allnvfp4-dspark.basalt (sha256 1edb0b9a...f050e9)
};
```
The module asserts that the -dkv/-af6 profiles run on an engine carrying 0042; `nix build .#checks.x86_64-linux.module-eval` passes with the RATFIRE options and the new profile. The host flake still points at `/home/celes/inkling-repo-p2` and must be repointed to a reviewed revision of this repository first.
Runtime trial (non-persistent, reversible): the same drop-in mechanism the experiments used (`tools/ratfire2/gpu-experiment.sh begin/swap/restore` with `tools/ratfire2/exp/ndkv.env`, MAX_CONTEXT 204800).
Rollback: remove the experiment drop-in and restart (the lifecycle script does this and verifies engine and model paths against the recorded identity), or set the previous profile and `ratfire.enginePackage` in the host configuration.

## 5. Engineering targets, honestly
| target | result |
|---|---|
| 400-500+ tok/s single-stream coding | decode phase 395-433 tok/s on the engine's done lines; aggregate 1x coding 332-350 including prefill. Not reached end to end. |
| 750+ structured | 4x struct 638-677 aggregate. Not reached. |
| 1,000+ aggregate committed | not reached (best 677 on these fixtures). |
| 1,048,576 shared positions with DSpark | one slot yes (A-mse/A-f6 + int8 dKV); four slots 983,040 (A-f6), 825,752 (NDKV, native). |
| four 262,144 sessions | 4 x 245,760 guaranteed (A-f6); 262,144 for one slot while others are smaller. |
| fully GPU-resident experts | yes for every profile. |
| energy per task | not measured in this phase. |

## 6. Not done
Tree verification cost model; Draft Kit comparison; adaptive prefill quantum; energy per task; FP8 (as opposed to int8) drafter KV; a calibration-aware MXFP8 -> NVFP4 conversion; per-layer NVFP4 sensitivity of 20-23; Menagerie productive-task evaluation; the formal three-seed qualification of the full suite (still not run and not claimed). IQ kernel repacking was profiled but not attempted, deliberately.

## 7. Time accounting (this phase)
Production replaced or stopped for 9,743 s (162 min) in 21 bounded windows: 51 min with the service stopped (KLD, sensitivity sweep, Nsight, pool probes), 111 min serving an experimental configuration on the production port. Self-inflicted waste: about 4.5 min (an aborted first window from a script bug, 2 x 6 s stray restores, 82 s + 18 s from a dropped pack copy). Native reference runs (quality, qualification, baselines) used live production with no downtime. No start-limit trip, no failed restore, no unrelated process signalled.

## 8. Artifacts and publication
Local commits on `main`, not pushed. New: patches 0042 and `patches-ratfire-iq/0301-0302`; flake attrs `basalt-ratfire-dkv`, `basalt-ratfire-iq(-tests)`; tools in `tools/ratfire2/`; packs on esnixi (`/var/lib/vllm/models/ratfire2-*`, `~/inkling-models/ratfire2/`) with manifests in `results/ratfire2/manifests/`. The packs are derived from Apache-2.0 sources (official checkpoint, ISTA GSQ-RCO); the IQ kernel patches carry llama.cpp-derived code (MIT). Results contain generated text from synthetic fixtures only (no production traffic). Publication still needs the review the brief asks for.
