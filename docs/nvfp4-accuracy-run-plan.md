# NVFP4 accuracy: GPU window run plan (patches 0010 and 0011)
**Nothing in this plan has run on a GPU.** Patches 0010 and 0011 were compiled on the host and checked with `ctest -L cpu` only (writer-tests: 94 of 94 passed; kvdump-tests: 93 of 93). Every command below that starts the engine, a parity binary or the harness needs the RTX 5090 and a window where `qwen27b.service` is stopped by the user. Design and candidates: `nvfp4-accuracy.md`. Tags: **estimate** = not measured; **verified** = read from a result file in `results/`.
**Nothing is run unless the orchestrator opens the window.** This plan never stops, starts or restarts `qwen27b.service` and never takes the lock itself except through `flock` on each command.

## What the two patches add (reference)
Flake attrs (patches 0001..0006 plus): `basalt-nvfp4kv-kvdump` (0010), `basalt-nvfp4kv-writer` (0010 and 0011), each with `-tests`. Reader d1 is the default in both. Patches 0007..0009 are not in them.
- `BASALT_KV_DUMP=<dir>` turns the dump on. Unset or empty: no allocation, no extra kernel work. `BASALT_KV_DUMP_Q=from=<p>,every=<n>` picks the sampled query positions (default `from=1024,every=508`, at most 64).
- The prompt must start at position 0 with no prefix-cache hit and go through one prefill. Use a fresh process. Decode steps do not dump. Only full-attention visits dump (sliding-window visits are FP8 under `--kv nvfp4`).
- `BASALT_NVFP4_WRITER=<scale>[+<rot>]`, scale in `legacy|f6|mse`, rot in `r128|r16|r0`. Unset, empty or unknown: `legacy+r128`, the shipped writer. It is read once at process start: set it before the process starts and keep it for the whole run. A cache written by one variant must not be read by another (the rotation is in the keys).
- Parity binary options: `--writer <mode>` (repeatable), `--all-writers`, `--bench`, `--extended`. It sets `BASALT_NVFP4_READER=d1` itself (without overwriting) when `--writer` or `--all-writers` is given; the plan sets it anyway. It prints `kv nvfp4 writer parity: mode=<m> mismatches=<n> attn_max_rel=<x> hash=<h>`, `kv nvfp4 writer sse: mode=<m> synthetic ...` and with `--bench` `kv nvfp4 writer bench: mode=<m> rows=<n> us/call=<x>`.

## Preconditions (the orchestrator owns these)
- A GPU window agreed with the user. `qwen27b.service` holds `/run/arcane-gpu/5090.lock`; stopping and restarting it is the orchestrator's decision. Every GPU command below runs under `flock --exclusive --nonblock $LOCK`, which fails at once if the lock is held.
- Pack `/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt` and wikitext base `/home/celes/inkling-models/inkling2-bf16-base.kld` (both paths from `results/2026-11-27-kv-fp8-vs-nvfp4/q.sh`).
- Free VRAM: the card must be otherwise idle. The d1 end-to-end run had 27.84 GiB free and a KV pool of 34,816 positions at `--max-context 34816` (verified, `results/2026-11-27-d1-e2e/dec-d1-32768.txt`). Read the `KV pool` line of every engine log before trusting a long run.
- Free disk for the dump: at least 1.1 GB under `/home/celes/inkling-evidence/nvfp4-accuracy/`.
- Order matters: dump first (step 1) so the CPU analysis can run while the GPU window continues with steps 2 to 5.

## 0. Variables (host, repo checkout at `$REPO`)
```
DATE=$(date +%F)
OUT=/home/celes/inkling-evidence/nvfp4-accuracy/$DATE
DUMP=/home/celes/inkling-evidence/nvfp4-accuracy/dump32k
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
BASE=/home/celes/inkling-models/inkling2-bf16-base.kld
IQ=$REPO/tools/inkling2-quality/inkling2-quality
LOCK=/run/arcane-gpu/5090.lock
MAXCTX=267264      # 256K + 5,120; the SAME value for every teacher-forced run being compared (as in quality-run-plan.md)
mkdir -p $OUT
```
`$PY` is a python with `regex`, `jinja2` and `numpy`, taken from the inkling2-api wrapper text as in `quality-run-plan.md` section 2 (reads a file, runs nothing):
```
WRAP=$(nix build --builders "" .#wrappers --no-link --print-out-paths)/bin/inkling2-api
PY=$(grep -o '/nix/store/[^ ]*/bin/python' "$WRAP" | head -1)
$PY -c 'import regex, jinja2, numpy; print("ok")'
```

