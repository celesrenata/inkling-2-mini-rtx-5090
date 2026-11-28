# patches-fuse: BASALT_INK_FUSE decode glue fusion for Inkling 2 Mini
One patch, applied **after** `patches/0001..0006` (PR #702 NVFP4 KV + reader d1) on the pinned Basalt `6035661e`.
The flake attrs `basalt-fuse` and `basalt-fuse-tests` (`nix/fuse.nix`) apply `patchSet "0006" ++ patches-fuse/*`.
Not run on a GPU. Nothing here was executed on a GPU; the parity test is compiled and never run.
| Patch | Content |
|---|---|
| 0201 | `BASALT_INK_FUSE=0/1` (default 0, read once, `decode_fuse_set_mode_for_test`), `attn_combine_v2_kernel` (one CTA of 4 warps per (row, head), accumulator loads issued before the max/exp phase and pipelined 16 splits deep, same fmaf chain in the same split order), the combine launch in `launch_attention_decode` goes through `launch_combine`, GPU test `inkling2_decode_fuse_parity` |
## What is and is not known
- Known: the v2 kernel is written to give the same bits as `attn_combine_kernel` (same expressions, same order). With the switch at 0 the launch is the old kernel on the old grid.
- Known: only the combine is rewritten. `attn.cu` has two hunks (one include, one launch line); everything else is new files.
- Not known: bit equality on a device, speed, and the graph-capture behaviour. `inkling2_decode_fuse_parity` checks equality (fp8 and NVFP4, window and full, T=1..8, graph, row invariance) and exits 77 without a device.
- Window rings hold at most 17 slices of a row (window 1024 keys of 64), never 32.
## Apply
`git apply` in name order after `patches/0001..0006`. Regenerate with `git format-patch --start-number 201` if the base moves.
