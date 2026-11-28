# patches-fuse: BASALT_INK_FUSE decode glue fusion for Inkling 2 Mini
Three patches, applied **after** `patches/0001..0006` (PR #702 NVFP4 KV + reader d1) on the pinned Basalt `6035661e`, in name order.
The flake attrs `basalt-fuse` and `basalt-fuse-tests` (`nix/fuse.nix`) apply `patchSet "0006" ++ patches-fuse/*`. `basalt-fuse-0201`, `-0202`, `-0203` (each with `-tests`) apply the series up to and including that patch.
**Not run on a GPU.** Nothing here was executed on a GPU; the parity test is compiled and never run (patch 0201's mode 1 was run on a GPU on 2026-11-28, see `docs/decode-fusion.md`; bits 2 and 4 were not).
| Patch | Mask bit | Content |
|---|---:|---|
| 0201 | 1 | `BASALT_INK_FUSE` (default 0, read once, `decode_fuse_set_mode_for_test`), `attn_combine_v2_kernel` (one CTA of 4 warps per (row, head), accumulator loads issued before the max/exp phase and pipelined 16 splits deep, same fmaf chain in the same split order), the combine launch goes through `launch_combine`, GPU test `inkling2_decode_fuse_parity` |
| 0202 | 2 | the variable becomes a bit mask (`strtol`, `& 7`, unparsable gives 0); `ctrl_down`, `ctrl_up_rows` and `ctrl_blend` become shared device bodies plus one-line wrappers, and `ctrl_fused_kernel<O,RMAX>` (`fuse_ctrl.cuh`) runs the three as one launch with ticket-ordered roles and release/acquire counters (bounded spin, `__trap()` after 2^22 polls); `CtrlArgs::tk_set`, 32 counter words at the tail of the controller scratch; parity test visit suite |
| 0203 | 4 | `attn_mma_body` + `attn_mma_kernel<..., TAIL>`: the last-arriving CTA of a (row, head) runs `combine_rh` (`fuse_merge.cuh`, the v2 body) for fp8 window rings when `out == nullptr`; tick words at the start of the attention scratch (`kAttnTickWords`), memset in `session.cpp` and in the parity tests; `inkling2_decode_fuse_parity` extended |
## Mask `BASALT_INK_FUSE`
| Value | Effect |
|---:|---|
| 0 (default, unset) | the old kernels and launches |
| 1 | combine v2 (0201) |
| 2 | controller chain fusion (0202) |
| 4 | ring-window combine in the attention kernel tail (0203) |
| 3, 5, 6, 7 | sums of the bits |
Read once at first use (set it per process). An unparsable value gives 0. Bit 4 acts on fp8 window rings with `out == nullptr`; other attention calls keep the separate combine (v2 if bit 1 is set).
## What is and is not known
- Known (CPU build): all attrs build; `ctest -L cpu` passes 93 of 93 for the `-0202-tests` and `-0203-tests` attrs and for `-tests` on its second attempt (the first run failed `pool_native_test`, a CPU test these patches do not touch). Register counts and SASS comparisons are in `docs/decode-fusion.md` section 12.
- Known: mode-0 SASS of the controller kernels equals 0201's apart from one shared-address mask instruction in `ctrl_down_kernel`; the non-TAIL `attn_mma_kernel` instantiations keep their register counts but their SASS is not identical to 0202's (same source arithmetic).
- Not known: bit equality on a device, speed, occupancy of `ctrl_fused_kernel` (167 registers: one CTA per SM, arithmetic, not measured), graph-capture behaviour. `inkling2_decode_fuse_parity` checks equality and exits 77 without a device. GPU plan: `docs/decode-fusion-run-plan.md`.
- Window rings hold at most 17 slices of a row (window 1024 keys of 64), never 32.
- Stale comment: `decode_fuse.hpp` still describes `kFuseTail` as "reserved" in the 0203 tree.
## Apply
`git am` (or `git apply` in name order) after `patches/0001..0006`. Regenerate with `git format-patch --start-number 201` if the base moves.
