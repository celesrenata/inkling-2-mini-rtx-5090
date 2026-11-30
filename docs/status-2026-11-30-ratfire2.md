# Project Inkling, Operation RATFIRE II: status for the orchestrating model (2026-11-30 ~13:15 PST)

Supersedes `docs/status-2026-11-30-ratfire.md` for what production runs. Evidence: `docs/ratfire2-00` .. `ratfire2-14`, `docs/ratfire2-recommendation.md`, results under `results/ratfire2/`. Local repo `main` is 156 commits ahead of origin (including this report), not pushed.

## 1. What production runs now
- Host esnixi, `inkling2-rtx.service`, 127.0.0.1:18081 (tunnel 192.168.133.3:18081), model id `inkling-2-mini`. **Declarative**, no runtime drop-in: NixOS system-482 `/nix/store/l9j1isli89zr9mrjmlwl8i8rwryfrwzy-nixos-system-esnixi-26.11.20261121.2786a2a`.
- Pack `/var/lib/vllm/models/ratfire2-A-f6-allnvfp4-dspark.basalt` (sha256 `1edb0b9a...f050e9`): native NVFP4 experts in layers 0-19, layers 20-23 requantized MXFP8 -> NVFP4 with the Four Over Six scale rule, native dense, head, tokenizer and DSpark drafter.
- Engine `basalt-ratfire-dkv` (`5bk2sk44...`) = RATFIRE production engine (`basalt-ratfire-spec`) + patch 0042. `BASALT_DSPARK_KV=int8` (drafter full-attention cache int8, 2.5 KiB a position instead of 4).
- Profile `nvfp4f6-6x256k-af6`: `--kv nvfp4 --parallel 6 --max-context 262144`, writer f6, reader d1, FP8 prompt attention, quantum 4096, prompt cache 24, checkpoint pool 8192 MiB, all RATFIRE environment values (stride 2048, msg 2, slot-all, U=3, batch spec 1..7).
- Engine readout: `KV pool: 11354 MiB, 958416 positions across the 6 slots (159736 a slot when all are full; one slot can reach 262144)`. Slots share the pool; when it runs out a slot waits and idle conversations move to RAM (tested: no errors, about 2.5x latency in the worst case of six concurrent 183k sessions).
- Host flake input `inkling2` = `git+file:///home/celes/sources/celesrenata/inkling-2-mini-rtx-5090?ref=ratfire2&rev=cdee1ae...` (this repo's main, pushed to the host checkout only). Host config edits (`flake.nix`, `flake.lock`, `esnixi/inkling2-engine.nix`, `esnixi/vllm-proxy.nix`) are uncommitted in `nix-flakes-refactored`, which holds other unrelated uncommitted work.
- Rollback: `nixos-rebuild switch --rollback` (system-481: same pack, 4 x 245,760); further back: profile `nvfp4f6-4x160k`, `ratfire = "spec"`, default native `modelFile`. GC roots: `ratfire2-system`, `ratfire2-dkv`, `ratfire-spec-rollback`.

## 2. What changed against RATFIRE I production
| | RATFIRE I (morning) | now |
|---|---|---|
| context | 4 x 163,840 = 655,360 configured | 6 x up to 262,144, 958,416 shared |
| aggregate tok/s, 16 Ki fixtures, 4 concurrent coding / struct | 579 / 642 | 592 / 662 (4 concurrent), 684 / 769 (6 concurrent) |
| wikitext KLD vs BF16 base, top-1 | 0.0066, 96.5% | 0.0083, 96.0% |
| qualification code edit (3 seeds) / tool call (n=145) | 90/90, 86.2% | 89/90, 86.2% |
| persistence | runtime drop-in in /run | NixOS configuration |

## 3. Accomplished in RATFIRE II
- **P0 safety:** bounded GPU windows (`tools/ratfire2/window.sh`, `quality-window.sh`, `gpu-experiment.sh`): preflight before production stops (binary, flags incl. a denylist of flags the engine lists but refuses, model checksum, start-limit headroom), separate experiment drop-in, one verified restore, no pkill, time split into setup/productive/restore. Declarative `ratfire.*` module options and profiles with evaluation checks.
- **DSpark graft:** native drafter grafted onto ISTA GSQ-RCO IQ3_S (byte-identical drafter tensors); found that GSQ-RCO also requantized dense and output head (Q4_K-Q6_K stored as Q8_0/BF16), so a drafter-only graft is a hybrid; built G2 with native dense. IQ loader and kernels rebased onto the RATFIRE engine (`patches-ratfire-iq`).
- **GSQ-RCO verdict: rejected.** Drafter acceptance transfers (0.62-0.69). But KLD is 6x native with or without native dense, and the IQ kernels reach 24-35% of DRAM peak with 6-10x native instructions per byte (Nsight), so fewer bytes give -9% decode and -36% prefill. Per-layer sensitivity sweep and hybrids H1-H3: every IQ layer costs speed; no hybrid beats the all-NVFP4 candidate.
- **All-NVFP4 experts (Candidate A):** MXFP8 layers 20-23 requantized from their own MXFP8 data (`tools/ratfire2/mxfp8_to_nvfp4.py`), 1.78 GiB freed, existing kernels. Scale rule matters: `mse` failed code edits (27/30), `f6` passed (89/90 over 3 seeds).
- **Patch 0042:** int8 drafter KV under NVFP4 main KV (7 lines, existing kernels); target output unchanged in every check; checkpoint parity identical.
- **Capacity facts:** four slots cost about 816 MiB of pool for their rings; the engine caps context at 1,048,576; the native pack with 0042 alone (NDKV) gives 4 x 206,438 with exactly native output.

## 4. Tested and rejected (do not repeat without a new hypothesis)
| Item | Result |
|---|---|
| GSQ-RCO IQ3_S as a pack (G1/G2) | KLD 0.041, top-1 91.5%; slower decode and prefill |
| Native dense/head in the IQ pack (G2 vs G1) | KLD -2.7% only; damage is in the experts |
| IQ/NVFP4 layer hybrids H1-H3 | KLD 0.0098-0.0141, throughput flat to -21% |
| IQ kernels for speed | ceiling about 20-30% of expert time even at native DRAM efficiency; not pursued |
| MXFP8 -> NVFP4 with the `mse` scale rule | code edit 27/30 (A-f6 replaces it) |
| Additive per-layer KLD prediction | under-predicted small mixes 2-4x; 20-chunk deltas are noise near zero |

## 5. Engineering targets
Not reached: 400-500 tok/s single stream end to end (decode phase 395-433), 750 structured (769 aggregate with 6 concurrent at 16 Ki, but not a single-stream figure), 1,000 aggregate. Reached: all experts resident; about 958k shared positions; six concurrent sessions of up to 256 Ki (with sharing). Energy per task not measured.

## 6. Incidents and time
162 min of production replaced or stopped in 21 windows (51 min fully stopped, 111 min serving an experimental configuration on the production port); about 4.5 min self-inflicted waste from four script bugs (variable clobbering in the first lifecycle script, a restore trap armed before a valid window, a pack copy dropped by ssh, a KLD window started before its pack existed), all fixed. Native reference runs used live production with no downtime. No start-limit trip, no failed restore. One window ran two minutes after a real client request (idle guard overridden); no foreign request during it. The esnixi ssh link drops intermittently; drivers now retry connection failures only.

## 7. Open
- OmniRoute was last recorded publishing a 163,840 window for Inkling (2026-11-29); not rechecked since the 262,144 change, so clients may not use the larger slots.
- Needle at 256K (the builder's prompt does not fit a 262,144 slot); needle 27/30 vs 28/30 at 32K/128K after deployment (watch).
- Formal three-seed qualification of the full suite (still not run, not claimed); Menagerie productive-task evaluation on A-f6.
- Not investigated: tree verification, Draft Kit, adaptive prefill quantum, energy per task, calibration-aware requantization, per-layer NVFP4 sensitivity of layers 20-23, the 3.46 GiB "shared and spare" reservation.
- Publication review and push (this repo and the host config edits); `open-webui.service` on esnixi is in failed state (predates this work, not investigated).