## Build (CPU, low priority, no GPU, no remote builders)
```
cd $REPO
KVDUMP_ROOT=$(nice -n 19 ionice -c3 nix build --builders "" --max-jobs 1 --cores 4 .#basalt-nvfp4kv-kvdump --no-link --print-out-paths)
WRITER_ROOT=$(nice -n 19 ionice -c3 nix build --builders "" --max-jobs 1 --cores 4 .#basalt-nvfp4kv-writer --no-link --print-out-paths)
WRITER_TESTS=$(nice -n 19 ionice -c3 nix build --builders "" --max-jobs 1 --cores 4 .#basalt-nvfp4kv-writer-tests --no-link --print-out-paths)
```
`$WRITER_ROOT` holds `bin/basalt` and `bin/basalt-bench`. `$WRITER_TESTS/bin` also holds `basalt`, `basalt-bench` and `inkling2_kv_nvfp4_parity` (verified by `ls` of the FEAT-002 store path `/nix/store/d6rsnv76xbqcijq6jqzp6v5xdrsac6m3-basalt-inkling2-nvfp4kv-writer-tests-0.5.7`; the parity binary was never run). The plain `basalt-nvfp4kv-writer` and `-kvdump` attrs were not built during FEAT-002 (only the `-tests` attrs were), so the first `nix build` of them compiles again; if you want to skip that, set `KVDUMP_ROOT` and `WRITER_ROOT` to the `-tests` outputs (kvdump-tests: `/nix/store/5jlnyv0jwaav5j2csxlxx9mfj9yay7r6-basalt-inkling2-nvfp4kv-kvdump-tests-0.5.7`), which contain the same `basalt` binaries. The parity binary only exists in the `-tests` outputs.
The CPU analysis needs `$PY` only (no GPU).

## 1. DUMP (GPU for the dump, then CPU analysis)
Build the prompt tokens on the CPU first. The harness has no subcommand that writes a token file: `run --dry-run` only hashes prompts and `calibrate` only counts. Its prompt builder is `iq.corpus.Corpus.filler` (the coding corpus, text from `tools/inkling2-quality/corpus`) with the exact tokenizer `iq.tokens.TokenCounter.create(basalt_root, model)`, the same pair `iq/tests/kld.py` `build_stream` uses. The engine's `--tokens-file` reads a comma-separated integer list (`src/program/cli/tokens.cpp` `parse_i64_list`). The one-shot CLI prefills `n-1` tokens of an `n`-token prompt and decodes from the last (verified: `batched prefill 32767 tokens` for a 32,768-token prompt, `results/2026-11-27-d1-e2e/dec-d1-32768.txt`), and only prefill dumps. So the file holds **32,769** tokens to give n_pos = 32,768. This snippet was written from reading the harness code and was not run (the exact tokenizer needs the pack):
```
PYTHONPATH=$REPO/tools/inkling2-quality $PY - <<EOF
import json
from iq import rng as rngmod, tokens
from iq.tests import kld
from iq.tests.common import corpus
counter = tokens.TokenCounter.create("$WRITER_ROOT", "$PACK", allow_approx=False)
N = 32769
bos = kld.bos_id(counter)
text, _ = corpus().filler(counter, int((N - 1) * 1.02) + 64, rngmod.rng(1234, "nvfp4-accuracy-dump", N, 0))
ids = [bos] + counter.encode(text)[:N - 1]
assert len(ids) == N
open("$OUT/prompt32k.tokens", "w").write(",".join(map(str, ids)))
EOF
sha256sum $OUT/prompt32k.tokens | tee $OUT/prompt32k.tokens.sha256
```
`$WRITER_ROOT` must ship `tools/tokenizer.py`; `calibrate` in `quality-run-plan.md` section 3 reports `approx=False` when it works. A failure here (missing `regex`, no `tools/`) is a stop: do not substitute random tokens, the dump must be coding text.
Dump (GPU), flags copied from `results/2026-11-27-kv-fp8-vs-nvfp4/sweep.sh` (`--model`, `--tokens-file`, `--kv`, `--max-context`, `--max-new`), `-n` replaced by the real `--max-new`:
```
rm -rf $DUMP; mkdir -p $DUMP
flock --exclusive --nonblock $LOCK env BASALT_KV_DUMP=$DUMP BASALT_NVFP4_READER=d1 \
  timeout 1200 $KVDUMP_ROOT/bin/basalt --model $PACK --tokens-file $OUT/prompt32k.tokens --kv nvfp4 \
  --max-context 36864 --max-new 1 2>&1 | grep -v "^T " | tee $OUT/dump-run.txt
du -b $DUMP/* | awk '{s+=$1} END {print s}'
cat $DUMP/manifest.json
```
`--max-context 36864` is the plan's value; if the engine reports a KV pool smaller than 32,770 positions, use 34816 (verified to fit, `d1-e2e`) and record it. `BASALT_NVFP4_WRITER` is left unset here: the dump holds the keys and values before any writer, so the writer does not matter, and unset keeps the run on the shipped writer.
Pass: exit 0; `batched prefill 32768 tokens` in the log; the sum of `du -b` over the files equals **1,078,247,680** (the files plus `manifest.json`; the manifest is a few hundred bytes more, so the sum is within 4 KiB above); `manifest.json` says `"n_pos": 32768` and `"n_visits": 8`; no warning about a later start. Stop on any other value: a different n_pos means the prefill length differs from 32,768 and the 1,078,247,680 figure does not apply (the tool reads n_pos from the manifest, so a shorter dump is still usable but record it).
CPU analysis (no lock, can run while the window continues):
```
nice -n 19 $PY $REPO/tools/nvfp4-accuracy/nvfp4_eval.py --dump $DUMP --out $OUT/offline 2>&1 | tee $OUT/offline.log
```
Output: `$OUT/offline/report.md` and `report.csv`. Wall time: estimate minutes per `mse` format per visit, about 1.5 GB of arrays held per visit; not measured on a real dump. Add formats with `--formats` (syntax `base[+r128|r16|r0][+v0|v128|v16]`; the defaults include `legacy`, `mse`, `f6`, `fp16scale`, `sidecar4`, `legacy+r16`, `legacy+r0`, `mse+r16`, `legacy+v128`, `legacy+v16`, `k8v4`; add `mse+r0` explicitly). Apply the thresholds in `nvfp4-accuracy.md` `What the offline tool decides` to the report. The mode list for steps 3 and 4 is `legacy f6 mse mse+r16 mse+r0` plus whatever the report ranks at the top.

