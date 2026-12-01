"""inkling2-quality command line."""
from __future__ import annotations

import argparse
import sys

from . import profiles, stats


def _csv(s: str) -> list[str]:
    return [x.strip() for x in s.split(",") if x.strip()]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="inkling2-quality", description="Long-context fp8 vs NVFP4 KV quality harness. "
                                "Nothing here needs a GPU except `run` against a real engine.")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run tests against one KV format")
    r.add_argument("--kv", required=True, help="engine --kv value, e.g. fp8 or nvfp4")
    r.add_argument("--context", type=profiles.parse_context, default=None,
                   help="comma list, e.g. 32K,64K (default per profile)")
    r.add_argument("--tests", type=_csv, default=None, help="comma list of: " + ",".join(profiles.ALL_TESTS))
    r.add_argument("--out", required=True)
    r.add_argument("--engine-bin", default=None, help="Basalt binary (not needed with --endpoint)")
    r.add_argument("--model", default=None, help="the .basalt pack (not needed with --endpoint)")
    r.add_argument("--endpoint", default=None, help="attach to an already running OpenAI-style server at this base "
                   "URL instead of starting Basalt (e.g. the deployed Qwen). KLD is unavailable in this mode.")
    r.add_argument("--tokenize-url", default=None, help="base URL whose POST /tokenize {prompt} returns {count, tokens}; "
                   "the endpoint's own tokenizer sizes the prompts. Defaults to --endpoint.")
    r.add_argument("--served-model", default=None, help="'model' field sent with --endpoint requests")
    r.add_argument("--profile", choices=tuple(profiles.PROFILES), default="smoke")
    r.add_argument("--seed", type=int, default=1234)
    r.add_argument("--basalt-root", default=None, help="Basalt tree (default dirname(dirname(--engine-bin)))")
    r.add_argument("--python", default=sys.executable, help="python with the Basalt serve deps (jinja2, regex, ...)")
    r.add_argument("--max-context", type=int, default=None, help="same value for every KV format being compared")
    r.add_argument("--engine-arg", action="append", default=[], help="extra engine word, repeatable")
    r.add_argument("--port", type=int, default=18080)
    r.add_argument("--budget-seconds", type=float, default=None, help="hard abort (smoke default 900)")
    r.add_argument("--effort", default="low", help="reasoning_effort sent to the server; 'default' omits the field")
    r.add_argument("--temperature", default="0", help="temperature sent (default 0 = greedy); 'default' omits the field "
                   "so the server's own sampling default applies")
    r.add_argument("--split", choices=("development", "regression", "qualification", "holdout"), default=None,
                   help="fixture split (iq/splits.py): the seed must lie in the split; code-edit uses the split's tasks")
    r.add_argument("--holdout-ledger", default=None, help="holdout ledger file (default results/holdout-ledger.json)")
    r.add_argument("--label", default=None, help="run label recorded in the run info; required for --split holdout")
    r.add_argument("--only-hashes", default=None, help="run only the cases whose prompt hash is listed: comma list, or a "
                   "fixture JSON file (items[].prompt_hash; --only-roles narrows it); the profile and seed must be the ones "
                   "the hashes came from")
    r.add_argument("--only-roles", type=_csv, default=None, help="with a fixture file: only items of these roles")
    r.add_argument("--dry-run", action="store_true", help="build and hash prompts, print the plan, start nothing")

    c = sub.add_parser("compare", help="compare two result dirs/files with gates G1-G4")
    c.add_argument("fp8_run")
    c.add_argument("nvfp4_run")
    c.add_argument("--floor", default=None, help="fp8 rerun (noise floor)")
    c.add_argument("--common-tests", action="store_true", help="compare only the tests both runs contain (screening "
                   "runs with --tests); the dropped tests are listed in the report")
    c.add_argument("--floor-cited", default=None, help="instead of a rerun: cite earlier evidence that the reference "
                   "is deterministic (e.g. a compare.json with 0 discordant items); recorded in the report")
    c.add_argument("--out", default=None, help="write compare.json and compare.md here")
    c.add_argument("--estimator", choices=("legacy", "exact", "coarse"), default="legacy",
                   help="KLD estimator for G4 (default legacy = the old top-K one; exact and coarse need binary rows "
                        "from `kld-matrix`); all available estimators are printed during the transition")

    cm = sub.add_parser("compare-models", help="compare two runs of different models (paired by task via semantic_key; "
                        "no KLD, no G4); a decision aid")
    cm.add_argument("ref_run")
    cm.add_argument("other_run")
    cm.add_argument("--floor", default=None, help="rerun of the reference model (noise floor; the verdict needs it)")
    cm.add_argument("--out", default=None, help="write compare.json and compare.md here")
    cm.add_argument("--allow-missing-key", action="store_true", help="pair runs that lack semantic_key by (test, item_id) only")
    ss = sub.add_parser("speed-summary", help="per-test speed from stored timings, plus GPU power/memory from an nvidia-smi csv")
    ss.add_argument("run_dir")
    ss.add_argument("--gpu-csv", default=None, help="nvidia-smi --query-gpu=timestamp,power.draw,memory.used,"
                    "utilization.gpu,clocks.sm --format=csv,noheader,nounits -lms 1000 log")
    m = sub.add_parser("kld-matrix", help="same-engine exact-KLD reference matrix (plan, run on the GPU, report)")
    m.add_argument("action", choices=("plan", "run", "report"))
    m.add_argument("--out", default="kld-truth")
    m.add_argument("--engine-bin", default=None)
    m.add_argument("--model", default=None, help="the .basalt pack")
    m.add_argument("--basalt-root", default=None)
    m.add_argument("--depths", default="32K,64K,128K,256K,500K", help="comma list; 500K is 512,000 tokens")
    m.add_argument("--seeds", default="1,2,3", help="corpus seeds, one independent stream per seed and depth")
    m.add_argument("--pairs", default=None, help="REF:TEST,... over fp16,fp16b,fp8,nvfp4-legacy,nvfp4-f6,nvfp4-f6x1,nvfp4-f6r0,k8v4,kivi5")
    m.add_argument("--estimators", default="exact,coarse,legacy", type=_csv)
    m.add_argument("--determinism-streams", type=int, default=1, help="streams in the second fp16 launch")
    m.add_argument("--gpu", default="0")
    m.add_argument("--max-context", type=int, default=None, help="one value for every launch (default depth + 5,120)")
    m.add_argument("--engine-arg", action="append", default=[])
    m.add_argument("--cleanup", action="store_true", help="delete each candidate's rows after its comparisons, the references at the end of a depth")
    m.add_argument("--reps", type=int, default=10000, help="bootstrap replicates for the report")
    sub.add_parser("list", help="tests, profiles and time estimates")

    w = sub.add_parser("power", help="power table for the paired gate")
    w.add_argument("--n", type=int, required=True)
    w.add_argument("--discordance", type=float, required=True)
    w.add_argument("--margin", type=float, required=True, help="percentage points")

    po = sub.add_parser("pool", help="pool runs of different seeds (code-edit clustered by task)")
    po.add_argument("runs", nargs="+")
    po.add_argument("--out", required=True)
    sp = sub.add_parser("split-power", help="cluster-variance power estimate for the splits (ESTIMATE, CPU only)")
    sp.add_argument("--out", default=None, help="write the markdown report here (default: print)")
    sp.add_argument("--discordance-mult", type=float, default=1.0, help="scale the observed cluster variance (sensitivity)")
    s = sub.add_parser("selftest", help="CPU-only self tests")
    s.add_argument("--only", default=None, help="comma list of groups: core,t1-4,t5-7,e2e")

    k = sub.add_parser("calibrate", help="chars per token on the vendored corpus")
    k.add_argument("--basalt-root", default=None)
    k.add_argument("--model", default=None)
    k.add_argument("--sample-bytes", type=int, default=300_000)
    return p


