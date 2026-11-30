# RATFIRE II: A-mse + int8 drafter KV at 4 x 262,144 (2026-11-30 04:35-05:32 PST)

Configuration "A1M": pack `ratfire2-A-mse-allnvfp4-dspark.basalt` (sha256 `d50b49d0...5599796`), engine `basalt-ratfire-dkv` (production `basalt-ratfire-spec` + patch 0042), `BASALT_DSPARK_KV=int8`, `--kv nvfp4 --parallel 4 --max-context 262144`, all other production flags and RATFIRE environment unchanged. Raw: `results/ratfire2/window-6/`, native reference `results/ratfire2/quality-3/N/`.

## Time accounting
- Native quality reference: run against live production, 1,361 s, **no downtime**.
- A1M window: 1,774 s with production replaced by the experiment (two swaps, one restore of 6 s, verified healthy and identity-equal).

## 1. Allocation and execution at 4 x 256 Ki
- Server reported `slots 4 x up to 262144 ctx`, `/health` `max_context 262144`.
- Load probe `4x256Ki homog:coding`: four concurrent 157,126-157,430-token prompts (629,000 positions live at once), 4/4 ok, 0 errors. Concurrent prefill 47.96 s for all four (13.1k tok/s aggregate); generation of 284-512 tokens per stream after that. All experts on the GPU.
- Not yet run: all four slots filled to about 250k each (1M positions live). The pool is sized for it (probe in doc 08); execution at that depth is untested.

## 2. Checkpoint / prefix-restore parity with the int8 drafter cache
`ratfire-ckpt-parity.py --mode msgs` (agent turn whose last message's environment block is rewritten), cold on one fresh engine, warm on a second fresh engine: 23,186-token prompt, warm reused 21,329 cached tokens, reply **IDENTICAL** (greedy, 96 tokens). Drafter-cache cells survive save/restore in int8.

## 3. Targeted quality screen (inkling2-quality, profile full2 tests needle, crossfile, toolcall, codeedit at 32K and 128K; development split, seed 101; greedy; endpoint mode with the server's own tokenizer)
| test | native (production) | A1M | paired discordant (worse/better) |
|---|---|---|---|
| needle (n=30) | 93.3% | 93.3% | 1/1 |
| crossfile (n=80) | 98.8% | 97.5% | 2/1 |
| toolcall (n=60) | 80.0% | 78.3% | 3/2 |
| codeedit (n=30) | 100.0% | 100.0% | 0/0 |
Harness gates (`inkling2-quality compare`, `results/ratfire2/window-6/compare-N-vs-A`): G1 composite -1.00 pp (lower bound -3.57, need >= -5) pass; every G2 test pass; finish=length 0/0 pass; instruction adherence pass; **semantic tool-call validity and unintended-modification rate INCONCLUSIVE** (n too small to exclude a 5 pp loss: tool-call -1.67 pp, CI -8.3..+5.0; unintended modification +3.3 pp, CI -6.7..+13.3). Overall verdict INCONCLUSIVE, which the harness uses for "no significant loss, but not shown absent".
- Native ran at 4 x 163,840 on `basalt-ratfire-spec`, A1M at 4 x 262,144 on the dkv build; prompts are identical (same hashes, same tokenizer), requests serial, so slot count does not enter.
- **256K needle not tested:** all three 256K items were `capacity_refused` (prompt plus answer room exceeds 262,144). Needs the needle builder sized below the slot or a 1M single-slot run.

## Reading
A1M is the first candidate that reaches the primary capacity target (1,048,576 positions, 4 slots of 256 Ki, all experts resident) with: KLD 0.0082 vs 0.0066, wikitext top-1 96.0% vs 96.5%, no measurable throughput loss at 16 Ki or 64-128 Ki, identical checkpoint parity, and a targeted screen within 2 pp of native on every test. The tool-call and code-edit-safety gates are not resolved at this sample size; they need the larger qualification split before any production decision.

## Correction (2026-11-30 ~10:00): A1M's four-slot pool is 983,040 positions, not 1,048,576
The engine log of the A1M runs reads `KV pool: 11605 MiB, 983040 positions across the 4 slots (245760 a slot when all are full; one slot can reach 262144)`. The 1,048,576 figure in doc 08 came from a one-slot probe; four slots spend about 816 MiB of the pool on their own rings. So A1M guarantees 4 x 245,760 (the "balanced compressed" profile), and 262,144 only for a slot while others are smaller. The 4 x 157k load probe stayed within the guaranteed size.
