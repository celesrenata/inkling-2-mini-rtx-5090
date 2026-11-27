# Upstream review

Read-only review done on 2026-11-27. Nothing was built or run, and no GPU was used.

## Source provenance

| Source | Version | License | Use here |
|---|---|---|---|
| `mkyt/qwen3-27b-5090` | `3f259077600c616255d5326c2a84e36a2bbcf832`, tag v0.8.1 | MIT, "Copyright (c) 2026 Masahiro Kiyota" (`LICENSE`) | Kernel and memory-management reference. Packaging template. |
| `jesdga95/basalt` | `6035661ec669231b1c94ff07544a9fe76282972c` (2026-11-27 17:04 -0500) | MIT, "Copyright (c) 2026 Jesús Gulfo" (`LICENSE:1-2`); third-party licenses in `THIRD_PARTY_LICENSES` | Existing Inkling 2 Mini engine. Candidate base. |
| `thinkingmachines/Inkling-2-Mini` (HF) | sha `c9d028302cd0f035fdf8e7e91f089a4ce94d2195`, lastModified 2026-11-24 | Apache-2.0 plus a separate Model Acceptable Use Policy link on the card | Model. `config.json` is the contract source (see `model-contract.md`). |
| `jesdga/Inkling-2-Mini-Basalt` (HF) | sha `c2afac3a`, lastModified 2026-11-23 | Apache-2.0 per its card | Single pack `Inkling-2-Mini-NVFP4-MX8.basalt`, 19.6 GB per `docs/models/inkling2.md:8`. Must be fetched out of band. |
| `celesrenata/granite-4-rtx-4070-ti-super` | HEAD `9b0371c3` (2026-11-10), read through the GitHub API | None reported by the API (unverified). Owner's own repo. | Validation and EAGLE method reference only. |
| `celesrenata/qwen3-27b-5090` (deployed fork) | flake input rev `8489ecb1528721ecfe184e4268f11791d36c6965` (from the host's `flake.lock`) | MIT | Deployed pin. |

Qwen is the production service's engine family. The production engine rev `0594e77c` is a real commit of the Qwen repo (dated 2026-10-11, present in both the host clone and the clone reviewed here). The host flake pins `8489ecb`, and whether that tree's engine sources equal `0594e77c` is unverified. The claim that `0594e77c` is vendored in `overlays/qwen3-27b-5090.nix` could not be reproduced: that file does not exist in the host working tree or at HEAD.

Other engines consulted (state at 2026-11-27, issue lists from truncated searches and not exhaustive):

| Engine | Version | License | Inkling 2 Mini on a single RTX 5090 |
|---|---|---|---|
| vLLM | v0.34.0 released; the recipe asks for >= 0.35.0 nightly | Apache-2.0 | Recipe hardware list: b200, gb200, b300, gb300, dgx_spark_gb10. No RTX 5090. Issue #69081: DSpark draft fails on SM120. |
| SGLang | v0.5.23 (2026-11-02) | Apache-2.0 | Issue #51896: SM12x kept off by three SM100/multicast gates. |
| llama.cpp | v1.1.0 (2026-11-26) | MIT | Support is in open PRs #32695, #33186, #33198, #25731. Open bugs #32778, #33091, #32710, #32836. |

## Basalt state that matters

Verified in the clone:

- Inkling `--kv` accepts only `fp16`, `fp8`, `int8` (`src/models/inkling2/adapter.cpp:57-66`). There is no NVFP4 attention KV at this commit.
- Per-position KV across the 8 full-attention visits: 32 KiB fp16, 18 KiB int8, 16 KiB fp8 (`docs/models/inkling2.md:47`). At 262,144 tokens, fp8 is 4 GiB.
- Inkling attention uses `mma.sync.m16n8k16` with FP16 operands. No block-scaled FP4 MMA in any `attn*.cu` (`attn_mma.cuh:7-24`; grep of `attn*.cu`, `prep.cuh`, `caches.hpp` found no fp4).
- `include/basalt/kernels/kv_fp4.cuh:1` already holds an NVFP4 K/V row format (E4M3 scale per 16 values, E2M1 codes) plus a 256-point Hadamard transform. It came with the Qwen3.8-27B NVFP4 KV work (#596, #604), not Inkling.
- Platform: Linux x86-64 with AVX2 (AVX-512 used when present), Blackwell CC 12.0 (`docs/platforms.md:13`, `README.md:21`). CUDA arch 120 only on x86-64 (`CMakeLists.txt:3-5,46-49`). `-DBASALT_MODELS` is required (`CMakeLists.txt:84`, PR #731).
- No Nix expression exists in the clone.

## Basalt issues and PRs relevant to our plan

States were read from `gh` listings (`basalt-issues-all.tsv`, `basalt-prs-all.tsv`, 294 issues and 565 PRs) at 2026-11-27.

### Attention and KV (the closed or merged items we build on)

| # | State | What | Consequence for us |
|---|---|---|---|
| Issue #612 | CLOSED (2026-11-24) | Inkling 2 Mini decode falls about 4x from <100K to 900K context on one RTX PRO 6000 (full-attention visits ~3x above bandwidth floor) | The long-context decode cost it reported was addressed by the kernel work below. We have no measurement of our own. |
| PR #626 | MERGED (2026-11-24), commit `35103984`, ancestor of HEAD | Tensor-core shared-KV full-attention decode kernel for FP16/FP8 | Verify rows no longer re-read KV per row. Already solved upstream. |
| PR #606 | State shows CLOSED in the PR list; its commit `95024237` ("tensor-core decode attention over an INT8 cache (#606)") is an ancestor of HEAD | INT8 KV with MMA reader | The INT8 path is in the tree. Closed state is probably a squash or cherry-pick landing (unverified). It is our template for NVFP4 (`attn.cu:808-1225`). |
| PRs #730, #700, #703, #657, #773 | MERGED (2026-11-25) | Wave-balanced full attention, short-prompt TTFT, 128-row DSpark batch, 128x128 TMA Q8 GEMM, slice selection | Already solved upstream. |

### NVFP4 KV

| # | State | What | Consequence |
|---|---|---|---|
| PR #702 | OPEN, CONFLICTING, +1107/-182 over 20 files (2026-11-25, updated 2026-11-27) | `inkling2: add --kv nvfp4 (E2M1 + E4M3/16) KV cache mode` | Claims 80 B per head row, 10.0 KiB per position, 37.5% below FP8, sliding-window rings stay FP8, Hadamard transform on K and Q. Touches `attn.cu`, `attn_prompt.cu`, `glue.cu`, `ops.cu`, `prep.cuh`, `adapter.cpp`, `model.cpp`, `session.cpp`. Not in the clone. Needs a rebase, and its quality is unverified by us. |
| PRs #596 / #604 | CLOSED / MERGED (2026-11-23) | NVFP4 K/V for Qwen3.8-27B in Basalt | Origin of `kv_fp4.cuh`. Not Inkling. |
| PR #675 | OPEN | `qwen4exp: add --kv nvfp4` | Different model. |

### Speculative decoding (open PRs #823-#826)

All four are by `Sypher760-gif`, OPEN, with no review decision.

| # | What | Size and state |
|---|---|---|
| #823 | Position-group and temperature-regime hierarchical `DraftPolicy` calibration | +70/-20, 4 files, MERGEABLE |
| #824 | Exact wide-path stochastic speculative sampling, sort-free fast path | +675/-12, CONFLICTING |
| #825 | Lossless DSpark VRAM reclamation (~316 MiB), PCIe over-read fix, fused q8_1 Markov step | +363, CONFLICTING |
| #826 | Stochastic DSpark drafting and two-stage dynamic head (stacked on #824 and #825) | +1,444, CONFLICTING |

The benchmark claims in these PR bodies are the authors' and were not checked. The #824-#826 verification was on an RTX 5070, not a 5090. Per #826's own body, with a fixed `seed` drafts survive only where the row's own draw equals the draft, so reproducible replies lose the speedup. Basalt's DSpark is greedy-only today. Recommended landing order if ever adopted: #824, #825, #826 (rebased); #823 is independent.

Merged and relevant: PR #763 (DFlash2 drafter embedded in the pack via `--dflash2`, claims +24.38% C=1 prose and +12.00% C=4 mix, authors' figures), PR #839 (attach a checkpoint's `mtp.safetensors` DSpark to an existing pack), PR #808 (64 concurrent requests on one card with a shared KV pool).

### CPU, Zen 2 and host fit

| # | State | What | Consequence |
|---|---|---|---|
| PR #860 | OPEN, mergeable (2026-11-27) | Run AVX-512 expert kernels on CPUs without VBMI | Unnecessary. The 3900X has no AVX-512, so `cpu_avx512_ok()` stays false either way (`src/kernels/cpu/expert_layout.cpp:22-41`). The AVX2 path is used. |
| PR #688 | MERGED (2026-11-26) | AVX-VNNI rung for NVFP4 expert rows | Zen 2 has no AVX-VNNI. CPU dispatch falls back to AVX2. |
| Issue #280 | CLOSED (2026-11-08) | IQ3/IQ2 CPU rows 1.3-1.7x faster by gathering grid rows | Title says P-cores only. A reader note says a changelog restricts gathers to Intel cores (not re-checked). Likely not relevant to Zen 2. |
| Issue #76 | CLOSED | Peer expert tier on an AVX2-only CPU | Shows AVX2-only CPUs are exercised upstream. |
| Zen / Ryzen search | none | `grep -i "zen\|ryzen"` over issue titles found no Zen-specific item | Zen 2 is untested upstream by title search. Bodies were not searched. |
| PRs #836, #835, #834, #705 | MERGED | RAM floor scaling, O_DIRECT EINVAL fallback to buffered reads, THP for RAM tier, Linux RAM tier in slices | Reuse. The O_DIRECT fallback matters for a btrfs+zstd model directory (see `hardware-characterization.md`). |
| Issue #859 | OPEN (2026-11-27) | DQ8 pack decode fails on current main (`experts_gate_up: the experts' formats or shape`) | Use the `NVFP4-MX8` pack. Verify on our build. |
| Issue #774 | OPEN (2026-11-26) | Resident DSpark drafter displaces experts from the GPU, so `--spec N` drifts from `--spec 1` and long-context decode drops | Affects the VRAM budget on a 32 GB card. |
| Issue #423 | OPEN | VRAM not fully used on a 5090, 1.8 GB left free | Watch. |
| Issues #588, #577; PRs #632, #631, #684 | OPEN | Thinking-budget close/reopen and temp-0 reasoning loops; answer-block and forced-call fixes | Agent reliability risks for a coding service. |
| PR #698 | MERGED | `/models/load` and `/models/unload` | Could free VRAM without stopping the unit and so bypass the flock lease. Handle with care. |

PCIe: no Basalt issue was found about Gen3 or Gen1 link fallback specifically. #563 (PCIe 4.0 x16 row) and #82 (PCIe staging) are related. The link under load on our host is unmeasured.

## Gaps in this review

- Basalt files only skimmed: `model.cpp`, `session.cpp`, `prompt.cpp`, `attn.cu` lines ~560-780, `expert_tile.cuh`, `attn_prompt.cu` lines 258-628.
- Issue and PR bodies were not searched, only titles.
- Granite license and the contents of `data/bench/inkling2/` are unverified.
- Qwen `model.cc` graph capture, `common.h`, `prefetch.h`, and the server/scheduler code were not read.
