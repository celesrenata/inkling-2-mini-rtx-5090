# Workstream E: observability and memory (Phase II)

## A1. Patch documentation regrouped
Result: `docs/patch-index.md` (the full tables, evidence lines and dependency notes). No patch file or Nix path was moved, so `flake.nix` and `nix/` are untouched and the build is unchanged; the series are chosen by filename prefix and directory (`flake.nix:21-40`, `nix/k8v4.nix:6-7`, `nix/kivi.nix:6`, `nix/fuse.nix:7-11`), which makes a move unsafe without a Nix build, and this step ran no Nix.

| Category | Members |
|---|---|
| Correctness / reliability | `0002`, `0012`, `0021`, `0022` |
| Production optimization | `0003..0008` readers, `patches-fuse`, `patches-expert`, `patches-prefill` |
| Experimental research | `0009`, `0010`, `0011`, `0013..0015` (k8v4), `0016..0020` (kivi5 family) |
| Integration / deployment | `0001` (PR #702), `patches-ultra`, `patches-iq`, `flake.nix` and `nix/` |

Upstream candidates (all conditional on PR #702, open and conflicting per `patches/README.md:2`): `0012` (with 0011), `0022` and `0021` (with 0016..0020), `0010` (after #702). `patches-ultra` is already upstream PRs #750 and #799. Reasons and conditions: `docs/patch-index.md`, "Upstream-contribution candidates". The ledger lists 0012, 0022 and 0010 (`docs/execution-ledger.md:20`); this review adds 0021 and states that none can go upstream alone.

Divergence check: every patch is gated by env variable, flag, or sits on the PR #702 stack; the one exception noted is that 0003, 0007 and 0008 change the default NVFP4 reader (`patches/README.md:12,16,17`).

### Ledger-update section (for the integrator; `docs/execution-ledger.md` not edited here)
- AD-1 row (`docs/execution-ledger.md:20`): replace "Patch regroup is WP-A1" with "WP-A1 done: grouping in `docs/patch-index.md`, no files moved. Upstream candidates: 0012 (with 0011), 0022 and 0021 (with 0016..0020), 0010 (after #702)."
- Add a WP-A1 status row: done, docs only, no GPU measurement involved.