## 2. Per-variant PARITY (GPU, seconds)
```
P=$WRITER_TESTS/bin/inkling2_kv_nvfp4_parity
flock --exclusive --nonblock $LOCK env BASALT_NVFP4_READER=d1 $P --all-writers --extended 2>&1 | tee $OUT/parity-all-writers.txt; echo "exit=${PIPESTATUS[0]}" >> $OUT/parity-all-writers.txt
flock --exclusive --nonblock $LOCK env BASALT_NVFP4_READER=d1 $P 2>&1 | tee $OUT/parity-default.txt; echo "exit=${PIPESTATUS[0]}" >> $OUT/parity-default.txt
```
(`PIPESTATUS` is bash; in zsh use `pipestatus[1]`.) Options and commands copied from `nvfp4-reader-test-plan.md` (parity per mode, `--extended`) and the patch's own usage text.
Pass: both exit 0 (77 = no CUDA device, 1 = failed check, 2 = bad usage); every `kv nvfp4 writer parity:` line has `mismatches=0`; `attn_max_rel` is under 0.05 (the tolerance in the patch, untested on hardware, so a miss is a finding, not proof of a bug); the default run (no arguments) prints the legacy lines, and its `hash=` values equal the d1 hashes in `results/2026-11-27-nvfp4-reader-d/parity-d1.txt`:
```
diff <(grep '^kv nvfp4 parity' $OUT/parity-default.txt) <(grep '^kv nvfp4 parity' $REPO/results/2026-11-27-nvfp4-reader-d/parity-d1.txt) && echo HASH-EQUAL
```
Stop: any `mismatches` above 0 (writer differs from the host reference) or a hash difference in the default run (the patch changed the default path: the series is wrong, stop the whole window and report).

