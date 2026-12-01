# Patch index (WP-A1)

> **Scope note:** This index covers the patch files currently present in the checkout. Patches 0046–0049 are experimental memory-diagnostics/pool work; see `docs/ratfire4-01-million-positions.md` and do not treat them as the deployed production engine.

Index of every patch carried on Basalt pin `6035661e`, grouped by purpose. **No file was moved or renamed.** The Nix build selects patches by 4-digit filename prefix and by directory (`flake.nix:21-40` `series`, `ultraSeries`, `expertSeries`, `prefillSeries`, `iqSeries`; `flake.nix:24-25` `patchSet`; `flake.nix:33-34` `patchPick`; `nix/k8v4.nix:6-7`; `nix/kivi.nix:6`; `nix/fuse.nix:7-11`), so a move would change store paths and attr contents. This document is the grouping. Per-patch descriptions stay in `patches/README.md:10-31` and the `patches-*/README.md` files. Nothing here has a GPU measurement unless the cited doc says so; "not run on a GPU" is the state stated in those READMEs.

Dependencies that constrain any regrouping: `patches/0010..0022` apply only on `0001..0006` plus their predecessors (`patches/README.md:19-31`), and `patches-ultra`, `-expert`, `-fuse`, `-prefill` and `-iq` apply after `0001..0006` (`patches-*/README.md:1-3`).

## 1. Correctness / reliability
| Patch | What | Evidence |
|---|---|---|
| `patches/0002` | parenthesizes the NVFP4 nibble packing (applied clean from PR #702) | `patches/README.md:11` |
| `patches/0012` | passes the writer to the prompt-path `store_kv_nvfp4`; before it prompt rows were always `legacy+r128` while Q used the selected rotation | `patches/README.md:21`; `docs/kv-k8v4.md:29,67` |
| `patches/0021` | kivi5/kivi5i4 checkpoints carry the open group's ring slots, so resuming at an earlier checkpoint works | `patches/README.md:30` |
| `patches/0022` | kivi5/kivi5i4 prompt path flushes the open ring after attention; fixes the 2026-11-29 GPU parity failure at pos0=127 (max_abs/max_ref 0.24) | `patches/README.md:31`; `docs/kv-kivi.md:26-27` |

## 2. Production optimization (opt-in or default-off; none run on a GPU except where noted)
| Patch(es) | What | Evidence |
|---|---|---|
| `patches/0003..0006` | NVFP4 KV readers A, B, C, D1 (exact `prmt` decode, cp.async ring, KH32, quad-softmax unit). 0006 is the base of every `patches-*` series | `patches/README.md:12-15`; `flake.nix:78-96` |
| `patches/0007`, `0008` | readers D2 (hardware E2M1 cvt) and D3 (residency rewrite, default of that patch). D2 cvt behaviour on `-0` and NaN scales is unproven | `patches/README.md:16-17` |
| `patches-fuse/0201..0203` | `BASALT_INK_FUSE` decode glue fusion, bit mask, default 0. Mode 1 of 0201 was run on a GPU on 2026-11-28 | `patches-fuse/README.md:1-5`; `docs/decode-fusion.md` |
| `patches-expert/0201..0202` | `BASALT_XT_TUNE` routed-expert kernel variants; unset runs the original instantiations | `patches-expert/README.md:10`; `docs/expert-decode.md` |
| `patches-prefill/0201` | `BASALT_PROMPT_ATTN=fp8` block-scaled FP8 prompt attention; unset runs the old f16 kernel | `patches-prefill/README.md:1-9`; `docs/prefill-attention.md` |

## 3. Experimental research (changes numerics, new formats, or instrumentation; never a silent default)
| Patch(es) | What | Evidence |
|---|---|---|
| `patches/0009` | reader X1: Q quantised to NVFP4, changes numerics, "never a default" | `patches/README.md:18` |
| `patches/0010` | `BASALT_KV_DUMP` pre-quantisation K/V/Q dump; off and allocation-free when unset | `patches/README.md:19` |
| `patches/0011` | `BASALT_NVFP4_WRITER` scale-search and key-rotation variants; unset equals shipped writer byte for byte | `patches/README.md:20` |
| `patches/0013..0015` | `--kv k8v4` cache format, readers, parity and graph-capture checks | `patches/README.md:22-24`; `docs/kv-k8v4.md` |
| `patches/0016..0020` | `--kv kivi5`, `kivi5i4`, `k5v4` cache formats, readers, parity (0020 can be dropped as a whole) | `patches/README.md:25-29`; `docs/kv-kivi.md` |

## 4. Integration / deployment
| Patch(es) | What | Evidence |
|---|---|---|
| `patches/0001` | PR #702 `--kv nvfp4` backport (6 files and 13 hunks resolved by hand); base of all series | `patches/README.md:1-5,10,32-41` |
| `patches-ultra/0101..0104` | ports of upstream PRs #750 and #799: GGUF converter, mixed-type GGUF loading, expert stride checks | `patches-ultra/README.md:5-10` |
| `patches-iq/0201..0202` | GPU decode of IQ/Q2_0 routed experts, needed to serve the ultra-context GGUFs | `patches-iq/README.md:1-9` |
| `nix/`, `flake.nix` | flake attrs, module, wrappers (not patches; listed because they select the series) | `nix/module.nix:1-3`; `nix/wrappers.nix:1-9` |

## Upstream-contribution candidates
Candidacy is conditional: every candidate sits on PR #702, which upstream reports open and conflicting (`patches/README.md:2`), and is only useful there together with the feature it fixes. Order of submission follows the stack.
| Candidate | Reason | Condition |
|---|---|---|
| `0012` | Real bug fix with a regression check (`check_prepare_paths`), default writer bytes unchanged (`patches/README.md:21`) | Only meaningful if 0011 (writer variants) is also offered; otherwise fold it into 0011 |
| `0022`, `0021` | Fix a failure reproduced on a GPU (0022) and a resume-at-checkpoint hole (0021), each with a parity case (`patches/README.md:30-31`) | Only with 0016..0020 (kivi5); not useful to upstream alone |
| `0010` | Off by default, allocates nothing when unset, standalone diagnostic (`patches/README.md:19`) | Needs NVFP4 KV (PR #702) landed first |
| `patches-ultra/0101..0104` | Already upstream PRs #750 and #799, both open (`patches-ultra/README.md:5-11`) | Nothing to contribute; drop our copy when they merge |
| `0003..0008` readers | Exactness argued and checked on host (`patches/README.md:12-17`) | Hold until a GPU run validates them; D2 and D3 have never run |

Not candidates: `0009` (changes numerics), `0013..0020` formats (our cache design, large surface), `patches-fuse`, `-expert`, `-prefill`, `-iq` until GPU numbers exist.

## No permanently divergent architecture
Each carried patch has one exit: merge upstream, drop, or stay as an env-gated or flag-gated extra that leaves the default path unchanged. Basis: `0010`, `0011`, `patches-expert`, `patches-fuse` and `patches-prefill` are off when their variable is unset (rows above); `0013..0020` add formats selectable only through `--kv` (`patches/README.md:22,25,29`); `0020` is droppable as a whole (`patches/README.md:29`). The geometry stays compile-time fixed as in AD-1 (`docs/architecture-decisions.md`, Evidence); no patch here changes it. Exception to note: `0003`, `0007` and `0008` each change the default NVFP4 reader (`patches/README.md:12,16,17`), which is acceptable only because the NVFP4 path itself is a PR #702 backport; revisit if #702 is rejected. AD-1 already says to move to a fork only if the patch stack outgrows rebasing (`docs/architecture-decisions.md`, Recommendation).
