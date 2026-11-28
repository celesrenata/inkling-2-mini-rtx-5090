# Patch series: Basalt PR #702, `--kv nvfp4`
Upstream: https://github.com/jesdga95/basalt/pull/702, "inkling2: add --kv nvfp4 (E2M1 + E4M3/16) KV cache mode". On 2026-11-27 GitHub reports it `open` with mergeable state `dirty` (conflicting), 20 changed files.
- PR head: `76ff4da03d1431bfb8ed4aaa3a28a560e7bc7a4e` (2 commits: `23559446`, `76ff4da0`).
- PR merge base: `5fe1928dcc82ad62286d2a622bcbb5d85ebfba2b`, which is 35 commits behind the pin.
- This series is based on the pin `6035661ec669231b1c94ff07544a9fe76282972c`.
- Method: a fresh local clone of `/tmp/inkling-up/basalt` (upstream clone untouched), `git cherry-pick` of the two PR commits, then `git format-patch 6035661e..HEAD`.
## Patches
| Patch | Status |
|---|---|
| `0001-inkling2-add-kv-nvfp4-E2M1-E4M3-16-KV-cache-mode.patch` | Cherry-pick conflicted in 6 files and 13 hunks, resolved by hand (below). The author is the PR's. |
| `0002-inkling2-parenthesize-NVFP4-nibble-packing.patch` | Applied clean. |
| `0003-inkling2-nvfp4-reader-exact-prmt-E2M1-decode-and-reader-switch.patch` | Ours, not part of PR #702. Reader A: `attn_mma_kernel` gets a template parameter `RD`; `RD=1` decodes E2M1 with `byte_perm` lookups (new `nvfp4_decode.cuh`, decoders moved there verbatim) and returns the same fp16 words as the old decode. Host switch `BASALT_NVFP4_READER=legacy\|a` (default `a`), read once. The parity binary gains a decode self-test (`kv nvfp4 decode selftest: ... mismatches=0`) and a `hash=` field on each `kv nvfp4 parity:` line (equal across readers). Scale conversion stays once per 32 values. **Not run on a GPU**; only compiled (`ctest -L cpu`). |
| `0004-inkling2-nvfp4-reader-cp.async-staged-raw-ring.patch` | Ours, not part of PR #702. Reader B, cumulative on 0003: `attn_mma_kernel` variants `RD=2` and `RD=3` (NVFP4, KH=64) stage the packed K and V rows and their scales through a cp.async ring of 2 or 3 stages (9216 B per stage, dynamic shared memory; `qs` aliases the ring at init and Q lives in registers afterwards). Each thread reads its scale from its own ring entry, so the divergent scale load and the `__shfl_sync` pair are gone. Invalid keys are zero-filled by cp.async and decode to +0, as before. Decode, softmax, epilogue, combine and the chunk-to-split partition are untouched, so the output should be bit-identical (compare `hash=` in the parity binary). Switch `BASALT_NVFP4_READER=legacy\|a\|b2\|b3` (default `b2`), read once. **Not run on a GPU**; only compiled (`ctest -L cpu`). |
| `0005-inkling2-nvfp4-reader-KH32-variant-with-staged-ring.patch` | Ours, not part of PR #702. Reader C, cumulative on 0004: `attn_mma_kernel` variant `RD=4` is the NVFP4 KH=32 form of the staged reader, used on the launch where the FP8 reader already picks KH=32 (`half_kv`: more tiles than 64-key block slots and more than 4096 keys); other launches use `b2`. The KH=32 loop order (K0, K1, V0, V1 per chunk, each decoded into `kvs[32]` behind a barrier) is unchanged. The packed rows and scales stream through a 6-slot cp.async ring of 2304 B half-chunk slots (13824 B dynamic shared memory; `qs` aliases it at init, Q lives in registers). `cp.async.wait_group` precedes each barrier that precedes a decode, so no extra barriers. Decode, softmax, epilogue, combine and the chunk-to-split partition are untouched. Switch `BASALT_NVFP4_READER=legacy\|a\|b2\|b3\|c` (default `c`), read once. **Not run on a GPU**; only compiled (`ctest -L cpu`). |
## Conflicts in 0001 and how they were resolved
Upstream moved the Inkling KV memory model after the PR's base: the full visits' cells now come from a per-card elastic KV pool (`pool_bytes`, `kv_pool_`, `size_pool`, `visit_cells`, `core::ElasticArray`), where the PR sized one buffer per session.
| File | Hunks | Resolution |
|---|---|---|
| `src/models/inkling2/model.cpp` | 6 | Kept the pin's pool-based planner. Added the PR's `nvfp4` argument to `visit_cache_bytes`, `session_bytes`, the locals of `split_spec` and to the pin's `pool_bytes` (new parameter, since the pin's pool sizing did not exist in the PR). Sliding-window rings stay FP8 and full visits are NVFP4, as in the PR. The PR's `bytes_at`/`avail` sizing block was dropped because the pin replaced it with `size_pool`. |
| `src/models/inkling2/model.hpp` | 1 | Both declarations merged: `session_bytes(..., bool nvfp4 = false, int cut, int card)` and `pool_bytes(..., bool nvfp4, uint64_t gran, ...)`. |
| `src/models/inkling2/session.cpp` | 3 | Kept the pin's `visit_cells` and elastic-pool paths and swapped `row_bytes` for the PR's `visit_row_bytes(ring)`. The PR's `m_.elastic()` branches do not exist at the pin and were not carried. |
| `src/models/inkling2/kernels/attn.cu` | 1 | Pin's header comment (INT8 slice count) kept, PR's `#include "basalt/kernels/kv_fp4.cuh"` added. |
| `docs/models/inkling2.md`, `docs/precision/inkling2.md` | 1 each | Both sides' text kept. |
Everything else in the PR (kernels, `kv_nvfp4_parity.cu`, parity tests, `CMakeLists.txt`, `adapter.cpp`, `prompt.cpp`) merged without conflict.
## What is and is not known
- `git apply --check` of both patches against a pristine checkout of `6035661e` passes.
- The patched tree compiles with `BASALT_MODELS=inkling2`, including `inkling2_kv_nvfp4_parity`; see `docs/build-log.md` for times and `ctest -L cpu` results.
- **Not run on a GPU and not parity-tested.** The conflict resolution touches how the pool and the per-card planner size an NVFP4 position (a semantic merge, not a textual one), and the pin's `session_bytes`/`pool_bytes` calls were audited by reading, not by running. The sizing of NVFP4 cells in the elastic pool (`cell_bytes`, granule growth) is unchecked on hardware. The PR's performance and quality numbers (RTX 5070, in `docs/precision/inkling2.md` of the patch) are the PR author's, not ours.
- Because the resolution is ours, it should be treated as a proposal to review, not as upstream's code.
## Use
`packages.x86_64-linux.basalt-nvfp4kv` (and `-tests`) in `flake.nix` apply patches 0001 and 0002 in name order on top of the pin. `basalt-nvfp4kv-readerA` (and `-readerA-tests`) apply 0001 to 0003. `basalt-nvfp4kv-readerB` (and `-readerB-tests`) apply 0001 to 0004. `basalt-nvfp4kv-readerC` (and `-readerC-tests`) apply 0001 to 0005. `.#basalt` stays the pristine pin.

Test plan for the GPU window (nothing run on a GPU): `docs/nvfp4-reader-test-plan.md`.