## 3. Per-variant wikitext KLD (GPU, one engine start per mode)
Invocation copied from `results/2026-11-27-kv-fp8-vs-nvfp4/q.sh` (`basalt-bench --model PACK --quality 100 --kld-base BASE -- --kv nvfp4`):
```
cd $OUT
for MODE in legacy f6 mse mse+r16 mse+r0; do      # add the modes the offline report ranks
  flock --exclusive --nonblock $LOCK env BASALT_NVFP4_WRITER=$MODE BASALT_NVFP4_READER=d1 \
    $WRITER_ROOT/bin/basalt-bench --model $PACK --quality 100 --kld-base $BASE -- --kv nvfp4 > kld-wiki-$MODE.txt 2>&1
done
flock --exclusive --nonblock $LOCK $WRITER_ROOT/bin/basalt-bench --model $PACK --quality 100 --kld-base $BASE -- --kv fp8 > kld-wiki-fp8.txt 2>&1
grep -H "KLD mean\|same top-1" kld-wiki-*.txt
```
Each mode is a separate process, so the env var is read once per run. Runtime: about 140 s of quality chunks (verified: `137 s` in `results/2026-11-27-d1-e2e/kld-d1.txt`) plus load of a few seconds; about 3 min a mode (estimate).
Pass: the `legacy` line reads `KLD mean 0.00665` and `same top-1 96.43%` (verified: `kld-d1.txt` and `kld-patched-nvfp4.txt`). A different value means the patch changed the default path: stop and report; do not go on to step 4. Others are results, not pass/fail: record KLD mean, median, p99, top-1. The wikitext context is 512 tokens, so the metric sees only the near range (`nvfp4-accuracy.md`); do not read it as a depth result.

## 4. Per-variant teacher-forced KLD against fp8 (GPU, test 7)
Command shape copied from `quality-run-plan.md` section 4 (`run --profile full --kv ... --engine-bin ... --model ... --basalt-root ... --python $PY --max-context $MAXCTX --seed 1234 --out ...`) with `--tests kld --context 32K,128K,256K`. Each run is `quality-run-plan.md`'s raw-engine path for test 7: the harness starts `$ENGINE --serve ... --kv KV` itself.
Env: the harness starts the engine with `subprocess.Popen(self.cmd, ...)` and no `env=` argument (`iq/engine.py:128`), so the engine inherits the harness's environment. Export `BASALT_NVFP4_WRITER` and `BASALT_NVFP4_READER` in the shell that starts the harness (the `env` prefix below does that). The harness records only `BASALT_NVFP4_READER` in `run.json` (`ENV_KEYS` in `iq/runinfo.py`), not `BASALT_NVFP4_WRITER`, so the plan writes the mode into the `--out` directory name and into `$OUT/tf-$MODE/env.txt`. Use one `--out` per mode: a rerun with the same `--out` resumes and a run signature that omits the writer would be mixed up.
```
ENGINE=$WRITER_ROOT/bin/basalt
KLDARGS="--profile full --tests kld --context 32K,128K,256K --engine-bin $ENGINE --model $PACK --basalt-root $WRITER_ROOT --python $PY --max-context $MAXCTX --seed 1234"
# fp8 baseline once, and the fp8-vs-fp8 rerun for the noise floor (identical seed, MAXCTX and engine)
flock --exclusive --nonblock $LOCK $PY $IQ run --kv fp8 $KLDARGS --out $OUT/tf-fp8
flock --exclusive --nonblock $LOCK $PY $IQ run --kv fp8 $KLDARGS --out $OUT/tf-fp8-rerun
for MODE in legacy f6 mse mse+r16 mse+r0; do
  mkdir -p $OUT/tf-$MODE; echo "BASALT_NVFP4_WRITER=$MODE BASALT_NVFP4_READER=d1" > $OUT/tf-$MODE/env.txt
  flock --exclusive --nonblock $LOCK env BASALT_NVFP4_WRITER=$MODE BASALT_NVFP4_READER=d1 \
    $PY $IQ run --kv nvfp4 $KLDARGS --out $OUT/tf-$MODE
  $PY $IQ compare $OUT/tf-fp8 $OUT/tf-$MODE --floor $OUT/tf-fp8-rerun --out $OUT/compare-tf-$MODE
done
```
`$IQ run` writes `results.json` after every stream and a rerun resumes; `compare` is a CPU command. Whether `compare` accepts runs that contain only test 7 is not exercised: if it refuses, read `kld/` rows and `results.json` of each run directly (the per-context KLD and top-1 are in `results.json`) and report that. Use the same `--max-context` for fp8 and every variant: `compare` refuses otherwise. The 256K stream needs a KV pool of at least 262,144 positions: read the `KV pool` line of `engine.log`; a `capacity_refused` entry is a stop for that run (free the card), not a result.
Baseline to compare with (verified, `results/2026-11-27-quality-full/compare/compare.md`, the shipped writer): NVFP4 against fp8, KLD 0.00636 / 0.00862 / 0.00509 / 0.01002 and top-1 0.9883 / 0.9844 / 0.9873 / 0.9886 at 32K / 64K / 128K / 256K; the fp8 rerun floor was 0.00000 at every context, so any non-zero fp8-vs-fp8 value now means something is not deterministic and the whole comparison is suspect. The `legacy` run here must come near the 32K / 128K / 256K values above (a large difference means this build or window differs from that run: stop and find out). Runtime: not measured for test 7 alone (estimate: prefill 262,143 tokens takes about 35 s on this engine, verified `d1-e2e`, plus 3,072 teacher-forced decode steps per stream at about 10 ms each, so a few minutes a stream and about 10 to 15 min a format for three contexts; estimate).

