# inkling-2-mini-rtx-5090

Project Inkling: an inference engine for Thinking Machines Lab's Inkling 2 Mini (`thinkingmachines/Inkling-2-Mini`, Apache-2.0) on a single NVIDIA RTX 5090 (SM120). The service is deployed on `esnixi`; the Qwen3.8-27B service remains installed as the rollback engine. This repository contains the Nix packaging, service module, operational tooling, patch series, and measured results.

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
| Memory planner | None (no `inkling2-memory-plan` wrapper is provided) |

The flake provides `inkling2-infer`, `inkling2-api`, `inkling2-bench`, `inkling2-probe` and `inkling2-parity`, each a wrapper around a program Basalt really builds (`nix/wrappers.nix`). Basalt has no memory planner for this model, so no `inkling2-memory-plan` command exists (see `docs/build-log.md`). The `services.inkling2-rtx` module is production-capable but defaults to disabled, loopback-only, and `wantedBy = []`; the deployed host explicitly enables it with the RATFIRE profile described below.

## Production configuration

The current host configuration is declarative NixOS configuration on `esnixi`:

| Setting | Production value |
|---|---|
| Service | `inkling2-rtx.service` |
| Endpoint | `127.0.0.1:18081` (`/health`) |
| Profile | `nvfp4f6-6x256k-af6` |
| Engine package | `basalt-ratfire-dkv` (RATFIRE engine plus patch 0042) |
| Model pack | A-f6 pack, native NVFP4 experts in layers 0–19 and MXFP8→NVFP4 layers 20–23 using the Four Over Six rule |
| Main KV | NVFP4, writer `f6`, reader `d1` |
| Drafter KV | `BASALT_DSPARK_KV=int8` |
| Slots | 6, each configured for up to 262,144 tokens |
| Shared KV pool | 958,416 positions at the 2026-11-30 readout |

The six slots share one pool; the per-slot context limit is not a promise that all six slots can simultaneously hold that limit. When the pool is exhausted, a slot waits and idle conversations may move to RAM, increasing latency. See [`docs/status-2026-11-30-ratfire2.md`](docs/status-2026-11-30-ratfire2.md), [`docs/ratfire2-recommendation.md`](docs/ratfire2-recommendation.md), and [`docs/execution-ledger.md`](docs/execution-ledger.md) for evidence and rollback state.

## Integration and historical planning

The repository is consumed as a flake input by `nix-flakes-refactored` on `esnixi`. [`docs/integration.md`](docs/integration.md) and [`docs/nix-flakes-refactored-integration.patch`](docs/nix-flakes-refactored-integration.patch) preserve the original integration patch and explain its assumptions; the current deployed state is documented above. Older reconnaissance and build documents intentionally retain their historical conclusions and should not be used as current deployment instructions.

## Documents

| File | Contents |
|---|---|
| `docs/inheritance-matrix.md` | Every upstream component classified (Reuse directly, Adapt, Already solved upstream, Experimental, Incompatible, Unnecessary) with file and line evidence |
| `docs/upstream-review.md` | Source provenance, licenses, versions, and Basalt issues and PRs relevant to NVFP4 KV, Inkling and Zen 2 |
| `docs/model-contract.md` | Model constants, each tagged verified-from-source or unverified, with discrepancies |
| `docs/hardware-characterization.md` | What was actually measured on the host, and what was not |
| `docs/architecture-decisions.md` | Architecture decisions and their historical rationale; production outcome is recorded in the RATFIRE II status documents |
| `docs/benchmark-plan.md` | Cold/warm, context sweep 1K to 1M, concurrency 1 to 32, quality evals, tasks per GPU-hour |
| `docs/build-log.md` | Measured results of the host builds, CPU tests, the PR #702 build, and the before/after safety check |
| `docs/integration.md`, `docs/nix-flakes-refactored-integration.patch` | Original flake-input and wrapper integration patch; current deployment is documented in the RATFIRE II status record |
| `patches/` | PR #702 (`--kv nvfp4`) rebased onto the pin, with conflict notes. Not GPU-tested |
| `flake.nix`, `nix/` | Pinned Basalt build, `inkling2-*` wrappers, production-capable `services.inkling2-rtx` module, profiles, and flake checks |
| `docs/decode-fusion.md`, `docs/decode-fusion-run-plan.md` | Decode glue-kernel fusion (`BASALT_INK_FUSE`, patch 0201): dependency analysis, bit-exactness argument, estimates, and the GPU A/B plan. Not run on a GPU |
| `docs/next-steps.md` | What needs GPU access, what needs user authorization, and a first NVFP4 attention KV design sketch |

## Upstream sources (read-only reviewed)

- `mkyt/qwen3-27b-5090` @ `3f259077600c616255d5326c2a84e36a2bbcf832` (MIT)
- `jesdga95/basalt` @ `6035661ec669231b1c94ff07544a9fe76282972c` (MIT)

Details are in `docs/upstream-review.md`. Code copied from either source must keep its MIT notice.

## License

Not yet chosen for this repo.
