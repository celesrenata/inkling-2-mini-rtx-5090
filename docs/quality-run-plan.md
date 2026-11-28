# Quality harness: run plan for the GPU window
Design, gates and limits: `quality.md`. **Nothing in this plan has run on a GPU.** The harness commands (`list`, `calibrate`, `run --dry-run`, `compare`, `selftest`) were exercised on the Mac and, for selftest and dry-run, on the host CPU. The `nix build`, `flock` and real `run` lines below were not executed; paths marked "unverified" were read from docs and `nix/wrappers.nix`, not checked on the host.
## Preconditions (the orchestrator owns these, not this plan)
- A GPU window agreed with the user. `qwen27b.service` holds `/run/arcane-gpu/5090.lock`; stopping and restarting it is the orchestrator's decision. This plan never touches it.
- Pack present: `/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt` (from `results/2026-11-27-kv-fp8-vs-nvfp4/q.sh`; unverified today).
- Gates in `quality.md` confirmed by the user before the first run.
- Order matters only for reading results: fp8 first, so a broken harness shows up on the reference.
## 0. Variables (host, repo checkout at `$REPO`, harness copied or checked out with it)
```
DATE=$(date +%F)
OUT=/home/celes/inkling-evidence/quality/$DATE
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
IQ=$REPO/tools/inkling2-quality/inkling2-quality
LOCK=/run/arcane-gpu/5090.lock
MAXCTX=267264      # 256K + 5,120; the SAME value for every run being compared
mkdir -p $OUT
```
## 1. Builds (CPU, no GPU)
```
cd $REPO
FP8_ROOT=$(nix build .#basalt --no-link --print-out-paths)
NVFP4_ROOT=$(nix build .#basalt-nvfp4kv --no-link --print-out-paths)
```
`basalt` is the pinned build (fp8 path identical to patched fp8, `kv-precision.md`). `basalt-nvfp4kv` carries the PR #702 series. For another reader use `.#basalt-nvfp4kv-readerA|B|C|D1|D2` and record `BASALT_NVFP4_READER` (`nvfp4-reader-test-plan.md`); the runner stores the env var. `nix build` itself was not run here.
## 2. Python env with `regex`, from the inkling2-api wrapper text (reads a file, runs nothing)
```
WRAP=$(nix build .#wrappers --no-link --print-out-paths)/bin/inkling2-api
PY=$(grep -o '/nix/store/[^ ]*/bin/python' "$WRAP" | head -1)
$PY -c 'import regex, jinja2, numpy; print("ok")'
```
`nix/wrappers.nix` builds `pyEnv` with numpy, jinja2, markupsafe, regex, pyyaml and the wrapper execs `${pyEnv}/bin/python -m serve.server` after `cd ${basalt}`. Use `$PY` for every harness command below, and pass `--python $PY` to `run`.
## 3. Calibrate and dry-run (CPU; reads the pack, no CUDA)
```
$PY $IQ calibrate --basalt-root $FP8_ROOT --model $PACK
$PY $IQ run --dry-run --profile smoke --kv fp8   --engine-bin $FP8_ROOT/bin/basalt   --model $PACK --basalt-root $FP8_ROOT   --python $PY --max-context $MAXCTX --out $OUT/dry-smoke-fp8
$PY $IQ run --dry-run --profile smoke --kv nvfp4 --engine-bin $NVFP4_ROOT/bin/basalt --model $PACK --basalt-root $NVFP4_ROOT --python $PY --max-context $MAXCTX --out $OUT/dry-smoke-nvfp4
$PY $IQ run --dry-run --profile full  --kv fp8   --engine-bin $FP8_ROOT/bin/basalt   --model $PACK --basalt-root $FP8_ROOT   --python $PY --max-context $MAXCTX --out $OUT/dry-full-fp8
$PY $IQ run --dry-run --profile full  --kv nvfp4 --engine-bin $NVFP4_ROOT/bin/basalt --model $PACK --basalt-root $NVFP4_ROOT --python $PY --max-context $MAXCTX --out $OUT/dry-full-nvfp4
```
Check before going on: `calibrate` says `approx=False` (otherwise exact tokenization is not working and test 7 will refuse to run); the dry-run prompt hashes in `plan.json` are identical between the fp8 and nvfp4 dry runs (`diff $OUT/dry-full-fp8/plan.json $OUT/dry-full-nvfp4/plan.json` differs only in `kv`); the smoke estimate is under 900 s. If `$FP8_ROOT/tools/tokenizer.py` is missing, calibrate falls back to approximate; fix `--basalt-root` before continuing (unverified that the store path ships `tools/`).
## 4. GPU commands, each under the lock (non-blocking: fails at once if the lock is held)
Wrapper form used for every line below:
```
flock --exclusive --nonblock $LOCK <command>
```
Smoke, fp8 then nvfp4 (plumbing check, hard 900 s abort, prints `SMOKE: no verdict`):
```
flock --exclusive --nonblock $LOCK $PY $IQ run --profile smoke --kv fp8   --engine-bin $FP8_ROOT/bin/basalt   --model $PACK --basalt-root $FP8_ROOT   --python $PY --max-context $MAXCTX --seed 1234 --out $OUT/smoke-fp8
flock --exclusive --nonblock $LOCK $PY $IQ run --profile smoke --kv nvfp4 --engine-bin $NVFP4_ROOT/bin/basalt --model $PACK --basalt-root $NVFP4_ROOT --python $PY --max-context $MAXCTX --seed 1234 --out $OUT/smoke-nvfp4
$PY $IQ compare $OUT/smoke-fp8 $OUT/smoke-nvfp4 --out $OUT/compare-smoke
```
Stop here and read `$OUT/smoke-*/summary.md` if either smoke run aborts, shows `http_error`, or lists `capacity_refused`. Before the KLD stage check the engine log `KV pool` line: the pool must hold the largest KLD context (the smoke run's pool held 8,192 to 12,280 positions with about 8.7 GiB of VRAM free, so 32K was refused); free the card first. Extra engine words go in with `--engine-arg=--word` (the `=` is required for words starting with `-`); do not invent flags, record whatever the engine reports.
Full profile (about 35 min per format by the estimate in `quality.md` (speeds from the smoke run at 32K; up to about 55 min if deep contexts are slower); `results.json` is saved after every prompt and a rerun with the same `--out` resumes):
```
flock --exclusive --nonblock $LOCK $PY $IQ run --profile full --kv fp8   --engine-bin $FP8_ROOT/bin/basalt   --model $PACK --basalt-root $FP8_ROOT   --python $PY --max-context $MAXCTX --seed 1234 --out $OUT/full-fp8
flock --exclusive --nonblock $LOCK $PY $IQ run --profile full --kv nvfp4 --engine-bin $NVFP4_ROOT/bin/basalt --model $PACK --basalt-root $NVFP4_ROOT --python $PY --max-context $MAXCTX --seed 1234 --out $OUT/full-nvfp4
```
Noise floor: the same fp8 run again into a new directory (same seed, same `--max-context`, same engine). Run it after the full fp8 and nvfp4 runs, or before if the window may close early, since `compare` returns INCONCLUSIVE without it:
```
flock --exclusive --nonblock $LOCK $PY $IQ run --profile full --kv fp8   --engine-bin $FP8_ROOT/bin/basalt   --model $PACK --basalt-root $FP8_ROOT   --python $PY --max-context $MAXCTX --seed 1234 --out $OUT/full-fp8-rerun
```
Both KV formats must use the same `--max-context`; `compare` refuses otherwise. The optional 500K tier is not in the profiles: add `--profile full --context 500K --tests needle,kld` (6 needle prompts and 1 stream) with `--max-context 505120` for fp8 and nvfp4 alike, after the main runs, only if fp8 fits (524,288 positions).
## 5. Compare (CPU, no lock)
```
$PY $IQ compare $OUT/full-fp8 $OUT/full-nvfp4 --floor $OUT/full-fp8-rerun --out $OUT/compare-full
```
Prints Delta with bounds per test, G1 to G4, validity and the verdict (PASS, FAIL or INCONCLUSIVE) and writes `compare.json` and `compare.md`. It refuses mismatched seeds, `--max-context` or prompt hashes. Keep `$OUT` whole: `results.json`, `summary.md`, `kld/` rows, `server.log`, `engine.log`.
## What was exercised before this plan was written
| Command | How | Where |
|---|---|---|
| `selftest` (66 tests, all groups) | full pass | Mac py3.13, host CPU py3.14 |
| `list`, `calibrate` (approximate mode), `power` | ran | Mac |
| `run --dry-run --profile smoke|full --kv fp8|nvfp4 --engine-bin /nonexistent --model /nonexistent` | ran, estimate 209 s smoke, nothing started | Mac; smoke also on host CPU |
| `run` (smoke and small full) and `compare` | selftest e2e against the mock server and fake engine | Mac, host CPU |
| `nix build`, `flock`, `$PY` discovery, real `run`, exact tokenizer | not exercised | none |
