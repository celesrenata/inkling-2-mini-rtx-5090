# patches-expert: BASALT_XT_TUNE variants of the routed-expert decode kernels
Two patches, applied **after** `patches/0001..0006` on the pinned Basalt `6035661e`. The flake attrs `basalt-expert` and
`basalt-expert-tests` apply `patchSet "0006" ++ patches-expert/*`. Not run on a GPU. Design, bit-exactness argument and
resource table: `docs/expert-decode.md`; GPU commands: `docs/expert-decode-run-plan.md`.
| Patch | Content |
|---|---|
| 0201 | `expert_tile.cuh`: `Cfg` gets a defaulted `int PM_ = 0` (16-byte pieces), `cp_async16_hint`, 16-byte piece loads in `item_loop` and the `down_kernel` prologue, `decode_row` takes the chunk offset for NVFP4 too. `experts.cu`: `Finish::fast`/`finish_fast`, `pick_small`, `expert_tune_mask/override/parse`. New `include/basalt/models/inkling2/expert_tune.hpp` |
| 0202 | `src/models/inkling2/kernels/experts_tune_parity.cpp` (includes `experts_parity.cpp`, which stays untouched) and its `CMakeLists.txt` entry |
## Merge notes (iq-decode, patches-iq)
- Default off: with `BASALT_XT_TUNE` unset every instantiation is the original one (`Cfg<..., 0>`; the default argument adds `, 0` to the demangled kernel name, so use `ncu --kernel-name regex:gate_up_kernel`).
- `expert_tile.cuh` edits are confined to: the `Cfg` struct head, the cp.async helpers, `decode_row` (`blk = row + o + ...`), `item_loop` (`wbase` mask, `wdst`, `load_w`, `oa/ob/qa/qb`), and the `down_kernel` prologue copy loop. A new IQ3_S path should add its own decode and keep `C::PSZ` for any piece it stages, or leave PM at 0.
- `experts.cu` edits: `#include`s, `Finish` (`fast`, `finish_fast`), the new `Tag/pick_small` block before `plan_of`, the tune functions before `expert_h_bytes`, and the three small-pair branches of `experts_gate_up` / `down_any`.
- Requirement for PM > 0: a blob's address and size are multiples of 16 (the loan layout gives 256; `L.bytes % 16 == 0` for NVFP4 and MXFP8).
