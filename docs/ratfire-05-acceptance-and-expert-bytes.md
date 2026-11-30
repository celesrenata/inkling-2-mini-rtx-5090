# RATFIRE 05: draft acceptance under concurrency; expert-kernel byte accounting (open)

## Draft acceptance (item 2)
Source: engine done lines in the journal for the fixed-prompt run `results/ratfire-spec-8` (run id rfspec, greedy, spec default 16).

| cell | tokens per window | mean acceptance | per-stream tok/s |
|---|---|---|---|
| 1x coding | 2.89 | 61% | 377 |
| 1x struct | 2.95 | 83% | 389 |
| 4x coding | 2.98 | 61% | 176 |
| 4x struct | 2.73 | 79% | 189 |

- Acceptance and tokens per window do not fall with concurrency. The per-stream slowdown at 4 streams is all window cost (docs 03/04).
- The load tool's `server_timings.draft_n` / `draft_n_accepted` cover only part of a reply (1.4 tokens per window vs the engine's 2.9); use the engine's done lines.
- Prompt lookup is already on (`--suffix-draft` default 3; that is why the window cap is 16). `/metrics` `engine.lookup: 0` is not the lookup switch.
- `--draft-experts` is not an Inkling flag (the engine refuses it: two failed starts, about 10 min of downtime because the set script waited 300 s; it now fails fast). Inkling's DSpark drafter is three dense layers, so no expert-subset knob exists.
- Remaining levers need real work: retrain or fine-tune the drafter on production-like coding traces (target outputs unchanged), or token-tree verification (several candidates at uncertain positions; needs the drafter's top-k and tree attention masks in the verify window). Neither is a config change.

## Expert kernel bytes (item 3, open)
From `expert_tile.cuh`: NVFP4 weight row = K/64 x 36 B (gate_up K 2304: 1,296 B; down K 1152: 648 B); a work item is ROWS=64 weight rows x up to TT=8 entries over the whole K. Experts on the card: 14.59 GiB over 3,072 (24 layers x 128), about 4.9 MiB each.
- The 4-stream ncu capture gives 1.19 TB/s x 97.6 us = about 116 MB of DRAM traffic per gate_up call, grid 3,888.
- If every grid item were a distinct 64-row slice of a distinct expert's 2,304 gate_up rows, the call would need 108 experts x 2.99 MB = 323 MB, which does not fit the measured traffic. So the grid-to-expert mapping (`plan_of`, item order, whether items share a weight slice across entry tiles) has to be read before any kernel redesign. Until then the "85% of peak gives 8%" estimate in doc 04 has no firm byte basis.
- First step for a redesign: count unique experts per call from the router output, i.e. useful bytes per call, and compare with the ncu DRAM bytes. The result separates bandwidth efficiency from overfetch: the 72 B pieces straddle 32 B sectors, and the L2 hit rate is 34%.