def cmd_power(a) -> int:
    rows = stats.power(a.n, a.discordance, a.margin)
    print(f"n={a.n} discordance={a.discordance} margin={a.margin} pp; SE {rows[0]['se_pp']:.2f} pp, "
          f"bound sits {rows[0]['bound_offset_pp']:.2f} pp below the estimate (normal approximation)")
    print("true loss (pp) | P(pass) | P(flagged FAIL)")
    for r in rows:
        print(f"{r['true_loss_pp']:>14} | {r['p_pass']:7.3f} | {r['p_fail']:.3f}")
    return 0


def cmd_pool(a) -> int:
    from . import pool
    return pool.cmd_pool(a)


def cmd_split_power(a) -> int:
    from . import splitpower
    return splitpower.main(a)
def cmd_list(a) -> int:
    print("Time figures are ESTIMATES from documented speeds, not measurements from this harness.")
    print(f"model: prefill {profiles.PREFILL_TOK_S:.0f} tok/s, decode {profiles.DECODE_TOK_S:.0f} tok/s, "
          f"{profiles.ANSWER_TOKENS} answer tokens, {profiles.OVERHEAD_S:.0f} s overhead per request")
    print("context | est. seconds per request")
    for label, n in profiles.CTX_LABELS.items():
        print(f"{label:>7} | {profiles.request_seconds(n):6.0f}")
    print("tests (mandatory: " + ",".join(profiles.MANDATORY) + "; optional: " + ",".join(profiles.OPTIONAL) + ")")
    try:
        from .tests import REGISTRY
        print("builders registered: " + ", ".join(REGISTRY))
    except ImportError:
        print("builders registered: none")
    for name, prof in profiles.PROFILES.items():
        print(f"profile {name}: contexts {[x // 1024 for x in prof['contexts']]}K, budget {prof['budget_seconds']}, "
              f"prompts {prof['prompts']}")
        plan = profiles.plan_items(name)
        est = profiles.estimate_seconds(plan, name)
        print(f"  estimated wall time per KV format: {est:.0f} s = {est / 60:.0f} min (ESTIMATE)")
        for t, row in plan.items():
            e = profiles.estimate_seconds({t: row}, name) - profiles.ENGINE_START_SECONDS
            print(f"    {t:<14} " + ", ".join(f"{c // 1024}K x{n}" for c, n in row.items()) + f"  ~{e / 60:.1f} min")
    return 0


