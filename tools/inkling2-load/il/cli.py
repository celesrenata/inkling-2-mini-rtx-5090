"""inkling2-load command line: matrix, run, selftest."""
from __future__ import annotations
import argparse
import json
import os
import platform
import subprocess
import sys
import time

from . import runner, scenarios, scrape


def _cells(args):
    if args.cells:
        return [scenarios.parse_cell(c) for c in args.cells]
    return [(n, a, c) for n, a, c, cond in scenarios.MATRIX if not cond or args.include_conditional]


def cmd_matrix(args):
    print(f"{'cell':9} {'agents':>6} {'ctx/agent':>10} {'total positions':>16}  note")
    for n, a, c, cond in scenarios.MATRIX:
        print(f"{n:9} {a:>6} {c:>10} {a * c:>16}  {'conditional (needs the pool to hold 1Mi positions)' if cond else ''}")
    print("\nkinds:", ", ".join(f"{k}(fill {v['fill']}, max_tokens {v['max_tokens']})" for k, v in scenarios.KIND_DEFAULTS.items()))
    print("mixes: homog:<kind> | hetero (" + ", ".join(f"{k} {w:.0%}" for k, w in scenarios.HETERO_WEIGHTS.items()) + ") | kind:weight,...")
    return 0


def _git_rev():
    try:
        return subprocess.run(["git", "-C", os.path.dirname(os.path.realpath(__file__)), "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, timeout=5).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def cmd_run(args):
    cells = _cells(args)
    mixes = args.mix or ["hetero"]
    run_id = args.run_id or time.strftime("%Y%m%d-%H%M%S")
    root = os.path.join(args.out, run_id)
    plan = [(n, a, c, m) for (n, a, c) in cells for m in mixes]
    print(f"run {run_id}: {len(plan)} cells -> {root}")
    for n, a, c, m in plan:
        print(f"  {n:9} mix={m:16} agents={a:<3} ctx/agent={c:<7} total positions={a * c}")
    if args.dry_run:
        return 0
    os.makedirs(root, exist_ok=True)
    headers = {"Authorization": "Bearer " + args.api_key} if args.api_key else {}
    cpt, cal = args.chars_per_token, None
    if args.calibrate:
        cpt, cal = runner.calibrate(args.endpoint, args.model, headers, cpt)
        print(f"calibrated chars/token = {cpt:.3f} {cal}")
    with open(os.path.join(root, "run.json"), "w") as f:
        json.dump({"run": run_id, "argv": sys.argv, "endpoint": args.endpoint, "model": args.model,
                   "git_rev": _git_rev(), "host": platform.node(), "python": platform.python_version(),
                   "started_unix": time.time(), "calibration": cal, "chars_per_token": cpt}, f, indent=1)
    index = []
    md = []
    for i, (n, a, c, m) in enumerate(plan):
        extra = json.loads(args.extra_body) if args.extra_body else {}
        cfg = runner.CellConfig(
            name=n, agents=a, ctx=c, mix=m, base=args.endpoint, model=args.model, turns=args.turns, duration=args.duration,
            think_ms=args.think_ms, stagger_ms=args.stagger_ms, chars_per_token=cpt, seed=args.seed,
            max_tokens=args.max_tokens, fill=args.fill, fill_scale=args.fill_scale, temperature=args.temperature,
            canary=args.canary, cancel_frac=args.cancel_frac, cancel_phase=args.cancel_phase,
            cancel_prefill_ms=args.cancel_prefill_ms, cancel_decode_chunks=args.cancel_decode_chunks,
            shared_prefix_chars=args.shared_prefix_chars, session_header=args.session_header, api_key=args.api_key,
            read_timeout=args.read_timeout, metrics_interval=args.metrics_interval,
            scrape_metrics=not args.no_metrics, gpu=args.gpu, gpu_interval=args.gpu_interval, gpu_index=args.gpu_index,
            keep_chunk_ts=not args.no_chunk_ts, extra_body=extra, return_progress=args.return_progress, keep_text=args.keep_text)
        sub = os.path.join(root, f"{n}__{m.replace(':', '-').replace(',', '_')}")
        print(f"[{i + 1}/{len(plan)}] {n} {m} ...", flush=True)
        s = runner.run_cell(cfg, sub, run_id)
        r = s["requests"]
        print(f"    ok {r['ok']}/{r['total']} err {r['errors']} cancelled {r['cancelled']}  "
              f"ttft p50/p95 {s['ttft_s']['p50']}/{s['ttft_s']['p95']}  agg {s['aggregate_completion_tok_s']} tok/s  "
              f"jain {s['fairness']['jain_decode_tok_s']}", flush=True)
        index.append({"cell": n, "mix": m, "dir": os.path.basename(sub), "ok": r["ok"], "errors": r["errors"],
                      "cancelled": r["cancelled"], "aggregate_completion_tok_s": s["aggregate_completion_tok_s"]})
        md.append(runner.render_md(s))
        if args.cooldown and i + 1 < len(plan):
            time.sleep(args.cooldown)
    with open(os.path.join(root, "index.json"), "w") as f:
        json.dump(index, f, indent=1)
    with open(os.path.join(root, "summary.md"), "w") as f:
        f.write("\n".join(md))
    return 0 if all(x["errors"] == 0 for x in index) else 1


def cmd_selftest(args):
    from . import selftest
    return selftest.run()


def cmd_stub(args):
    from .stub import StubServer
    srv = StubServer(slots=args.slots, tok_ms=args.tok_ms, reply_tokens=args.reply_tokens)
    srv.httpd.server_close()
    from .stub import _Quiet, make_handler
    srv.httpd = _Quiet(("127.0.0.1", args.port), make_handler(srv.state))
    print(f"stub serving http://127.0.0.1:{args.port} (slots {args.slots}); ctrl-c to stop", flush=True)
    try:
        srv.httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="inkling2-load", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("matrix", help="print the agents x context matrix and the workload kinds").set_defaults(fn=cmd_matrix)
    sub.add_parser("selftest", help="run the load tool against its stub server (no GPU, no network)").set_defaults(fn=cmd_selftest)
    st = sub.add_parser("stub", help="serve the stub endpoint (plumbing checks of `run`)")
    st.add_argument("--port", type=int, default=18998)
    st.add_argument("--slots", type=int, default=4)
    st.add_argument("--tok-ms", type=float, default=2.0)
    st.add_argument("--reply-tokens", type=int, default=24)
    st.set_defaults(fn=cmd_stub)
    r = sub.add_parser("run", help="run matrix cells against an OpenAI-style streaming endpoint")
    r.add_argument("--endpoint", required=True, help="base URL, e.g. http://host:8080 (the tool appends /v1/chat/completions and /metrics)")
    r.add_argument("--model", default="default")
    r.add_argument("--api-key")
    r.add_argument("--cells", nargs="*", help="cell names (e.g. 8x32Ki 16x32Ki) or free-form AxC; default: the core matrix")
    r.add_argument("--include-conditional", action="store_true", help="also run 8x128Ki (needs 1Mi pool positions)")
    r.add_argument("--mix", nargs="*", help="homog:struct|coding|reasoning|toolloop, hetero, or kind:weight,...; default hetero")
    r.add_argument("--out", default="results-load")
    r.add_argument("--run-id")
    r.add_argument("--turns", type=int, default=3, help="requests per agent (0 = until --duration)")
    r.add_argument("--duration", type=float, default=0.0, help="seconds; agents start no request after it (0 = off)")
    r.add_argument("--think-ms", type=float, default=0.0)
    r.add_argument("--stagger-ms", type=float, default=0.0, help="agent i starts i x this after the cell begins")
    r.add_argument("--chars-per-token", type=float, default=4.0, help="prompt sizing estimate; --calibrate measures it")
    r.add_argument("--calibrate", action="store_true", help="two max_tokens=1 probes to measure chars per token first")
    r.add_argument("--seed", type=int, default=1)
    r.add_argument("--max-tokens", type=int, help="override every kind's max_tokens")
    r.add_argument("--fill", type=float, help="override every kind's prompt fill of the context (0..1)")
    r.add_argument("--fill-scale", type=float, default=1.0)
    r.add_argument("--temperature", type=float, default=0.0)
    r.add_argument("--canary", action="store_true", help="per-agent secret in the prompt; flag any reply that contains another agent's")
    r.add_argument("--shared-prefix-chars", type=int, default=0, help="a prefix common to every agent (prefix-cache sharing)")
    r.add_argument("--cancel-frac", type=float, default=0.0)
    r.add_argument("--cancel-phase", choices=("prefill", "decode", "mixed"), default="mixed")
    r.add_argument("--cancel-prefill-ms", type=int, default=500)
    r.add_argument("--cancel-decode-chunks", type=int, default=16)
    r.add_argument("--session-header", default="x-session-id", help="header naming the agent's session ('' to send none)")
    r.add_argument("--read-timeout", type=float, default=3600.0)
    r.add_argument("--metrics-interval", type=float, default=1.0)
    r.add_argument("--no-metrics", action="store_true")
    r.add_argument("--gpu", default="auto", help="auto | off | local | ssh:USER@HOST (nvidia-smi on the GPU host)")
    r.add_argument("--gpu-interval", type=float, default=2.0)
    r.add_argument("--gpu-index", type=int)
    r.add_argument("--no-chunk-ts", action="store_true", help="do not store per-chunk timestamps in requests.jsonl")
    r.add_argument("--return-progress", action="store_true",
                   help="ask for llama.cpp prompt_progress chunks; queue_s then ends at the first one (admission)")
    r.add_argument("--keep-text", action="store_true", help="store each reply's text in requests.jsonl (equality checks between runs)")
    r.add_argument("--extra-body", help="JSON merged into every request body")
    r.add_argument("--cooldown", type=float, default=5.0, help="seconds between cells")
    r.add_argument("--dry-run", action="store_true")
    r.set_defaults(fn=cmd_run)
    args = p.parse_args(argv)
    return args.fn(args)
