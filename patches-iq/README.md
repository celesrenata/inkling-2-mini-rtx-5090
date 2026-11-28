# patches-iq: GPU decode for ISTA GSQ-RCO IQ/Q2_0 routed experts in Inkling 2 Mini
Two patches, applied **after** `patches/0001..0006` and `patches-ultra/0101..0104` on the pinned Basalt `6035661e`.
The flake attrs `basalt-iq` and `basalt-iq-tests` apply `patchSet "0006" ++ patches-ultra/* ++ patches-iq/*`.
Not run on a GPU. The GPU parity test `inkling2_experts_iq_parity` is built (label `gpu`) and was never run.
| Patch | Content |
|---|---|
| 0201 | `src/kernels/cuda/iq_tile_decode.hpp`: host+device decode of IQ2_XXS/XS/S, IQ3_XXS/S, IQ1_S, IQ4_NL and Q2_0 into exact fp16 weights (RN of ggml `dequantize_row_*`); cpu test `iq_tile_decode_cpu` |
| 0202 | `expert_tile_iq.cuh` and `experts_iq*.cu/.hpp` (gate/up and down tile kernels, Small and Mid shapes), dispatch from `experts.cu`, `expert_decode_supported` in `kernels.hpp`, early refusal in `plan()`, gpu test `inkling2_experts_iq_parity`, cpu test `iq_expert_cpu_e2e` |
Device code is derived from llama.cpp (MIT, commit `3cf03257f219afbe7334045ff7c6a06ac68c627d`: `ggml-common.h`, `ggml-quants.c`, `ggml-cuda/dequantize.cuh`, `vecdotq.cuh`).
## Merge hygiene (concurrent expert-tune work in `patches-expert/`)
- `src/kernels/cuda/expert_tile.cuh` is **not edited**; `expert_tile_iq.cuh` includes it read-only.
- `src/models/inkling2/kernels/experts.cu` changes are limited to: moving `struct Finish` verbatim into `experts_finish.cuh` (plus the includes), `check_call` using `expert_decode_supported`, and the IQ branches in `experts_gate_up` and `down_any`.
- Everything else is in new files; `CMakeLists.txt` edits are an `inkling2_experts_iq` block beside `inkling2_experts` and an isolated block appended at the end.
The patches are `git format-patch --start-number 201 ce6943f2..HEAD` output (`ce6943f2` = pin + 0001..0006 + 0101..0104); `git apply` them in name order.
