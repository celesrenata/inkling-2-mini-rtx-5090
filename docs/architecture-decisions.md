# Architecture decisions

Status: historical proposals from Phase I0 reading. Inkling is now deployed on `esnixi` through the NixOS module, and `qwen27b.service` is retained as rollback. Evidence classes and sources are in `inheritance-matrix.md` and `upstream-review.md`; current operational facts are in `status-2026-11-30-ratfire2.md`.

## AD-1 (OPEN): Basalt fork vs standalone engine

**Question.** Do we build the Inkling 2 engine as a fork of Basalt (`jesdga95/basalt`, MIT), as a thin integration layer around an unmodified Basalt pinned by commit, or as a standalone engine that borrows kernels from Basalt and Qwen?

**Options**

| | A. Pin Basalt unmodified, carry patches | B. Fork Basalt | C. Standalone engine |
|---|---|---|---|
| What this repo holds | Nix packaging, services, tools, patches (for example a rebased PR #702) | Full source of a Basalt fork plus our changes | A new engine borrowing PTX wrappers, page pool, policy code |
| Inkling support on day one | Complete: attention, experts, DSpark, DFlash2, spill, CPU AVX2 experts, OpenAI/Anthropic server | Same | None. Everything above must be rebuilt |
| NVFP4 attention KV | PR #702 backport (OPEN, CONFLICTING, 20 files) | Same, merged by us | New kernels, using Basalt INT8 path or Qwen NVFP4 attention as references |
| Upstream drift | Track by rebasing patches. Basalt moved 565 PRs in about 6 weeks | Same rebasing cost, hidden inside a fork | None, but also no upstream fixes |
| Geometry flexibility | Fixed: 24x128 heads, width 2304 are compile-time (`kernels.hpp:19-25`, `experts.cu:15`). Fine for this model only | Same | Free |
| Effort and risk | Lowest | Low to medium | High: MoE kernels, spill planner, CPU experts, DSpark each exist upstream and would be reimplemented |

**Evidence**

- Basalt already runs this model on a 5090: spill planning (`src/models/inkling2/spill.cpp`), CPU AVX2 experts (`cpu_experts.cpp`, `src/kernels/cpu/native_expert.cpp:189-320`), DSpark and DFlash2 drafters, shared KV pool for 64 concurrent requests (PR #808), and community 5090 runs (PRs #627, #821, #742). Upstream timings are the authors' (for example 264 tok/s short chat, 173 at 131K, 108 at 400K with `--kv fp8`, from `docs/models/inkling2.md:179-180`) and are not reproduced on our host.
- The pieces Qwen offers (NVFP4 attention, batch-invariant kernels, memory planner, `PagePool`) are tied to head_dim 256, GDN, and a different model. Qwen has no MoE kernels (`inheritance-matrix.md` section 1).
- Standalone would repeat solved work (matrix sections 2, 3, 5).
- The only attention-level gap is NVFP4 KV. PR #702 already targets it inside Basalt, with a row format that reuses `include/basalt/kernels/kv_fp4.cuh`.
- Basalt has no Nix expression and needs install-root layout (`bin/ serve/ tools/ data/ .venv/`). Packaging is real work in A and B alike.
- Basalt does not cover our service integration: no GPU lease via the host's `flock`, a different port contract, and a `.basalt` pack format that is converted from HF weights.

**Recommendation.** Option A for Phase I1: pin Basalt by commit as a flake input or `fetchFromGitHub`, build with `-DBASALT_MODELS=inkling2` and `znver2` flags, and keep our own code (probe, parity, bench, memory-plan, module) in this repo. Carry NVFP4 KV as a patch series against the pin. Move to a fork (B) only if patches grow past what rebasing handles, or if upstream stops moving. Do not choose C unless Basalt's compile-time geometry or license becomes a blocker. This is a recommendation, not a decision: it needs the user's approval. The build-phase evidence below came after it and is from builds and a rebase, with no GPU run.

**Reasons this could be wrong**

- The Basalt build has not been attempted in Nix, nor tested on this host. Its CUDA 13.4.3 Dockerfile may not match the host's nixpkgs CUDA (13.3 store paths were seen, exact `cudaPackages` unverified).
- Basalt's author is a single maintainer and the tree is changing daily (HEAD dated 2026-11-27). A pinned commit could carry a regression such as open issue #859 (DQ8 pack).
- PR #702's NVFP4 quality is unmeasured by us.

## AD-2: Packaging and delivery

Proposal: this repo becomes a NixOS flake exporting packages and `nixosModules` that define `services.inkling2-rtx`. The host's flake repo `nix-flakes-refactored` would add a flake input and a wrapper module `my.engines.inkling2` (default disabled), mirroring how `qwen27b` is consumed (`flake.nix:41-43`, `esnixi/qwen3-engine.nix:38-139`). Planned only. Nothing is pushed or deployed, and the host's flake repo has pre-existing staged edits that must be coordinated with the user before any change there.

## AD-3: GPU exclusion with the Qwen service

Proposal: reuse the existing lease (`arcane-gpu-lock.service`, `/run/arcane-gpu/5090.lock`, `esnixi/gpu_launch.py`). The lease is a blocking exclusive `flock` held for the process lifetime, so an Inkling unit would block silently until Qwen exits. The unit should run as user `vllm` (lock is 0660 root:vllm), default to `wantedBy = []`, and use explicit `conflicts = ["qwen27b.service"]` only for a deliberate switch. The Qwen unit has `Restart=on-failure`, so stopping it must be done on purpose. Basalt's `/models/unload` (PR #698) must not be used to bypass the lease.

## AD-4: Network contract

Proposal: Inkling listens on a separate loopback port with its own nginx vhost and its own OmniRoute `openai-compatible` provider node, leaving Qwen's contract (served model `qwen3.8-27b-nvfp4`, vhost 2701 to loopback 8010) untouched. Port numbers are not decided. Basalt's server exposes `/v1/models`, `/v1/chat/completions`, `/v1/messages`, `/v1/responses`, `/health`, and Prometheus `/metrics` with `basalt_*` names (`serve/handler.py:441,485,507,665-675`). Auth behavior is unverified. Do not reuse the stale OmniRoute context entry for `vllm/qwen3.8-27b-nvfp4`; add a separate entry. The OmniRoute concurrency for the existing `vllm` connection is 3 while Qwen runs `MAX_SEQS=4` (impact unverified).

## AD-5: Pack format and build constraints

- Use the `NVFP4-MX8` pack. The DQ8 pack fails to decode at Basalt HEAD (issue #859).
- Build with `-DBASALT_MODELS=inkling2` (required since PR #731), CUDA arch 120 only.
- Avoid `-march=native`. Use `-march=znver2` or per-file flags and confirm no AVX-512 leaks into shared translation units (`CMakeLists.txt:109-123,1844-1904`; whether the build uses a global `-march=native` is unverified).
- The service runs offline, so the 19.6 GB pack is fetched out of band (as with `HF_HUB_OFFLINE=1` for Qwen).

## AD-6: KV format

- Baseline: `--kv fp8` (16 KiB per position, 4 GiB at 262,144 tokens). Available today in Basalt.
- NVFP4 attention KV is the stated goal but is not available at the pinned commit. Path: PR #702 backport (A), measured against fp8 with the quality gates in `benchmark-plan.md`. Design sketch in `next-steps.md`.
- NVFP4 KV acceptance depends on quality, not capacity alone: the Qwen service uses NVFP4 KV, but the Qwen quality figures are not evidence for Inkling.

## AD-7: Speculative decoding

Use Inkling's own DSpark drafter (on by default in Basalt) and `DraftPolicy`. Do not port Qwen DSpine/DFlash2 or train an EAGLE head. Defer stochastic speculation (PRs #823-#826) until sampled traffic matters. Treat DFlash2-for-Inkling as an experiment after a DSpark baseline. Keep one reduction order across decode and verify rows (Qwen finding, `docs/decisions.md:164-173`).

## AD-8: Memory and cache strategy

Reuse Basalt's elastic expert promote/demote and spill planner rather than Qwen's parking and checkpoint machinery, which exists for GDN state that Inkling does not have (assumed; see `model-contract.md` item 7). Expert profile file preferred over the index-order fallback (`spill.cpp:34-35`). Prefix reuse: full-attention layers can share pages with copy-on-write on the last page (Qwen pattern, `prefix_cache.h:289-295`). Sliding-window and short-conv state at a resume point is an open design question in both upstreams.

## Open questions for the user

1. Approve option A (pinned Basalt plus patches) as the Phase I1 direction?
2. When may the GPU be used, and is stopping `qwen27b.service` acceptable for a test window? (Not requested yet; see `next-steps.md`.)
3. Is coordinating a flake-input change in `nix-flakes-refactored` allowed given its staged edits?
### Evidence from the build phase (2026-11-27, no GPU)
Details and logs: `docs/build-log.md`, `patches/README.md`.
**Option A, pinned Basalt plus patches: what was tried**
- The pin-plus-patch shape works in the flake. `basalt` (the pin, unmodified) and `basalt-nvfp4kv` (the pin plus every `patches/*.patch`) are two attributes of one derivation function, and `patches` is a list argument. Both build on the host, and `.#basalt` stays pristine.
- Glue code in this repo: `flake.nix` 48 lines, `nix/basalt.nix` 50, `nix/wrappers.nix` 35, `nix/module.nix` 86, `nix/checks.nix` 35: 254 lines of Nix. No Basalt source is copied.
- Packaging was small. One configure failure (missing `libcublas`) and two sandbox-only test exclusions (`platform_cpu_test`: no `/sys/devices/system/cpu`; `model_layering`: no git tree) were the whole list.
- Pin build times on the host at low priority with `--cores 4`: 301.80 to 304.56 s for the engine, 463.49 s with tests on; with the PR #702 series 305.92 s and 468.00 s. `ctest -L cpu`: 93 of 93 pass (1 skipped: tokenizer test needs a pack), with or without the series.
- PR #702 rebase: the PR is based 35 commits before the pin and is `open`/`dirty` upstream. Cherry-picking its two commits conflicted in 6 files and 13 hunks (`model.cpp` 6, `session.cpp` 3, `model.hpp` 1, `attn.cu` 1, two docs files 1 each); the second commit applied clean. The conflicts were not textual: the pin replaced per-session KV sizing with an elastic per-card KV pool, so the NVFP4 row size had to be threaded through `pool_bytes` and the planner by hand. The result compiles, but it is not run or parity-tested on a GPU, so whether it is correct is unknown. One rebase against 35 commits of drift cost 13 hand-resolved hunks; that is a sample of one, and drift continues (Basalt moved 565 PRs in about 6 weeks).
- Pack and API surface: Basalt's server, converter and tools come with the pin, and `inkling2-api` runs from the pin's `serve/` (its `--help` works under nixpkgs Python). The memory planner is the gap: Basalt provides none for this model.
**What this says about B and C**
- B (fork): the 13 hand-resolved hunks would be the same work in a fork. A fork would replace `patches/` with a branch and a rebase against upstream, and would take on the same drift. The build phase gives no evidence that favours or counts against it beyond that.
- C (standalone): the pin built a working sm_120 binary set with `-DBASALT_MODELS=inkling2` in about 5 minutes, which is the amount of existing work C would have to reproduce. Nothing in the build phase showed a geometry or licence blocker (the compile-time geometry check passes against the official config by hand, `model-contract.md` section 7 item 6).
**Not shown by this evidence**
- Nothing here measures speed, accuracy or correctness of Basalt or of the #702 port on the 5090. The patched series might not survive a parity run.
- Whether upstream will merge or rework #702 itself, which would remove the cost of carrying it.
Decision: open, for the user.