## 5. KERNEL BENCH (GPU)
Writer encode time per mode, and a check that the reader time is unchanged (the readers are not touched):
```
flock --exclusive --nonblock $LOCK env BASALT_NVFP4_READER=d1 $P --bench --writer legacy --writer mse --writer f6 2>&1 | tee $OUT/bench-writers.txt
grep "kv nvfp4 writer bench" $OUT/bench-writers.txt
grep "depth 262144 nvfp4  8 rows" $OUT/bench-writers.txt
```
The `legacy` encode line should be close to `kv_nvfp4_parity bench: rows=4096 us/call=3.261` (verified, `results/2026-11-27-nvfp4-reader-d/bench-d1-1.txt`; that is the old writer-only bench line, a different harness, compare only the order of magnitude). The reader line at depth 262,144 with 8 rows should match the d1 figure recorded in `docs/kv-precision.md` (340 us at 262,144, verified: runs 340 / 342 / 342); a difference above run-to-run noise (two points) means a reader changed, stop. Repeat the bench three times (`bench-writers-1..3.txt`) as the d1 bench did.
Engine-level verify ms per window, same random-token prompts as `results/2026-11-27-d1-e2e` and the loop of `results/2026-11-27-kv-fp8-vs-nvfp4/sweep.sh` (the prompt files `p32k.ids` and `p262144.ids` live in `/home/celes/inkling-evidence/kv`, where `sweep.sh` ran; the d1-e2e run used the same files):
```
for MODE in legacy mse; do          # mse, or the best mode of steps 3 and 4, against legacy
  for D in 32768 262144; do
    F=/home/celes/inkling-evidence/kv/p$D.ids; [ $D = 32768 ] && F=/home/celes/inkling-evidence/kv/p32k.ids
    flock --exclusive --nonblock $LOCK env BASALT_NVFP4_WRITER=$MODE BASALT_NVFP4_READER=d1 \
      timeout 1200 $WRITER_ROOT/bin/basalt --model $PACK --tokens-file $F --kv nvfp4 --max-context $((D+2048)) --max-new 128 2>&1 \
      | grep -v "^T " > $OUT/dec-$MODE-$D.txt
  done
done
grep -H "verify\|batched prefill" $OUT/dec-*.txt
```
Reference (verified, `d1-e2e`): d1 verify 9.23 ms per window at 32,768 and 11.60 ms at 262,144; prefill 1,848 ms and 34,614 ms. The decode writes a few rows a layer, so a scale search should change the verify time by well under the run-to-run spread; the prefill time includes the writer on every row of every full visit and is the more sensitive number. Pass: `mse` verify within 3 % of `legacy` at both depths and prefill within 5 % (proposed thresholds; estimate-based). A larger difference is a finding to report, not a stop. The search code is on the fused decode kernel's writer path, so ptxas register and spill figures may have changed: collect `cuobjdump --dump-resource-usage` on the binary if the verify time moves (not collected at build time).
Wall time of step 5: about 5 min for the parity bench runs and about 10 min for the four engine runs (estimate; the d1-e2e 262K run needed about 35 s of prefill plus load).

