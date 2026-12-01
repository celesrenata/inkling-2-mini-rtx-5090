# RATFIRE Viper V0: native E0M3 on the RTX 5090

Date 2026-11-30. Reference: https://github.com/revollllt/sm120-e0m3-mma (cloned on esnixi at `~/viper/e0m3`, unmodified;
the only local change is `run_viper.sh`, a copy of `run_experiments.sh` whose SASS display no longer aborts when grep finds nothing).

## Toolchain
- GPU RTX 5090 (compute 12.0), driver 620.70.06, host esnixi (production `inkling2-rtx` was active, so only correctness was run).
- nvcc 13.3.73 (`cudaPackages_13_3`, same as the RATFIRE build), gcc 14.4.0, built with `-gencode=arch=compute_120a,code=sm_120a`.
- Shell: `tools/viper/flake.nix` (`nix develop path:tools/viper`). nixpkgs there is unpinned unstable; only the CUDA 13.3 packages matter.

## Results (all PASS on the 5090)
- E2M1xE2M1 / E0M3xE2M1 / E2M1xE0M3 / E0M3xE0M3 with all-0x7 operands, K=64: 2304 / 2688 / 2688 / 3136 (expected).
- Full 16-code E0M3 codebook: signed magnitude, 0x0 and 0x8 both zero, range -7..+7.
- UE4M3 scales 0.125..8 including mixed-format cases: all match.
- Fragment layout (A, B, C), scale byte 0..3 -> K[0,15]..K[48,63], single-lane scale ownership, full nonuniform 16x64 * 64x8
  reference: mismatches=0, max_error=0 (E0M3xE0M3 binary).
- Patch: two format bits (14, 15) of the second instruction word; the second words found by the script for this build match
  the published values (`0x008fe20000047eff`, `...4beff`, `...4feff`), one replacement per binary.

## Finding: disassembly does not confirm the patch
cuobjdump 13.2.78, 13.3.73 and 13.4.92 print an empty instruction text for the patched OMMA (only the raw hex words appear);
the repository's README reports `OMMA...E0M3...` names from CUDA 13.1. So in this environment the patch is validated by the
exact instruction words plus numerical execution (the E0M3 codebook above), not by a disassembler mnemonic. The patched instruction
is the only changed 16 bytes in the ELF.

## Not done yet
- Relative instruction latency and throughput: needs an idle GPU (production service holds 19 GB and serves traffic). Run with
  `bash run_viper.sh throughput` after stopping `inkling2-rtx` with the user's go-ahead, then restart it.
- Latency (dependent-chain) measurement: the upstream probe measures throughput only.

E0M3 stays isolated: an experimental executable, never part of the engine build.
