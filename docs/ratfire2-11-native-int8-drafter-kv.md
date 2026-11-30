# RATFIRE II: native pack + int8 drafter KV ("NDKV", 2026-11-30 09:48-09:57 PST)

Configuration: production native pack, engine `basalt-ratfire-dkv` (production `basalt-ratfire-spec` + patch 0042), `BASALT_DSPARK_KV=int8`, `--parallel 4 --max-context 221184`, all other production flags and RATFIRE environment unchanged. One window, 503 s, restored and verified. Raw: `results/ratfire2/window-8/`, `results/ratfire2/kvprobe-3/`.

## Capacity (engine readout)
| config | KV pool | positions |
|---|---|---|
| production (fp16 drafter KV), 1 slot at 1M requested | 10,597 MiB | 773,324 |
| NDKV, 1 slot at 1M requested | 10,597 MiB | 897,843 |
| NDKV, 4 slots at 221,184 | 9,781 MiB | **825,752 (206,438 a slot when all four are full)** |
Four slots cost 816 MiB of pool for their own rings (0.49 GiB slot state plus spare). So the guaranteed 4-slot size is about 206k a slot (+26% over today's 163,840), and 221,184 is reachable by one slot while the others are smaller. A deployable all-full profile is 4 x 204,800 (200 Ki, 819,200 positions); not started as such.

## Correctness and quality (target model unchanged)
- Greedy 16 Ki fixtures: 29 of 30 replies byte-identical to production N1 (the usual batch-composition near tie).
- Qualification code-edit set (the set A1M failed): 30/30 correct, and **all 30 answers byte-identical to production's** run of the same prompts.
- Checkpoint / prefix parity (agent turn, 21,329 of 23,186 tokens restored): IDENTICAL.
## Speed
16 Ki aggregate tok/s 333 / 322 / 578 / 638 (production N1 332 / 313 / 579 / 642). 4 x 216 Ki coding (four concurrent 132.7k-token prompts, 531k positions live): 4/4 ok, concurrent prefill 38.8 s.

## Reading
NDKV gives +26% guaranteed context per slot (4 x 206k vs 4 x 164k) with the target distribution exactly native, no measured speed loss and identical code-edit answers. It is a pure engine change (7 lines, patch 0042), no new model file. It does not reach 4 x 256 Ki; only a target change does (A1M), and A1M regressed on code edits.