## Re-run after patch 0012 (writer rotation fix; nothing in this section has run)
Patch 0012 fixes the prompt-path key and value store (`nvfp4-accuracy.md`, "Correction"). The r0/r16 rows and the f6/mse rows of the earlier GPU result must be redone on the fixed build. Attrs: `basalt-nvfp4kv-writerfix` and `basalt-nvfp4kv-writerfix-tests` (patches 0001..0006, 0010, 0011, 0012). Build as in "Build" with these names; set `WRITERFIX_ROOT` and `WRITERFIX_TESTS` from `nix build ... --no-link --print-out-paths`. The host build of the `-tests` attr passed `ctest -L cpu` (94 of 94); the parity binary was built and not run.
1. Parity: `flock --exclusive --nonblock $LOCK env BASALT_NVFP4_READER=d1 $WRITERFIX_TESTS/bin/inkling2_kv_nvfp4_parity --all-writers --extended`, then the same without arguments. Pass: exit 0; every `kv nvfp4 writer parity:` line has `mismatches=0`; every `kv nvfp4 prepare parity:` line (two a mode, `path=prompt` and `path=decode`) has `k_bytes_equal=1 q_equal=1`, `v_diff` at most 0.01 and `e2e_rel` at most 2 x `ref_e2e_rel` + 0.001. The default run's `hash=` values must still equal the d1 hashes of `results/2026-11-27-nvfp4-reader-d/parity-d1.txt` (the default writer's bytes are unchanged).
2. Wikitext KLD for the 9 modes (`legacy`, `f6`, `mse`, each with `+r128`, `+r16`, `+r0`) as in step 3, with `$WRITERFIX_ROOT` as the engine. Legacy+r128 must still read 0.00665 / 96.43%.
3. Teacher-forced KLD at 32K, 128K, 256K as in step 4 for `legacy`, `f6`, `mse`, `legacy+r16` and `mse+r16`.
Only after these may the f6 recommendation or any r0/r16 conclusion be stated. Every number is a hypothesis until measured.
## Estimated wall time of the window (estimate, none of it measured for these patches)
| Step | Time | Note |
|---|---|---|
| Build (CPU, before the window) | about 40 to 60 min | the FEAT-002 host builds took that order; not part of the window |
| 1 dump | about 3 min GPU | prefill 32K about 2 s plus engine load and the dump write of 1.0 GiB; CPU analysis runs after, several minutes to an hour |
| 2 parity | about 1 min | |
| 3 wikitext KLD | about 3 min a mode, 6 runs about 20 min | |
| 4 teacher-forced KLD | about 10 to 15 min a format, 7 runs about 1.5 to 2 h | |
| 5 kernel bench | about 15 min | |

## Pass and stop summary
| Step | Pass | Stop (do not go on) |
|---|---|---|
| 1 | exit 0, n_pos 32768, dump 1,078,247,680 B plus manifest | tokenizer not exact, engine refuses the pool, n_pos wrong |
| 2 | exit 0, all `mismatches=0`, default hashes equal d1's | any mismatch, a default hash that moved |
| 3 | `legacy` reproduces KLD 0.00665 and top-1 96.43 % | `legacy` differs |
| 4 | fp8 rerun floor is 0 and `legacy` is near the 0.00636 / 0.00509 / 0.01002 baseline | floor non-zero, `capacity_refused`, `legacy` far from baseline |
| 5 | reader 340 us at 262,144 unchanged, verify/prefill within the proposed thresholds | reader time changed |

## Results to record
Fill after the window. Empty cells mean not measured.
| Mode (`BASALT_NVFP4_WRITER`) | writer `us/call` (step 5) | wikitext KLD mean / top-1 (step 3) | teacher-forced KLD at 32K / 128K / 256K vs fp8 (step 4) | verify ms 32K / 262K (step 5) | offline median output error vs legacy (step 1) | writer parity mismatches (step 2) |
|---|---|---|---|---|---|---|
| fp8 (reference) | n/a | | 0 (floor) | | n/a | n/a |
| legacy | | 0.00665 / 96.43 % expected | | 9.23 / 11.60 expected | 0 | |
| f6 | | | | | | |
| mse | | | | | | |
| mse+r16 | | | | | | |
| mse+r0 | | | | | | |
Keep `$OUT` whole (`dump-run.txt`, `prompt32k.tokens.sha256`, `offline/`, `parity-*.txt`, `kld-wiki-*.txt`, `tf-*`, `compare-tf-*`, `bench-*`, `dec-*`) and copy it to `results/<date>-nvfp4-accuracy/` in the repo (not the 1 GiB dump itself). **Nothing in this plan has run on a GPU** until those files exist.
