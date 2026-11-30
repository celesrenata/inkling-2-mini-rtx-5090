# RATFIRE II: six oversubscribed slots of 262,144 (A-f6, int8 drafter KV; 2026-11-30 12:54-13:01 PST)

Window 369 s on the production port (restored to the deployed A-f6 4 x 245,760 configuration, verified). Raw: `results/ratfire2/a6/`. Note: a real client request (8k-token prompts, 12:52) arrived two minutes before the window; the idle guard was overridden (FORCE=1), no foreign request is visible in the journal during the window.

## Pool
`--parallel 6 --max-context 262144`: `KV pool: 11354 MiB, 958416 positions across the 6 slots (159736 a slot when all are full; one slot can reach 262144)`. Two more slots cost 251 MiB of pool (125.7 MiB each). Configured total 6 x 262,144 = 1,572,864 against 958,416 available: 1.64x oversubscribed.

## How the engine handles running out (source: `serve/session_engine.cpp next_batch_window`, `inkling2/session.cpp` grow)
A slot whose next window cannot be backed sits out the round ("waits for room") while the others run; an idle slot's cached conversation is moved VRAM -> RAM to make room (about 0.2-1.2 s for a 183k-token conversation, 2.3-4.9 GB); if every running slot waits, the newest request ends with finish `room` and its conversation stays cached. A prompt with no room at all is refused for that request while the engine serves on.

## Measured
| test | result |
|---|---|
| 16 Ki fixtures, 4 vs 6 concurrent | coding 592 -> 684 tok/s aggregate (+16%), struct 662 -> 769 (+16%); 66/66 ok |
| 6 x 153.6k-token sessions at once (922k positions, fits) | 6/6 ok, concurrent prefill 70 s, completion 74.6-75.4 s |
| 6 x 183.4k at once (1.10M positions wanted, **overflow**) | 6/6 ok, 0 errors, no `room` endings; prefill 73.8-92.5 s (one request waited for a slot), completions 186-218 s instead of about 80 s: slots waited and idle conversations moved to RAM and back |

## Reading
Six slots at 262,144 is safe on this engine: overflow degrades latency (here about 2.5x on the worst case of six concurrent 183k sessions), it does not fail requests. In the normal case (sessions well below about 160k each) nothing waits and aggregate throughput at 16 Ki is 16% higher than with four slots. Cost: the guarantee when all six are full drops to 159,736 per slot (4-slot A-f6: 245,760), and any single slot can still reach 262,144.
