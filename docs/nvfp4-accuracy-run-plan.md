# NVFP4 accuracy: GPU window run plan (patches 0010 and 0011)
Nothing here has been run. No GPU was used to build or check patches 0010 and 0011; the host builds compiled them and ran `ctest -L cpu`
only. Everything below needs the RTX 5090 and a window where `qwen27b.service` is stopped by the user. Tags: **estimate** = not measured.
Flake attrs (patches 0001..0006 plus): `basalt-nvfp4kv-kvdump` (0010), `basalt-nvfp4kv-writer` (0010 and 0011). Reader d1 is the default in both.
## 1. Dump (patch 0010)
- `BASALT_KV_DUMP=<dir>` turns it on. Unset or empty: no allocation and no extra kernel work.
- `BASALT_KV_DUMP_Q=from=<p>,every=<n>` picks the sampled query positions (default `from=1024,every=508`, at most 64).
- The prompt must start at position 0 with no prefix-cache hit and go through in one prefill (every chunk of it). A later start prints a
  warning and leaves the earlier positions out of the files. Use a fresh session; the files are sized by the tokens read.
- Size for n_pos = 32768: 1,078,247,680 B (about 1.00 GiB) in `<dir>`. Read it with
  `uv run --with numpy python tools/nvfp4-accuracy/nvfp4_eval.py --dump <dir> --out <out>`.
- Decode steps do not dump. The dump covers full-attention visits only (sliding-window visits are FP8 under `--kv nvfp4`).
## 2. Writer variants (patch 0011)
- `BASALT_NVFP4_WRITER=<scale>[+<rot>]`, scale in `legacy|f6|mse`, rot in `r128|r16|r0`. Unset, empty or unknown: `legacy+r128`, the shipped writer.
  It is read once at start, so set it before the process starts and keep it for the run (prefill and decode must agree, and a cache written by
  one variant must not be read after a restart with another: the rotation is in the keys).
- Parity binary (GPU, run by hand in the window): `inkling2_kv_nvfp4_parity --all-writers` checks every mode: 257 K and 257 V rows byte for byte against
  the host reference, the query rotation bit for bit, and a decode attention over rows the mode wrote against the CPU reference (prints
  `kv nvfp4 writer parity: mode=<m> mismatches=0 attn_max_rel=<x> hash=<h>` and `kv nvfp4 writer sse: ... synthetic ...`).
  `--writer <mode>` picks modes, `--bench` adds `kv nvfp4 writer bench: mode=<m> us/call=<x>` (the encode time of 4096 rows). Without
  `--writer` the run is the old one.
- Cost of the search (estimate, not measured): 6 candidates x 4 values a lane for `mse`, 2 for `f6`, no extra memory, writer only. The bench
  line above is the measurement; a decode window's writes are a few rows a layer.
