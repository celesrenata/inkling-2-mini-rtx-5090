# RATFIRE II, P1/P3 (CPU): hybrid pack builder, G2, candidate A, per-layer expert table (2026-11-30 ~02:00 PST)

CPU only. No pack here has been loaded by an engine. Production untouched.

## Finding: the ISTA dense tensors are real 4-6 bit quantization
`ista/tensor-allocation/*.rco-allocation.txt` assigns attention projections Q4_K / Q5_K / Q6_K and `output.weight` Q5_K. The Basalt converter widened those to Q8_0 / BF16 when it built the pack, which is why the G1 dense tensors differ from native by 2-9% relative L2 (previous doc): the error is ISTA's quantization, carried in a larger container. The pack therefore pays Q8_0 bytes for Q4/Q5/Q6 information. Restoring native dense costs 0 B (same sizes). The ISTA GGUF's 11 Q8_0 and 57 BF16 tensors are not the differing ones.

## Tools (all in `tools/ratfire2/`)
- `pack_hybrid.py`: base pack + native pack -> new pack. Per-layer expert source (`--native-expert-layers`, `--blob-file`), dense and output head from native or base, regenerated `experts.layout`, all section hashes verified. Refuses to overwrite. Dense patching is in place (types, shapes and byte counts checked equal).
- `mxfp8_to_nvfp4.py`: requantizes a native MXFP8 expert layer to NVFP4 from the pack's as-stored E4M3/UE8M0 data (not from any IQ tensor). Convention check: in native NVFP4 layers the largest block scale is 448 and tail s = amax/2688, so my encoding (E2M1 x E4M3 block scale x s, s = amax/2688) matches the pack's. Rules: `amax6` (checkpoint convention) and `mse` (best of four scale codes per 16-value block).
- `pack_manifest.py` (earlier).

## Packs built on esnixi (`~/inkling-models/ratfire2/`)
| id | experts | dense/head | drafter | size | expert bytes | sha256 |
|---|---|---|---|---|---|---|
| G1 | ISTA IQ3_S mix | ISTA | native | 13.48 GB | 8.87 GiB | `cbe01813...c4bd5` |
| G2 | ISTA IQ3_S mix | **native** | native | 13.47 GB | 8.87 GiB | `695fc85b...f65853` |
| A-amax6 | native NVFP4 L0-19 + NVFP4 from MXFP8 L20-23 | native | native | 17.71 GB | 12.81 GiB | `d6e4268f...a3c86b3` |
| A-mse | same, `mse` scale rule | native | native | 17.71 GB | 12.81 GiB | `d50b49d0...5599796` |
Manifests: G2 matches native in all 710 listed tensors (`results/ratfire2/manifests/N-vs-G2.md`). A packs use only type 40 expert layers, so the existing NVFP4 kernels apply; the A-vs-native saving is 1,822.5 MiB (1.78 GiB), as the earlier estimate said.

## Weight-space cost of MXFP8 -> NVFP4 (layers 20-23, all 128 experts, `results/ratfire2/nvfp4-from-mxfp8/`)
| rule | rel. L2 (gate / up / down) | cosine |
|---|---|---|
| amax6 | 0.095 / 0.095 / 0.095 | 0.9955 |
| mse | 0.083 / 0.083 / 0.083 | 0.9966 |
Each layer gives the same numbers to three digits. This is the numerical price in weight space only. Layers 20-23 were trained at MXFP8, not NVFP4, so this is expected to cost model quality more than the native NVFP4 layers' format does; whether it matters is unmeasured (needs KLD or task runs). The mse rule lowers weight error by 13% for no extra bytes and no kernel change.

## Per-layer expert bytes (`results/ratfire2/expert-layer-table.md`)
- Native: 546.8 MiB per NVFP4 layer (0-19), 1,002.4 MiB per MXFP8 layer (20-23). Total 14.59 GiB.
- ISTA: 217.7 MiB (layers 0, 1, IQ1_S gate/up + Q2_0 down) to 460.7 MiB (IQ3_S). Total 8.87 GiB. Down projections are IQ4_NL almost everywhere, Q2_0 in layers 0, 1, 3. Only layers 9, 10, 15, 21 are IQ3_S gate/up.
- Restoring a layer to native costs 86 MiB (layer 9) up to 613 MiB (layer 23): the layer-level knapsack inputs for Candidate B. Layers 20-23 are the expensive ones (1,002 MiB native, 430-461 MiB in IQ).
- Layer granularity matches the pack format (each layer has its own gu_type/d_type and blob size), so layer-mixed packs need no format change. Whether the engine's loader and dispatch accept NVFP4 and IQ layers in one pack is untested (patch 0104 added mixed-type load checks; this is the first mixed pack).

## What the GPU window should now answer (smallest useful set)
1. N1 vs A-mse vs A-amax6: does the all-NVFP4 pack load with existing kernels, what do committed tok/s and acceptance look like, KLD vs N1 on a short fixture. This is the lowest-risk saving (1.78 GiB).
2. G1 vs G2: does native dense/head help the IQ pack's KLD and acceptance.
3. G0 not needed again for load testing; reuse earlier numbers only as context.
