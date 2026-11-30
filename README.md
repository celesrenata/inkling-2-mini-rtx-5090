# inkling-2-mini-rtx-5090

Project Inkling: an inference engine for Thinking Machines Lab's Inkling 2 Mini (`thinkingmachines/Inkling-2-Mini`, Apache-2.0) on a single NVIDIA RTX 5090 (SM120). The long-term aim is to be able to replace the deployed Qwen3.8-27B coding service (`qwen27b.service`) if measurements justify it. No production change is proposed or made here.

## Status

In production on esnixi since 2026-11-29: Inkling replaced the Qwen coding service on the 5090 (Qwen stays installed as rollback). Current configuration (2026-11-30, Operation RATFIRE II): the A-f6 pack with the RATFIRE engine plus patch 0042, six slots of up to 262,144 tokens sharing 958,416 positions, deployed through the NixOS module (`services.inkling2-rtx`, profile `nvfp4f6-6x256k-af6`). Current state and rollback: `docs/status-2026-11-30-ratfire2.md`; decision record: `docs/ratfire2-recommendation.md`; running log: `docs/execution-ledger.md`. The documents below are from the reconnaissance and build phases and describe that time.

## Identity

| Item | Name |
|---|---|
| Repo | `inkling-2-mini-rtx-5090` |
| NixOS service | `services.inkling2-rtx` |
| Inference executable | `inkling2-infer` |
| API server | `inkling2-api` |
| Benchmark runner | `inkling2-bench` |
| Hardware and model probe | `inkling2-probe` |
| Parity checks against references | `inkling2-parity` |
| Memory planner (no GPU needed) | `inkling2-memory-plan` |

The flake provides `inkling2-infer`, `inkling2-api`, `inkling2-bench`, `inkling2-probe` and `inkling2-parity`, each a wrapper around a program Basalt really builds (`nix/wrappers.nix`). `inkling2-memory-plan` does not exist: Basalt has no memory planner for this model (see `docs/build-log.md`). `services.inkling2-rtx` is a skeleton: disabled by default, loopback only, not started on boot.

## Intended delivery path

This repo is on GitHub (`celesrenata/inkling-2-mini-rtx-5090`) and is meant to be consumed as a NixOS flake input by `nix-flakes-refactored` on the 5090 host (`esnixi`). Nothing is deployed and `nix-flakes-refactored` is unchanged: the input and wrapper module are a patch for the user to apply (`docs/integration.md`). The service would share the GPU with the Qwen service through the host's existing lock, so only one runs at a time. Each further step needs the user's approval (see `docs/next-steps.md`).

## Documents

| File | Contents |
|---|---|
| `docs/inheritance-matrix.md` | Every upstream component classified (Reuse directly, Adapt, Already solved upstream, Experimental, Incompatible, Unnecessary) with file and line evidence |
| `docs/upstream-review.md` | Source provenance, licenses, versions, and Basalt issues and PRs relevant to NVFP4 KV, Inkling and Zen 2 |
| `docs/model-contract.md` | Model constants, each tagged verified-from-source or unverified, with discrepancies |
| `docs/hardware-characterization.md` | What was actually measured on the host, and what was not |
| `docs/architecture-decisions.md` | Proposed decisions, including the open Basalt fork vs standalone question |
| `docs/benchmark-plan.md` | Cold/warm, context sweep 1K to 1M, concurrency 1 to 32, quality evals, tasks per GPU-hour |
| `docs/build-log.md` | Measured results of the host builds, CPU tests, the PR #702 build, and the before/after safety check |
| `docs/integration.md`, `docs/nix-flakes-refactored-integration.patch` | The flake input and wrapper module for `nix-flakes-refactored`, as a patch to apply by hand |
| `patches/` | PR #702 (`--kv nvfp4`) rebased onto the pin, with conflict notes. Not GPU-tested |
| `flake.nix`, `nix/` | Pinned Basalt build, `inkling2-*` wrappers, `services.inkling2-rtx` module skeleton, flake checks |
| `docs/decode-fusion.md`, `docs/decode-fusion-run-plan.md` | Decode glue-kernel fusion (`BASALT_INK_FUSE`, patch 0201): dependency analysis, bit-exactness argument, estimates, and the GPU A/B plan. Not run on a GPU |
| `docs/next-steps.md` | What needs GPU access, what needs user authorization, and a first NVFP4 attention KV design sketch |

## Upstream sources (read-only reviewed)

- `mkyt/qwen3-27b-5090` @ `3f259077600c616255d5326c2a84e36a2bbcf832` (MIT)
- `jesdga95/basalt` @ `6035661ec669231b1c94ff07544a9fe76282972c` (MIT)

Details are in `docs/upstream-review.md`. Code copied from either source must keep its MIT notice.

## License

Not yet chosen for this repo.
