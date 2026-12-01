# Project Inkling, RATFIRE Stampede: status for the orchestrating model (2026-11-30 ~20:15 PST)
Supersedes `docs/status-2026-11-30-stampede-p0.md` for what is ready; details in `docs/ratfire4-02-stampede.md`.
## State
- Production: system-483, `inkling2-rtx` on 127.0.0.1:18081 (engine `...-ratfire-dkv4`), restored and active. Nothing deployed.
- Ready, not deployed: `basalt-ratfire-pool` = dkv4 + 0048-0053, `/nix/store/q5vhxnhi63gi3ia8jndrkldpybz4488c-basalt-inkling2-ratfire-pool-0.5.7`;
  profile `nvfp4f6-6x256k-af6-pool`, recommended with `conversationCacheMiB = 32768`. Rollback system-483.
- Test loop as before; new host scripts `/root/rf5-serve.sh` (rf4-serve + `EXTRA` engine flags) and `/root/prof-serve.sh`
  (engine under nsys). Profilers: nsys/ncu store paths GC-rooted at `/root/prof/gcroots`.
## Done
- P0.1 fixed: 0050 (size check by position), 0052 (checkpoint pool keeps turn ends). Pressure A/B: 3.01M -> 0.53-0.80M prompt
  tokens re-read, 28 -> 0 size failures; restored continuations identical to uninterrupted at 100k and 250k.
- Graph cache hardened (0053); near-capacity 4 x ~258k ok, 72/72 mixed requests ok, no throughput regression.
- P1 profiler back (it was only off PATH). P1.1 profile: experts 42-56%, decode attention 13-25%, glue ~17% of verify-window wall.
- P2: depth/calibration headroom <= 5% (exact replay on a fixed-depth trace); a perfect drafter would give +78%.
- P3: needs one content-free measurement (rank of the target's token in the drafter's distribution at the rejection) first.
- P4: concrete proposal (tap sampling, 2M tokens, LoRA/projection KD, ~1 h on the Mac's GPU, expected +9-22% committed/window).
- Docs: 0048-only row corrected (1,042,020 cannot hold four full 262,144 contexts); four exact reservations fit arithmetically in
  1,081,296, executed probe was ~258,300 + 512; pool depends on VRAM free at start.
## Needs the user
1. Deploy the pool engine (and `conversationCacheMiB`)? 2. Apply the OmniRoute correction (262,144 combos, 245,760 input limit) on
the production instance? 3. Enable `--draft-log` on production for real-traffic speculation data? 4. Authorize the tap-collection
patch and drafter training (P4)?
## Next engineering, in measured order
P5 expert dataflow, P8 decode attention (`attn_nvfp4_d_kernel`), P6 glue; then live-state rollback for tail-divergent prompts.
