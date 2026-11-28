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
    r.add_argument("--engine-bin", required=True)
    r.add_argument("--model", required=True, help="the .basalt pack")
    r.add_argument("--profile", choices=("smoke", "full"), default="smoke")
    r.add_argument("--seed", type=int, default=1234)
    r.add_argument("--basalt-root", default=None, help="Basalt tree (default dirname(dirname(--engine-bin)))")
    r.add_argument("--python", default=sys.executable, help="python with the Basalt serve deps (jinja2, regex, ...)")
    r.add_argument("--max-context", type=int, default=None, help="same value for every KV format being compared")
    r.add_argument("--engine-arg", action="append", default=[], help="extra engine word, repeatable")
    r.add_argument("--port", type=int, default=18080)
    r.add_argument("--budget-seconds", type=float, default=None, help="hard abort (smoke default 900)")
    r.add_argument("--effort", default="low", help="reasoning_effort sent to the server")
    r.add_argument("--dry-run", action="store_true", help="build and hash prompts, print the plan, start nothing")

    c = sub.add_parser("compare", help="compare two result dirs/files with gates G1-G4")
    c.add_argument("fp8_run")
    c.add_argument("nvfp4_run")
    c.add_argument("--floor", default=None, help="fp8 rerun (noise floor)")
    c.add_argument("--out", default=None, help="write compare.json and compare.md here")

    sub.add_parser("list", help="tests, profiles and time estimates")

    w = sub.add_parser("power", help="power table for the paired gate")
    w.add_argument("--n", type=int, required=True)
    w.add_argument("--discordance", type=float, required=True)
    w.add_argument("--margin", type=float, required=True, help="percentage points")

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
    try:
        c = report.compare(ra, rb, fl, kld_fn=kld.kld_fn)
    except report.CompareError as e:
        print(f"compare refused: {e}", file=sys.stderr)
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


def cmd_run(a) -> int:
    from . import runner
    return runner.run(a)


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    if a.cmd == "selftest":
        from . import selftest
        return selftest.main(a.only)
    return {"run": cmd_run, "compare": cmd_compare, "list": cmd_list, "power": cmd_power,
            "calibrate": cmd_calibrate}[a.cmd](a)
