# Benchmark plan

Status: plan only. No benchmark has been run, and this repo contains no performance numbers. All runs need the GPU and need user authorization (see `next-steps.md`). Tool names refer to upstream scripts classified in `inheritance-matrix.md` section 6.

## Principles

- Record every run: git revs of this repo and the pinned Basalt, pack file and sha, `--kv` mode, `--spec` settings, max context, concurrency, driver version, GPU clocks and power, host RAM free, and the exact argv. Use Granite's baseline-manifest idea (record argv, exit code, duration, refuse placeholders; `benchmarks/baseline.example.json`).
- Report raw repetitions, not best-of. Report medians and spread.
- Stop the Qwen service for a test window only with user approval. Record that the host was otherwise quiet.
- Compare engine configurations at equal quality. A throughput gain that fails a quality gate does not count.
- Use the real tokenizer for token counts. Qwen's filler scripts count tokens approximately (`bench_agentic.py:64-73`).

## Axes

### 1. Cold vs warm

- Cold: first request after service start (weights, graphs, expert cache not warm), and first request on a unique long prompt with no prefix reuse.
- Warm: repeated turns with a shared prefix, measuring time to first token and prefix reuse. Base: Qwen `bench_agentic.py` `agent` and `longctx` scenarios.
- Expert residency: Basalt promotes hot experts to the card over time. Record decode speed against time since start until it settles.
- Correctness property: a warm (cached) run produces the same greedy tokens as a cold run (Qwen `prefix_cache_test.py` idea over HTTP at temperature 0).
- Gap: a prefix-cache hit indicator from our server. Qwen reads `/metrics`; Basalt's `basalt_*` metric names need mapping.

### 2. Context sweep, 1K to 1M

- Points: 1K, 4K, 16K, 64K, 128K, 256K, 512K, 1,048,576 tokens. Prefill tokens per second and decode tokens per second at each point, plus time to first token.
- Run per KV mode: fp8 (baseline), int8, and nvfp4 once available.
- Record VRAM, expert residency (card copies vs RAM), and host RAM at each point. Basalt turns extra `--max-context` headroom into more RAM-resident experts (area E), so the context setting shapes decode speed. Sweep `--max-context` as its own variable.
- Full-attention KV at 1,048,576 tokens is 16 GiB fp8 (derived) and does not fit beside the weights, so Basalt's elastic backing matters. Whether the 5090 holds 1M context at all is unverified.
- Correctness: needle retrieval (Qwen `needle_test.py`, sizes extended to 1M, JSON output added). Quality-vs-context: Qwen `quality_tools.py --context`.
- Upstream tools stop near 262K (one note says a 262K prefill took about 40 minutes on Qwen, `needle_test.py:54`). 1M needs its own filler generator and long timeouts.
- Reference points, not expectations: Basalt documents 264 tok/s short, 173 at 131K, 108 at 400K on a 5090 with `--kv fp8` and plain decoding (`docs/models/inkling2.md:179-180`). Authors' numbers, not reproduced.

### 3. Concurrency 1 to 32

- Levels: 1, 2, 4, 8, 16, 32 (Qwen `bench_concurrent.py --concurrency 1,2,4,8,16,32`). Report sum of stream tokens per second over the overlap window, wall tokens per second, per-stream time to first token, and p50/p95 inter-token latency.
- Repeat at short context and at 32K and 128K (Qwen `soak_test.py longbatch`), where the KV pool and admission limits start to bite. Record queueing or OOM behavior, not just tokens per second.
- Basalt claims 64 concurrent requests on one card with a shared KV pool (PR #808). Unverified here. The production Qwen service runs `MAX_SEQS=4`.
- Correctness: concurrent output equals solo output at temperature 0 (Basalt `batch_identity.py`, Granite `conc_bench.py`). Extend `--slots` beyond 8.
- Spill interaction: the loan path is off when sessions != 1 (`model.cpp:1389`), so expert placement changes with concurrency.

### 4. Quality evals

Run each gate for the baseline (fp8 KV, no draft) and each candidate (nvfp4 KV, drafter on, other pack).

| Gate | Source | Notes |
|---|---|---|
| Greedy identity across builds | Basalt `tools/greedy_identity.py` with `data/bench/inkling2/` fixtures | Fixture contents unverified. |
| KLD / top-1 / PPL vs a BF16 reference | Basalt `tools/quality_suite/`, `tools/ppl_gate.py --architecture inkling2` | Needs an Inkling token-role map (the suite assumes Gemma-4 markup) and a BF16 reference path (fit on one 5090 unverified). Needs a logprob-at-given-ids endpoint on our engine. |
| Tool-call accuracy | Qwen `quality_tools.py` (BFCL v3 non-live AST), plus `--context` for long context | Closest to a coding service. |
| Math reasoning | Qwen `quality_gsm8k.py` (n=300, greedy, 4096 max tokens) | Change `--model`. Run thinking-off and thinking-on. |
| Long-context retrieval | Qwen `needle_test.py` | Extend to 1M. |
| Stochastic speculation exactness | Qwen `scripts/spec_sampling_test.py` (chi-square) | Only if sampled drafting is enabled. |
| Decode consistency | Qwen `decode_consistency.py` idea: same greedy output with graphs on and off | Needs Basalt's equivalent switches. |
| Soak | Qwen `soak_test.py` or Basalt `serve_soak.py` (pick one) | Same greedy request before and after, server ends idle. |
| Coding-specific evals | none upstream | New work. Candidate is an agent episode set (next section). |
| Golden outputs | Granite `reference/granite/golden.py` framework | Granite has no real golden outputs yet (`docs/golden.md:1-4`). We would capture our own. |

Long-context fp8 vs NVFP4 KV gate (needle, cross-file, contradiction, tool call, code edit, teacher-forced KLD): `quality.md`, run steps in `quality-run-plan.md`; code in `tools/inkling2-quality/`, not yet run on a GPU.
NVFP4 KV needs its own gate. Qwen's accuracy claims for its NVFP4 KV and FP8-MMA attention are not evidence for Inkling (`attention.cu:954-956`, no eval seen).

### 5. Tasks per GPU-hour

No upstream tool computes this, so it is new work.

- Define a task as an agent episode: a fixed system prompt and tool set (about 4,000 tokens as in `bench_agentic.py`), a multi-turn tool-using session on a coding problem, run to a success check or a turn limit. The task set and its checker are not yet chosen. Candidate: replay real agent transcripts from this project's own repos, with the repo's tests as the check.
- Metric: tasks completed correctly per GPU-hour of wall time with the service at a fixed concurrency, plus cost-adjacent figures: mean tokens per task, mean wall time per task, GPU energy per task (Qwen `bench_energy.py`, NVML counter).
- Report next to the Qwen service on the same task set only when authorized to run both. Do not compare against other people's numbers.
- Count a task as failed when quality gates fail (truncation, malformed tool calls, repetition loops). Basalt issues #588 and #577 report thinking-budget loops, so measure them.

## Order of work

1. Smoke and correctness on a quiet host: build, load, greedy identity, one short and one long request.
2. Cold/warm and context sweep for fp8 KV.
3. Concurrency sweep for fp8 KV, then quality gates for fp8 KV (this is the baseline).
4. Repeat 2 to 3 with the NVFP4 KV patch, and with the drafter on and off.
5. Tasks per GPU-hour on the best configuration that passes the gates.
