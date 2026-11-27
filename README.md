# inkling-2-mini-rtx-5090

Project Inkling: an inference engine for Thinking Machines Lab's Inkling 2 Mini (`thinkingmachines/Inkling-2-Mini`, Apache-2.0) on a single NVIDIA RTX 5090 (SM120). The long-term aim is to be able to replace the deployed Qwen3.8-27B coding service (`qwen27b.service`) if measurements justify it. No production change is proposed or made here.

## Status

Phase I0, reconnaissance only. This repo holds documents. It has no code, no build, and no measurements of Inkling on the 5090. Everything in `docs/` comes from reading upstream source and from read-only host observations. Claims that were not verified are marked as such.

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

These names are planned. None of the executables or the service module exist yet.

## Intended delivery path

Planned, and nothing has been pushed or deployed yet: this repo is pushed to GitHub (`celesrenata/inkling-2-mini-rtx-5090`) and consumed as a NixOS flake input by `nix-flakes-refactored` on the 5090 host (`esnixi`), which would add a wrapper module for `services.inkling2-rtx`. The service would share the GPU with the Qwen service through the host's existing lock, so only one runs at a time. Each step needs the user's approval (see `docs/next-steps.md`).

## Documents

| File | Contents |
|---|---|
| `docs/inheritance-matrix.md` | Every upstream component classified (Reuse directly, Adapt, Already solved upstream, Experimental, Incompatible, Unnecessary) with file and line evidence |
| `docs/upstream-review.md` | Source provenance, licenses, versions, and Basalt issues and PRs relevant to NVFP4 KV, Inkling and Zen 2 |
| `docs/model-contract.md` | Model constants, each tagged verified-from-source or unverified, with discrepancies |
| `docs/hardware-characterization.md` | What was actually measured on the host, and what was not |
| `docs/architecture-decisions.md` | Proposed decisions, including the open Basalt fork vs standalone question |
| `docs/benchmark-plan.md` | Cold/warm, context sweep 1K to 1M, concurrency 1 to 32, quality evals, tasks per GPU-hour |
| `docs/next-steps.md` | What needs GPU access, what needs user authorization, and a first NVFP4 attention KV design sketch |

## Upstream sources (read-only reviewed)

- `mkyt/qwen3-27b-5090` @ `3f259077600c616255d5326c2a84e36a2bbcf832` (MIT)
- `jesdga95/basalt` @ `6035661ec669231b1c94ff07544a9fe76282972c` (MIT)

Details are in `docs/upstream-review.md`. Code copied from either source must keep its MIT notice.

## License

Not yet chosen for this repo.
