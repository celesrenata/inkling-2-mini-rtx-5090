"""Generator for the codeedit v2 tasks: `python3 -m iq.codeedit_gen [--only ID,...]`.

Input: codeedit/cases2.json, hand-listed call expressions per function of the vendored MIT corpus. For each entry
the generator checks the function is stand-alone (no imports, no free names, 6-45 lines, >= 2 mutation sites),
records the expected value of every call by running the UNMODIFIED function (golden output), writes
codeedit/tests2/test_<id>.py, and admits the task only when the original passes its tests and at least MIN_FAIL
mutants fail them. Output: codeedit/tasks2.json (admitted tasks; license, rev and sha256 from the corpus MANIFEST).
Nothing is sent to a model and nothing here needs a GPU."""
from __future__ import annotations
import argparse
import ast
import builtins
import hashlib
import json
import math
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

from .tests import codeedit as ce
from .tests.common import corpus

HERE = ce.HERE
MIN_FAIL = 3
MIN_LINES, MAX_LINES = 6, 45
BUILTINS = set(dir(builtins))
BANNED = (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal, ast.Yield, ast.YieldFrom, ast.Await,
          ast.AsyncFunctionDef)
HEAD = ("# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the "
        "function copied into target.py:\n# the expected values were recorded by running the unmodified function "
        "from {repo}/{path}.\nimport math\nimport re\nimport unittest\nfrom types import SimpleNamespace as NS\n"
        "from target import {name}\n")


def free_names(fn: ast.FunctionDef) -> set:
    """Names loaded in `fn` that neither a parameter, an assignment, a nested def nor a builtin binds."""
    a = fn.args
    bound = {x.arg for x in a.args + a.kwonlyargs + a.posonlyargs}
    bound |= {x.arg for x in (a.vararg, a.kwarg) if x}
    for n in ast.walk(fn):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            bound.add(n.id)
        elif isinstance(n, (ast.FunctionDef, ast.Lambda)) and n is not fn:
            if isinstance(n, ast.FunctionDef):
                bound.add(n.name)
            bound |= {x.arg for x in n.args.args}
        elif isinstance(n, ast.ExceptHandler) and n.name:
            bound.add(n.name)
    return {n.id for n in ast.walk(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)} - bound - BUILTINS


def locate(spec: dict) -> dict:
    """Function source, line, sha256 and license of spec's function; ValueError when it is not stand-alone."""
    c = corpus()
    f = next(x for x in c.files if x.key == f"{spec['repo']}/{spec['path']}")
    src = c.read(f)
    node = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == spec["name"])
    seg = ast.get_source_segment(src, node)
    lines = node.end_lineno - node.lineno + 1
    if node.decorator_list or any(isinstance(n, BANNED) for n in ast.walk(node)) or free_names(node):
        raise ValueError(f"{spec['id']}: not stand-alone")
    if not MIN_LINES <= lines <= MAX_LINES:
        raise ValueError(f"{spec['id']}: {lines} lines")
    if len(ce.mutant_sites(ce.HEADER + seg + "\n")) < 2:
        raise ValueError(f"{spec['id']}: fewer than 2 mutation sites")
    return {"id": spec["id"], "repo": spec["repo"], "rev": f.rev, "path": spec["path"], "name": spec["name"],
            "lineno": node.lineno, "function_sha256": hashlib.sha256(seg.encode()).hexdigest(), "license": f.license,
            "module": ce.HEADER + seg + "\n"}


def golden(module: str, setup: str, calls: list) -> list:
    """[(kind, payload...)] per call from the unmodified function: ("raises", type name, message) or ("value",
    repr, literal_ok)."""
    ns = {"NS": SimpleNamespace, "re": re, "math": math, "__name__": "target"}
    exec(compile(module, "target.py", "exec"), ns)
    exec(setup, ns)
    out = []
    for call in calls:
        try:
            res = eval(call, ns)
        except BaseException as e:  # noqa: BLE001 - SystemExit is a recorded outcome
            out.append(("raises", type(e).__name__, str(e)))
            continue
        text = repr(res)
        try:
            literal = ast.literal_eval(text) == res and type(ast.literal_eval(text)) is type(res)
        except (ValueError, SyntaxError):
            literal = False
        out.append(("value", text, literal))
    return out


def render(spec: dict, info: dict, outcomes: list) -> str:
    L = [HEAD.format(repo=info["repo"], path=info["path"], name=spec["name"])]
    if spec.get("setup"):
        L.append(spec["setup"] + "\n")
    L.append("class T(unittest.TestCase):")
    for i, (call, o) in enumerate(zip(spec["calls"], outcomes), 1):
        L.append(f"    def test_{i:02d}(self):")
        if o[0] == "raises":
            L.append(f"        with self.assertRaises({o[1]}) as cm:\n            {call}")
            L.append(f"        self.assertEqual(str(cm.exception), {o[2]!r})")
        elif o[2]:
            L.append(f"        self.assertEqual({call}, {o[1]})")
        else:
            L.append(f"        self.assertEqual(repr({call}), {o[1]!r})")
    L.append('\nif __name__ == "__main__":\n    unittest.main()\n')
    return "\n".join(L)


def admit(info: dict, tests: str) -> dict:
    """Original passes and >= MIN_FAIL mutants fail the tests."""
    orig = ce.run_unittest(info["module"], tests)
    sites = ce.mutant_sites(info["module"])
    failing = 0
    for kind, site in sites:
        r = ce.run_unittest(ce.mutate(info["module"], kind, site), tests)
        failing += (not r["passed"]) and not r["timed_out"]
    return {"original_passes": orig["passed"], "sites": len(sites), "failing_mutants": failing,
            "admitted": orig["passed"] and failing >= MIN_FAIL, "output": orig["output"]}


def build(only: set | None = None, log=print) -> list:
    specs = json.loads((HERE / "cases2.json").read_text())["tasks"]
    (HERE / "tests2").mkdir(exist_ok=True)
    jobs = []
    for spec in specs:
        if only and spec["id"] not in only:
            continue
        info = locate(spec)
        tests = render(spec, info, golden(info["module"], spec.get("setup", ""), spec["calls"]))
        jobs.append((spec, info, tests))
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda j: admit(j[1], j[2]), jobs))
    admitted = []
    for (spec, info, tests), res in zip(jobs, results):
        path = HERE / "tests2" / f"test_{spec['id']}.py"
        log(f"{spec['id']:<36} original {'ok' if res['original_passes'] else 'FAILS'}  failing mutants "
            f"{res['failing_mutants']}/{res['sites']}  {'admitted' if res['admitted'] else 'REJECTED'}")
        if res["admitted"]:
            path.write_text(tests, encoding="utf-8")
            admitted.append({k: v for k, v in info.items() if k != "module"}
                            | {"mutants_failing": res["failing_mutants"], "mutation_sites": res["sites"]})
        else:
            path.unlink(missing_ok=True)
            if not res["original_passes"]:
                log(res["output"][-600:])
    return admitted


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m iq.codeedit_gen")
    ap.add_argument("--only", default="", help="comma-separated task ids (writes tasks2.json for these only)")
    a = ap.parse_args(argv)
    admitted = build({x for x in a.only.split(",") if x} or None)
    doc = {"license_of_tests": "MIT (authored for this repository, tests2/test_<id>.py, golden outputs recorded "
                               "from the unmodified function)",
           "license_of_functions": "per task, copied from corpus/MANIFEST.json (all MIT)",
           "tasks": sorted(admitted, key=lambda t: t["id"])}
    (HERE / "tasks2.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(f"{len(admitted)} tasks admitted -> {HERE / 'tasks2.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
