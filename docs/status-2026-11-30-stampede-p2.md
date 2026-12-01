# Project Inkling, RATFIRE Stampede: status for the orchestrating model (2026-11-30 ~22:00 PST)
Supersedes `docs/status-2026-11-30-stampede-p1.md`. Details: `docs/ratfire4-02-stampede.md` (P0.1-P4), `docs/ratfire4-03-kernels.md`
(P5/P6/P8), `docs/ratfire4-01-million-positions.md` (capacity, corrected). Repo branch `ratfire3-dspark-nvfp4`, local commits
`a6665d6` .. `9d0c8d5` on top of `fbd29b5`, unpublished. `README.md` has unrelated uncommitted user edits: leave them.

## 1. State
- Production: NixOS system-483, `inkling2-rtx` active on 127.0.0.1:18081 (engine `/nix/store/y38klx14...-basalt-inkling2-ratfire-dkv4-0.5.7`,
  profile `nvfp4f6-6x256k-af6-dkv4`, conversation cache off). Rollback system-482. Nothing deployed this session.
- Ready, not deployed: `basalt-ratfire-pool` = dkv4 + 0048-0054 + 0057,
  `/nix/store/zsxkpa05170qvnk6ld3pxyx8f1g5cabk-basalt-inkling2-ratfire-pool-0.5.7`; profile `nvfp4f6-6x256k-af6-pool` in
  `nix/module.nix`, recommended with `conversationCacheMiB = 32768`. Deployment needs the user.
- Experimental only: `basalt-ratfire-xtt(-tests)` = pool + 0055 (tiled experts) + 0056 (attention stealing). Both closed; do not deploy.
- Host esnixi (RTX 5090, driver 620.70.06). The orchestrator runs on a Mac (no GPU); everything GPU goes over `ssh esnixi` / `ssh root@esnixi`.

## 2. Patches added this session (source tree `/home/celes/ratfire3/src` on esnixi, commits on top of 0049; files in `patches/`)
| patch | status | what |
|---|---|---|
| 0050 | in pool | parked-state restore: size check by the position's real running-state size, not full ring capacity |
| 0051 | in pool | content-free log lines for park/restore (checkpoint counts) |
| 0052 | in pool | shared checkpoint pool evicts periodic checkpoints first, keeps turn ends, chain ends, roots |
| 0053 | in pool | graph cache: evict before instantiate (before capture begins), node-bounded byte measure, OOM retry |
| 0054 | in pool | `BASALT_STALL_S` (watchdog limit, 0 = off) for Nsight Compute replay |
| 0057 | in pool | `ctrl_down_wide_kernel` 4x8 blocks (23.0 -> 9.1 us a call, same bits); `BASALT_CTRL_WIDE` picks others |
| 0055 | closed | tiled NVFP4 expert layout `BASALT_XT_TILED=1`: bitwise parity, only 2-4% kernel gain, prefill not ported |
| 0056 | closed | d1 attention work-stealing `BASALT_ATTN_STEAL=1`: same bits, no gain |

## 3. Results that matter
- P0.1 parked restore (fixed): system-483 failed every RAM restore whose image carried an early checkpoint (always the system-prompt
  root). Pressure A/B, same pool: 28 -> 0 failures, 3.01M -> 0.80M prompt tokens re-read, TTFT p50 12.3 -> 6.2 s. Restored
  continuations hash-identical to uninterrupted at 100k and 250k (250k turn 2: 24.7 s -> 3.2 s with 0052).
- Production log (16 h): 778 conversations "displaced ... (dropped)" because the RAM conversation cache is off; enabling it is config.
- Capacity (closed workstream): pool 1,081,296 positions at 13.1 GB free after load; varies with desktop VRAM at start. 4 x 262,144
  fits arithmetically; the executed probe was ~258,300 input + 512 output; six full contexts do not fit (~180k each). 0048-only
  1,042,020 cannot hold four full contexts (doc corrected). Near-capacity re-check with 0053: 4/4 ok, >= 1,474 MiB free.
- Critical path (PDL-corrected, verify windows): experts 44-56%, decode attention 13-25% (rises with depth and slots), dense Q8 ~12.5%,
  glue 10.5-12.4%, routing 2-7%. GPU 100% busy inside windows; 5-9% idle between.
- Experts in-model: gate_up 77%, down 54% of DRAM peak (ncu). Access pattern is no longer the limit; call size (~20 experts/visit)
  and the down's short K are. Attention d1: 61% of peak, bounded by the 80 B NVFP4 cache rows (format closed).
- Speculation (P2, exact replay on a fixed-depth trace): depth/calibration policies within +0.4% of the current rule; oracle depth
  +4.7%; perfect drafter +78% committed tokens per ms. Drafter is overconfident (0.98 -> 0.85 actual). Batch window cost
  7.35 ms + 0.138 ms/row + 1.26 ms/slot; solo ~4.6 ms + 0.63 ms/row.
- P3 tree verification: closed unless a new content-free measurement (rank of the target's token in the drafter's distribution at
  the first rejection) shows q >= 0.5.
