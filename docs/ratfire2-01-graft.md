# RATFIRE II, P1: native DSpark graft onto GSQ-RCO IQ3_S (2026-11-30 ~01:45 PST)

CPU only. No GPU run, production untouched. The G1 pack has never been loaded by an engine.

## Inputs
- Drafter: `thinkingmachines/Inkling-2-Mini` at `c9d02830...` (the revision pinned in `model-contract.md`): `mtp.safetensors` 635,801,416 B, sha256 `7c3b6513...a1d2`; `config.json` sha256 `a7a34960...8dc2`. Stored on esnixi in `~/inkling-models/ckpt/`.
- Target: `~/inkling-models/Inkling-2-Mini-GSQ-RCO-IQ3_S.basalt`, sha256 `83b21e7f...b093` (unchanged, equals `ultra-context.md`).
- Tool: `tools/convert/dspark_graft.py` from the production build's own store path (the repo's `corpus` copy lacks the license file and cannot run). Not modified.

## Result
- `~/inkling-models/ratfire2/G1-IQ3_S-dspark.basalt`, 13,482,689,598 B, 54 `dspark.*` tensors appended as section `dspark/weights`. Tool read-back check passed (every tensor re-hashed). Undo data in `ratfire2/graft-undo/`; `--roll-back` has not been exercised.
- Manifests: `results/ratfire2/manifests/{N,G0,G1}.json` (name, section, type, shape, bytes, sha256 per tensor), `N-vs-G1.md`, `G0-vs-G1.md`. Generator: `tools/ratfire2/pack_manifest.py`. Expert tensors are not in `meta.tensors`, so these manifests do not cover them; the expert sections need their own manifest (next).

## Findings
1. **Drafter: all 54 tensors are byte-identical to the native pack's.** Same source, same layout, same BF16/F32 forms. The drafter's markov table is trimmed to the pack's 200,058 rows (source has 201,024).
2. **Tokenizer: the token list is identical** (200,058 tokens, same hash) in N, G0 and G1. `token_embd.weight` is byte-identical to native.
3. **A drafter-only graft does not give a native-dense target.** G1 differs from native in 110 non-expert tensors (1,469.6 MiB, same size in both packs):
   - `output.weight` (BF16): relative L2 difference 3.7%.
   - Attention `q/k/v/output/gate` weights (Q8_0 in both packs): sampled relative L2 differences 2.0% to 8.8% (Q8_0 rounding alone would be near 0.3%, my estimate), almost every element differs.
   - So GSQ-RCO also changed the dense path, and the "official output projection" and dense weights the brief asks to preserve are not preserved by G1. This is a hybrid-pack case.
   - Both packs hold these tensors at identical byte sizes, so restoring native dense and head tensors into the IQ3_S pack costs no VRAM. Candidate **G2** = IQ3_S experts + native dense + native output head + native drafter. Whether the ISTA dense changes were co-optimized with its experts (so restoring native could hurt) is an open empirical question; G1 vs G2 separates the two.
4. DSpark geometry keys match native except `rms_norm_eps` (1e-06 vs its float32 form 9.99999997e-07), a representation difference of the same value.
5. The drafter consumes the target's hidden states at runtime (taps from `target_layers` [5, 23, 41, 48] in the metadata, 4 taps; `fuse_weight` is 4x4). The graft does not touch feature wiring. Whether the engine reads the compressed target's own states is a code-path claim to confirm from source and by a GPU parity run; not yet verified.

## Not yet verified (listed so nothing is implied)
- Engine load of G1, forward parity, acceptance, rollback of the graft, expert-section checksums, router precision and loop-controller tensors (not separately inspected; they are among the 600 identical tensors but I did not map names to roles).

## Next
- CPU: expert-section manifest; extract the ISTA `tensor-allocation` data; map identical-vs-differing tensors to roles; builder for G2 (in-place patch of equal-size tensors into a copy, section checksum refreshed).
- First GPU experiment (needs your go-ahead on timing): N0/N1/G0/G1/G2 loaded in one bounded window through `tools/ratfire2/gpu-experiment.sh`, small fixtures, with done lines and batch draft traces.
