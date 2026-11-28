# patches-prefill: FP8 prompt attention (stage 1)
One patch, applied **after** `patches/0001..0006` (PR #702 NVFP4 KV + reader d1) on the pinned Basalt `6035661e`.
The flake attrs `basalt-prefill` and `basalt-prefill-tests` apply `patchSet "0006" ++ patches-prefill/*`.
**Never run on a GPU.** Design, numbers and the GPU plan: `docs/prefill-attention.md`, `docs/prefill-attention-run-plan.md`.
| Patch | Content |
|---|---|
| 0201 | `attn_prompt_fp8.cu/.hpp` (new sm_120a unit, static lib `inkling2_attn_fp8p`): block-scaled FP8 QK and PV for full-attention layers with E4M3 or NVFP4 caches; `attention_prompt` becomes a dispatcher on `BASALT_PROMPT_ATTN` (`fp8` selects the kernel; unset, `f16`, `fp4qk` (reserved) or anything else runs the old f16 kernel, renamed `attention_prompt_f16`); `prompt_parity` gains `test_attention_prompt_fp8` and an f16-vs-fp8 timing loop; `THIRD_PARTY_LICENSES` entry |
## Numbering
`0201` follows `patches-ultra` (0101..0104). Checked against the sibling worktrees' `patches-*` dirs (`ls ../*/patches-*`): they hold `patches-ultra`, `patches-expert`, `patches-fuse`, `patches-iq` and this dir only; no `02xx` file exists elsewhere on the day of writing. Recheck before merging.
## Method
```
git clone /tmp/inkling-up/basalt /tmp/prefill-fp8-src     # the pin is read-only; never edit it
cd /tmp/prefill-fp8-src && git am <repo>/patches/000[1-6]-*.patch
# edit, commit
git format-patch -1 -o <repo>/patches-prefill
```
`git apply --check` on a tree with 0001..0006 applied passes. The harness (`tools/inkling2-quality`) records `BASALT_PROMPT_ATTN` in each run's `env` (`iq/runinfo.py` `ENV_KEYS`).
## Licenses of the references
| Reference | License | Use here |
|---|---|---|
| Qwen engine (`/tmp/inkling-up/qwen`) | MIT, (c) 2026 Masahiro Kiyota | Layout and numeric recipe (Q per-row E4M3 scale amax/448, K/V E4M3 unit scale, P = E4M3(256 p), V^T key permutation, `mxf8f6f4` block-scaled MMA fragment layout). Ported by reading, no code linked. Notice added to `THIRD_PARTY_LICENSES` by 0201 |
| NInfer | license not checked | The technique is credited by Qwen's docs. No code and no text used |
| FlashInfer SM120 NVFP4 attention | Apache-2.0 | Ideas only (stage 2 design), nothing copied |
| SageAttention3 | Apache-2.0 | Ideas only, nothing copied |
| NVIDIA blog, 2026-11-25 (register recycling) | not applicable | Read in the survey. Not used in stage 1 |
The existing in-repo MMA asm patterns (`src/prefill/moe_mxfp8.cu`, `fp8_gemm.cu`, Basalt's own license) are the only code the kernel follows.