- P4 drafter proposal (not started): sample tap features (4 x 2,304 per token) + target top-20 logits during serving to a local
  0700 dir; 2M train / 0.25M dev / 0.25M holdout tokens by conversation; KD on input projection, then Markov head, then LoRA r16;
  ~1 h on the Mac's GPU (MLX); expected +9-22% committed per window if per-draft acceptance rises 3-7 points.
- Throughput reference (private port, synthetic load tool, 2 turns, 2,048 out): 1 stream ~440-500 tok/s, 6 streams ~900-990 tok/s.
  Not comparable to the earlier 350/606 (different load). The load tool's synthetic text is easier to draft than real traffic
  (committed 0.80-0.90 per row): absolute tok/s are not real-traffic figures.

## 4. Decisions waiting for the user
1. Deploy the pool engine (+ `conversationCacheMiB = 32768`)? Rollback system-483.
2. OmniRoute (production instance over the WireGuard tunnel, not reachable from the Mac): combos `experimental/inkling(-code)`
   still 163,840; custom model `vllm/inkling-2-mini` input 147,456 / output 16,384. Minimal fix: 262,144; input 245,760; output 16,384.
3. `--draft-log` on production for real-traffic speculation data (content-free)?
4. P4: tap-collection patch and drafter training (training off the 5090 needs no GPU-hours; one A/B ~10 min of the card)?
The user's last steer: keep going on expert kernels, attention, glue; recommendation given: move to P4 next, or a fused
gate_up+down kernel per visit (expected a few percent).

## 5. How to work on the host (learned the hard way)
- Build: edit `/home/celes/ratfire3/src`, commit, `git format-patch -1 --start-number NN -o /tmp/pNN`, copy into `patches/`, add to
  `nix/kivi.nix` (`patchPick`), `rsync -a --exclude .git --exclude .worktrees --exclude results ./ esnixi:/home/celes/ratfire3/repo/`,
  then `nix build "path:.#<attr>" -o /home/celes/ratfire3/result-<name>` on esnixi (builds on gremlin-1, ~2 min). Use `-o` (not
  `--no-link`): an unlinked output may not be present on esnixi. rsync does not delete: a renamed patch leaves the old file in
  `repo/patches` and both get applied (happened with 0057); delete stale files on the host.
- Test binaries: attr `basalt-ratfire-xtt-tests` ships `inkling2_experts_parity` (`--bench`, `XT_BENCH_BLOBS=128` for cold weights,
  `XT_BENCH_ROWS=2,5,16`), `inkling2_kv_nvfp4_parity`, `inkling2_kernels_parity`, `inkling2_prompt_parity`. The kv parity's
  "kivi5 rollback" check is flaky; timing lines differ run to run.
- Servers (all as root on esnixi; stop `inkling2-rtx` first, `systemctl start inkling2-rtx` after; leave port 18099 alone; never
  benchmark on 18081, OmniRoute sends real traffic there):
  - `/root/rf5-serve.sh start <tag> <engine> K=V ...` (private 18177; `EXTRA='--vram-reserve-mib N --conversation-cache-mib M'`).
  - `/root/prof-serve.sh up|cap <name> <s>|down` (engine under nsys; sqlite in `/var/lib/inkling2-rtx/prof/`).
  - `/root/ncu-serve.sh up <tag> <engine> <regex> <skip> <count> BASALT_STALL_S=0 ...` (runs as root; report `/root/prof/<tag>.ncu-repz`).
  - Engine binaries must be /nix/store paths (user vllm cannot read /home/celes).
  - Profilers: nsys `/nix/store/sas94gbh...-nsight_systems-2026.3.2.476/target-linux-x64/nsys`, ncu
    `/nix/store/06y381q4...-nsight_compute-2026.3.1.2/bin/ncu`, GC roots `/root/prof/gcroots`.
- Mac-side tools (`tools/ratfire4/`): `ab-private.sh` (paired A/B, REF/CAND/HOST env), `park-ab.sh`, `park-restore.py`
  (deterministic fixed-text two-turn probe), `multi-hash.py` (N concurrent fixed-text replies), `prof-run.sh`, `prof-critical.py`
  (`--end` for PDL-correct attribution), `xt-bw.py`, `kern-ab.sh`, `spec-yield.py`, `spec-policy.py`. Tunnel for 18177:
  `ssh -f -N -L 18177:127.0.0.1:18177 esnixi`.
- Measurement cautions: kernels use PDL, so raw kernel spans overlap (use end attribution); six-stream greedy output is not
  run-to-run identical (batch composition is timing-dependent), compare against the baseline's own variation; run-to-run spread of
  aggregate tok/s is 5-12%, use A B B A B A and do not claim < ~5% as established.

## 6. Next engineering, in measured order
1. P4 drafter specialization (largest measured headroom) - needs decision 4.
2. Experts: one kernel per visit for gate_up + down (per-expert counters), or a whole-K down tile for small calls.
3. Live-state rollback (resume a few tokens behind the live end) for tail-divergent prompts; P3 rank measurement if trees reopen.