def cmd_calibrate(a) -> int:
    from .corpus import Corpus
    from .tokens import TokenCounter
    corp = Corpus()
    counter = TokenCounter.create(a.basalt_root, a.model)
    chars = toks = 0
    for f in corp.files:
        if chars >= a.sample_bytes:
            break
        t = corp.read(f)
        chars += len(t)
        toks += counter.count(t)
    print(f"sampled {chars} chars from {corp.manifest['total_bytes']} bytes corpus: {chars / toks:.3f} chars/token"
          f" approx={counter.approx}" + (f" ({counter.reason})" if counter.approx else ""))
    return 0


def cmd_compare(a) -> int:
    import json
    import os

    from . import report
    from .tests import kld
    ra, rb = report.load_results(a.fp8_run), report.load_results(a.nvfp4_run)
    fl = report.load_results(a.floor) if a.floor else None
    dropped: list = []
    if a.common_tests:
        common = {i["test"] for i in ra["items"]} & {i["test"] for i in rb["items"]}
        dropped = sorted({i["test"] for i in ra["items"] + rb["items"]} - common)
        for r in (ra, rb) + ((fl,) if fl else ()):
            r["items"] = [i for i in r["items"] if i["test"] in common]
    seen: list = []
    try:
        c = report.compare(ra, rb, fl, kld_fn=kld.kld_fn_for(a.estimator, seen), floor_cited=a.floor_cited)
    except report.CompareError as e:
        print(f"compare refused: {e}", file=sys.stderr)
        return 2
    if dropped:
        c["tests_dropped_common_only"] = dropped
    md = report.compare_md(c) + (f"\ncompared on common tests only; dropped: {', '.join(dropped)}\n" if dropped else "")
    print(md)
    if seen:
        print("\nKLD estimators per call (transition; G4 used --estimator " + a.estimator + "):")
        for ctx, est in seen:
            print(f"  ctx {ctx}: " + ", ".join(f"{k} {v:.6f}" for k, v in est.items()))
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "compare.json"), "w") as f:
            json.dump(c, f, indent=1, default=str)
        with open(os.path.join(a.out, "compare.md"), "w") as f:
            f.write(md)
    return 0


def cmd_compare_models(a) -> int:
    import json
    import os
    from . import report
    ra, rb = report.load_results(a.ref_run), report.load_results(a.other_run)
    fl = report.load_results(a.floor) if a.floor else None
    try:
        c = report.compare(ra, rb, fl, cross_model=True, allow_missing_key=a.allow_missing_key)
    except report.CompareError as e:
        print(f"compare-models refused: {e}", file=sys.stderr)
        return 2
    md = report.compare_md(c)
    print(md)
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "compare.json"), "w") as f:
            json.dump(c, f, indent=1, default=str)
        with open(os.path.join(a.out, "compare.md"), "w") as f:
            f.write(md)
    return 0
def cmd_speed_summary(a) -> int:
    import calendar
    import os
    import time
    from . import gpusample, report
    res = report.load_results(a.run_dir)
    md = report.speed_md(res)
    if a.gpu_csv:
        t0 = t1 = None
        started = (res.get("run") or {}).get("time_utc")
        if started and res.get("seconds"):  # run start is recorded in UTC, the csv in local time
            t0 = calendar.timegm(time.strptime(started, "%Y-%m-%dT%H:%M:%SZ"))
            t1 = t0 + res["seconds"]
        g = gpusample.summarize(a.gpu_csv, t0, t1)
        md += ("\n## GPU samples (nvidia-smi, 1 s interval; window = run start to run start + seconds)\n\n"
               + "\n".join(f"- {k}: {v}" for k, v in g.items()) + "\n")
    print(md)
    out = os.path.join(a.run_dir if os.path.isdir(a.run_dir) else os.path.dirname(a.run_dir), "speed-summary.md")
    with open(out, "w") as f:
        f.write(md)
    return 0
def cmd_kld_matrix(a) -> int:
    from . import kldmatrix
    if a.action == "run" and not (a.engine_bin and a.model):
        print("kld-matrix run needs --engine-bin and --model", file=sys.stderr)
        return 2
    return kldmatrix.main(a)
def cmd_run(a) -> int:
    from . import runner
    return runner.run(a)


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    if a.cmd == "selftest":
        from . import selftest
        return selftest.main(a.only)
    return {"run": cmd_run, "compare": cmd_compare, "compare-models": cmd_compare_models,
            "speed-summary": cmd_speed_summary, "list": cmd_list, "power": cmd_power, "split-power": cmd_split_power, "pool": cmd_pool,
            "calibrate": cmd_calibrate,
                                  "kld-matrix": cmd_kld_matrix}[a.cmd](a)
