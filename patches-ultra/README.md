# patches-ultra: ISTA GSQ-RCO GGUF loading for Inkling 2 Mini

Four patches, applied **after** `patches/0001..0006` (PR #702 NVFP4 KV + reader d1) on the pinned Basalt `6035661e`.
The flake attrs `basalt-ultra` and `basalt-ultra-tests` apply `patchSet "0006" ++ patches-ultra/*`.
Not run on a GPU. Findings and the conflict record: `.agents/tasks/ultra-context/port-notes.md`.

| Patch | Upstream | Content |
|---|---|---|
| 0101 | PR #750 `2ca45f57` | `tools/convert/inkling2_gguf.py`, tests, `convert.py` route (BF16/F16/Q8_0 GGUF to pack) |
| 0102 | PR #750 `19e0410f` | stream-copy vision/mmproj in `--sections-from` |
| 0103 | PR #799 `7a66425c` | mixed-type GGUFs: IQ/Q2_0 experts as stored, K-quant attention to Q8_0 |
| 0104 | PR #799 `acaa96a6` | `expert_stride(gu, d, blob)`, `native_expert_supported` check in `plan()`, CPU Q2_0 gate/up refusal, new cpu test `inkling2_native_expert_cpu_parity` |

PR heads at port time: #750 `19e0410f` (base `main`), #799 `acaa96a6` (base #750). Both open.

## Conflicts
Only one, in 0104: `src/models/inkling2/model.cpp`, `split_spec()`. Patch 0001 rewrote the `s.layer.push_back(...)`
expression (KV pool, `nvfp4` flag); #799 changed the same line to the new `expert_stride` signature. Resolved by
keeping 0001's expression and passing `el.d_type` to `expert_stride`. All other hunks (includes, `expert_stride`,
`plan()`, `cpu_experts.cpp`, `CMakeLists.txt`) merged with offsets only. #750 touches no C++.

The patches are `git format-patch` output of the resolved commits; `git apply` them in name order after 0001..0006.
