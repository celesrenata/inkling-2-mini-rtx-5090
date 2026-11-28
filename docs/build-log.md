# Build log: no-GPU build phase
Date: 2026-11-27. Host: `esnixi` (ssh `celes@192.168.133.3`), 24 threads, 125 GB RAM, nix 2.34.9. Scratch copy of this repo at `/tmp/inkling-build/repo` on the host (the pull into `~/sources/celesrenata/inkling-2-mini-rtx-5090` is a later step). Logs are in `/tmp/inkling-build/` on the host. Every number below was copied from those logs or from command output.
## Toolchain (from `flake.lock` and `nix eval`)
| Item | Value |
|---|---|
| nixpkgs | `2786a2a72088ecf32aea5b3ec52099e6a7cff78f` (nixos-unstable, 2026-11-21) |
| Basalt pin | `6035661ec669231b1c94ff07544a9fe76282972c`, narHash `sha256-+9Io0R7lrRAxXOtsgE8CIkydmJOKuOAVI90sYc7U5HI=`, version 0.5.7 |
| nvcc (nix `cudaPackages_13_3`) | 13.3.73, host compiler GNU 15.3.0 for CUDA; the host PATH `nvcc` is also 13.3.73 |
| cuda_cudart / libcublas | 13.3.29 / 13.6.3.23 |
| C/C++ compiler | GCC 16.2.0 |
| cmake / ninja | 4.4.4 / 1.13.2 |
| CMake flags | `-GNinja -DBASALT_MODELS=inkling2 -DCMAKE_CUDA_ARCHITECTURES=120 -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF` (ON for the tests packages) |
`BASALT_MODELS` is required and confirmed in `docs/building.md` and `cmake/models.cmake` of the pin. `cuobjdump --list-elf` on the built `bin/basalt` lists 8 `sm_120a.cubin` and 46 `sm_120.cubin` (the FP4 kernels get `120a-real` from `cmake/target_arch.cmake`).
## Command
Every build was run as `nice -n 19 ionice -c3 nix build --builders "" --max-jobs 1 --cores 4 --no-link --print-out-paths --print-build-logs .#<attr>` from `/tmp/inkling-build/repo`, timed with GNU `time`. Builds run in the nix sandbox, which has no `/dev/nvidia*`. `--builders ""` keeps them on the host (see "Failures" for the one build that was not).
## Results
| Attr | Wall time | Store path | Result |
|---|---|---|---|
| `packages.x86_64-linux.basalt` (first success) | 304.56 s | `/nix/store/3vgy266y5cx8hg0m0ihmis8pvcwvp1d7-basalt-inkling2-0.5.7` | built; `bin/` has `basalt`, `basalt-bench`, `basalt-probe`, `basalt-vision` |
| `packages.x86_64-linux.basalt` (after the derivation's test-phase edits changed its hash) | 301.80 s | `/nix/store/157jrfqwk3mj2ksy4wa18xgg7fzpq6fv-basalt-inkling2-0.5.7` | built |
| `packages.x86_64-linux.basalt` (final flake) | 303.70 s | `/nix/store/8ni0r4a7zsyyajknm7bs654nifwaa84j-basalt-inkling2-0.5.7` | built |
| `checks.x86_64-linux.basalt-cpu-tests` (`BUILD_TESTING=ON` build, then `ctest -L cpu`) | 463.49 s | `/nix/store/mnjy1kk1dwm0kidhllpjv3xvxmr9vrpp-basalt-inkling2-tests-0.5.7` | built; ctest: 100% passed out of 93, 1 skipped; ctest wall time 74.84 s |
| `packages.x86_64-linux.basalt-nvfp4kv-tests` (PR #702 series, tests on) | 468.00 s | `/nix/store/9pnwn32avyhx466nadbm2b13k5ms8b2x-basalt-inkling2-nvfp4kv-tests-0.5.7` | built, includes `inkling2_kv_nvfp4_parity`; ctest: 100% passed out of 93, 1 skipped; ctest wall time 75.04 s |
| `packages.x86_64-linux.basalt-nvfp4kv` (PR #702 series) | 305.92 s | `/nix/store/id4vdd28ca6q6myzg524av1c65528rc6-basalt-inkling2-nvfp4kv-0.5.7` | built |
| `packages.x86_64-linux.inkling2` (wrappers + Basalt join) | 2.07 s | `/nix/store/c9wbcismc2yvkcm8aq5vfqxvgfhrbknw-inkling2` | built; `bin/` has the 4 Basalt programs and `inkling2-{api,bench,infer,parity,probe}` |
| `checks.x86_64-linux.module-eval` | not timed (a few seconds) | `/nix/store/waxg59gm45f33bqknygjp1sx742qj4qb-inkling2-module-eval` | passes |
`nix flake check --no-build` on the scratch copy: "all checks passed!". `nix eval .#nixosModules.default --apply 'm: builtins.typeOf m'` returns `lambda`.
Without and with the PR #702 series: 304 s vs 306 s (main package), 463 s vs 468 s (tests package). Each figure is one run on a loaded host, so differences of a few seconds are not meaningful.
### CPU tests
- Only `ctest -L cpu` was run. No `gpu`-labelled test was run, and the GPU parity binaries (`inkling2_kv_int8_parity`, `inkling2_kernels_parity`, `inkling2_experts_parity`, `inkling2_kv_nvfp4_parity` and others) were built and installed but never executed.
- The Inkling CPU tests passed: `inkling2_pretok_test`, `inkling2_walk_test`, `inkling2_spill_test`, `inkling2_loan_layout_test`, `inkling2_copy_heat_test`, `inkling2_wide_chunk_test`, `inkling2_slices_test`, `inkling2_expert_map_test`, `inkling2_vision_test`.
- `inkling2_tokenizer_test` was skipped by ctest (it needs a tokenizer directory from a pack, which was not fetched).
- Two `cpu` tests are excluded from the sandbox check in `nix/basalt.nix`, both because the sandbox cannot run them:
  - `platform_cpu_test` failed in the sandbox at "at least one performance core is counted". A probe derivation showed `/sys/devices/system/cpu` does not exist in the sandbox. The same binary, run on the host outside the sandbox (CPU only, no CUDA library linked), printed every case `ok` and exited 0.
  - `model_layering` failed in the sandbox: first `/usr/bin/env` is missing for its shebang, then, after `patchShebangs`, `tools/check_model_layering.py:68` runs `git ls-files`, and the fetched source is not a git tree. `tools/check_model_layering.sh` run in a checkout of `6035661e` (and in the PR #702 working copy) exits 0.
## Failures and fixes, in order
1. First `nix build` (a typo made it build the default package): it was dispatched to the host's configured remote builders `ssh-ng://gremlin-1` and `gremlin-2` (not the 5090 host), and the Basalt derivation failed at configure: `Target "vision_cuda" links to: CUDA::cublas but the target was not found` (`tools/vision/CMakeLists.txt:73`). Fix: add `cuda.libcublas` to `buildInputs`. From then on `--builders ""`. The two remote builders received a copy of the pinned Basalt source and one failed build each; nothing else ran there. I did not know of the remote builders beforehand.
2. Tests package, first run: `model_layering` (BAD_COMMAND, no `/usr/bin/env`) and `platform_cpu_test` failed in the sandbox (above). The same two failed in the PR series build.
3. Second attempt added `patchShebangs` and `python3`: `model_layering` then needed `git ls-files`. Fix: exclude both tests in the sandbox check, with the reasons written in `nix/basalt.nix`, and run them by hand (above). Result: 100% of the 93 remaining tests passed.
## Wrappers
Run on the host with no GPU use: `inkling2-parity` without `INKLING2_ALLOW_GPU=1` prints its refusal and exits 2; `inkling2-api --help` prints the usage of `python -m serve.server` (exit 0, Python env builds from nixpkgs). `inkling2-infer`, `-bench` and `-probe` exec `bin/basalt`, `bin/basalt-bench`, `bin/basalt-probe` and were not run, since Basalt programs initialise CUDA.
- `inkling2-memory-plan` is **not provided**. Basalt has `basalt-plan` only inside the `qwen4exp` model build (`CMakeLists.txt` qwen4exp section), and for Inkling `--gpu-plan` (`docs/configuration/diagnostics.md`) only prints the `--gpu`, `--gpu-mode` and `--gpu-share` choice as JSON. No wrapper was invented.
- The module skeleton's evaluation checks (`module-eval`) cover: disabled by default creates no unit; enabled with port 18080 gives `wantedBy = []`, a `127.0.0.1` address, the lock path in `ExecStart` and `IPAddressDeny = any`; `host = "0.0.0.0"` trips exactly the loopback assertion. Nothing was activated and no `nixos-rebuild` was run.
## Host load and the GPU
`uptime` samples taken while building (1, 5, 15 minute load averages, 24 threads): 4.55/2.75/2.49, 5.51/3.86/2.94, 6.41/4.48/3.24, 6.72/5.74/4.14, 7.26/6.93/5.45, 6.61/6.74/6.50, 6.57/6.36/5.88. The highest 1-minute sample was 7.26. `qwen27b` was `active` at every check.
The GPU was not used: builds ran in the nix sandbox, and the only commands outside it were `platform_cpu_test`, `inkling2-parity` (refused), `inkling2-api --help`, `cuobjdump --list-elf` and `nvidia-smi --query-gpu=memory.used,memory.total` (query only).
| Check | Before (start of the phase) | After (end of the phase) |
|---|---|---|
| `systemctl is-active qwen27b` | `active` | `active` |
| GPU memory used / total | 30483 MiB / 32607 MiB | 30484 MiB / 32607 MiB |
| `git status --short \| md5sum` in `nix-flakes-refactored` | `2dc0204a33a574bc48aaa65c95c96112` | `2dc0204a33a574bc48aaa65c95c96112` |
| `git stash list \| md5sum` in `nix-flakes-refactored` | `0601ec5f51fb36a442bc3ae786cbb50f` | `0601ec5f51fb36a442bc3ae786cbb50f` |
The 1 MiB difference in GPU memory is the service's own drift. `nix-flakes-refactored` was only read (`git show HEAD:...`, a clone of HEAD in host `/tmp`). Nothing was stopped, restarted or activated, and the model pack and `nvme1n1` were not touched.
## Not done here
- The pull of this repo to `~/sources/celesrenata/inkling-2-mini-rtx-5090` on the host and the `github:` URL build, which need the push (a later step).
- Any GPU test, any run of a Basalt program, any model load.
## prefill-fp8 FEAT-003 rebuild check
Docs, `patches-prefill/README.md` and `runinfo.py` do not enter the Basalt derivations, so on the host (`nice -n 19 ionice -c3 nix build --builders "" --max-jobs 1 --cores 4`) `basalt-prefill-tests` (`...-basalt-inkling2-prefill-tests-0.5.7`) and `basalt-nvfp4kv-readerD1-tests` (`...-readerD1-tests-0.5.7`) were store hits in 1 s and 0 s wall: nothing recompiled, ctest did not rerun. The last real build of `basalt-prefill-tests` (FEAT-002) took 476 s wall with `ctest -L cpu` 93/93. No GPU use.
