"""Package-level code-edit tasks on the vendored pallets/click 8.5.1 (BSD-3-Clause, corpus/click, opt-in).

A task names a file of the package and a function or method by qualified name (`_OptionParser._match_short_opt`).
The bug is one mutant of that function only (the mutators of codeedit.py, applied to the isolated function); the
rest of the file keeps its original text. Tests are golden-output unittest files that import the package, mostly
through click.testing.CliRunner, so a bug in parser.py is seen as a command's behaviour in core.py (cross-file).
Grading puts the model's corrected function back by qualified name into the mutated file, copies the package to a
temp dir with that file replaced, and runs the tests with an empty environment. No judge, no network.

  python3 -m iq.codeedit_click            # (re)generate codeedit/click_tests/ and codeedit/click_tasks.json
Admission: the original passes and at least MIN_FAIL mutants fail. Splits: iq/splits.bucket(task id)."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import textwrap
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .tests import codeedit as ce

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "corpus" / "click" / "src" / "click"
CASES = ROOT / "codeedit" / "click_cases.json"
TESTS_DIR = ROOT / "codeedit" / "click_tests"
TASKS = ROOT / "codeedit" / "click_tasks.json"
MIN_FAIL = 3
TIMEOUT = 60.0
TEST_MODULE = "test_click_task"
COMMON_SETUP = (
    "import click\n"
    "from click.testing import CliRunner\n"
    "def run(cmd, *args, env=None, input=None):\n"
    "    r = CliRunner().invoke(cmd, list(args), env=env, input=input)\n"
    "    return r.exit_code, r.output\n"
)
HEAD = ("# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for {qualname} "
        "in click/{file} (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.\n"
        "import unittest\n")


# ------------------------------------------------------------------ locating and splicing
def find(src: str, qualname: str) -> ast.FunctionDef:
    body, parts = ast.parse(src).body, qualname.split(".")
    for i, part in enumerate(parts):
        last = i == len(parts) - 1
        node = next((n for n in body if (isinstance(n, ast.FunctionDef) if last else isinstance(n, ast.ClassDef))
                     and n.name == part), None)
        if node is None:
            raise KeyError(f"{qualname}: {part} not found")
        body = node.body
    return node


def span(src: str, qualname: str) -> tuple[int, int, str]:
    """(first line, last line, indent) of the function, decorators included (1-based, inclusive)."""
    node = find(src, qualname)
    first = min([node.lineno] + [d.lineno for d in node.decorator_list])
    line = src.splitlines()[first - 1]
    return first, node.end_lineno, line[: len(line) - len(line.lstrip())]


def function_source(src: str, qualname: str) -> str:
    a, b, _ = span(src, qualname)
    return textwrap.dedent("\n".join(src.splitlines()[a - 1:b])) + "\n"


def replace(src: str, qualname: str, new_func: str) -> str:
    a, b, indent = span(src, qualname)
    body = textwrap.indent(textwrap.dedent(new_func).rstrip("\n") + "\n", indent)
    lines = src.splitlines(keepends=True)
    return "".join(lines[:a - 1]) + body + "".join(lines[b:])


def _isolated(func: str) -> str:
    return ce.HEADER + func


def mutant_sites(src: str, qualname: str) -> list[tuple[str, int]]:
    return ce.mutant_sites(_isolated(function_source(src, qualname)))


def mutate(src: str, qualname: str, kind: str, site: int) -> str:
    out = ce.mutate(_isolated(function_source(src, qualname)), kind, site)
    out = out.replace("from __future__ import annotations\n", "", 1).lstrip("\n")
    return replace(src, qualname, out)


# ------------------------------------------------------------------ running
def package_source(rel: str) -> str:
    return (PKG / rel).read_text(encoding="utf-8")


def run_tests(rel: str, file_src: str, test_src: str, timeout: float = TIMEOUT) -> dict:
    """Copy the package to a temp dir with click/<rel> = file_src and run the tests there (empty environment)."""
    with tempfile.TemporaryDirectory(prefix="iq-click-") as d:
        shutil.copytree(PKG, Path(d) / "click", ignore=shutil.ignore_patterns("__pycache__"))
        (Path(d) / "click" / rel).write_text(file_src, encoding="utf-8")
        (Path(d) / f"{TEST_MODULE}.py").write_text(test_src, encoding="utf-8")
        try:
            p = subprocess.run([sys.executable, "-B", "-m", "unittest", TEST_MODULE], cwd=d, env={},
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"passed": False, "timed_out": True, "output": f"timeout after {timeout} s"}
        out = p.stdout.decode("utf-8", "replace").replace(str(Path(d).resolve()), ".").replace(d, ".")
        import re
        out = re.sub(r"in \d+\.\d+s", "in 0.000s", out)
        return {"passed": p.returncode == 0, "timed_out": False, "output": out}


RECORDER = r'''
import json, sys
calls = json.loads(sys.stdin.read())
ns = {}
exec(compile(SETUP, "setup", "exec"), ns)
out = []
for c in calls:
    try:
        v = eval(c, ns)
        out.append(["value", repr(v)])
    except BaseException as e:
        out.append(["raises", type(e).__name__, str(e)])
print(json.dumps(out))
'''


def golden(setup: str, calls: list) -> list:
    """Outcome of every call on the unmodified package: ["value", repr] or ["raises", type, message]."""
    with tempfile.TemporaryDirectory(prefix="iq-click-rec-") as d:
        shutil.copytree(PKG, Path(d) / "click", ignore=shutil.ignore_patterns("__pycache__"))
        script = "SETUP = " + repr(setup) + "\n" + RECORDER
        p = subprocess.run([sys.executable, "-B", "-c", script], cwd=d, env={}, input=json.dumps(calls).encode(),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=TIMEOUT)
        if p.returncode != 0:
            raise RuntimeError(p.stderr.decode()[-2000:])
        return json.loads(p.stdout)


def render(spec: dict, setup: str, outcomes: list) -> str:
    L = [HEAD.format(qualname=spec["qualname"], file=spec["file"]), setup]
    L.append("class T(unittest.TestCase):")
    for i, (call, o) in enumerate(zip(spec["calls"], outcomes), 1):
        L.append(f"    def test_{i:02d}(self):")
        if o[0] == "raises":
            L.append(f"        with self.assertRaises({o[1]}) as cm:\n            {call}")
            L.append(f"        self.assertEqual(str(cm.exception), {o[2]!r})")
        else:
            L.append(f"        self.assertEqual(repr({call}), {o[1]!r})")
    L.append('\nif __name__ == "__main__":\n    unittest.main()\n')
    return "\n".join(L)


# ------------------------------------------------------------------ generator
def admit(spec: dict, tests: str) -> dict:
    src = package_source(spec["file"])
    orig = run_tests(spec["file"], src, tests)
    sites = mutant_sites(src, spec["qualname"])
    failing = []
    for kind, site in sites:
        r = run_tests(spec["file"], mutate(src, spec["qualname"], kind, site), tests)
        if not r["passed"] and not r["timed_out"]:
            failing.append([kind, site])
    return {"original_passes": orig["passed"], "sites": len(sites), "failing": failing,
            "admitted": orig["passed"] and len(failing) >= MIN_FAIL, "output": orig["output"]}


def build(only=None, log=print) -> list:
    specs = json.loads(CASES.read_text())["tasks"]
    TESTS_DIR.mkdir(exist_ok=True)
    jobs = []
    for spec in specs:
        if only and spec["id"] not in only:
            continue
        setup = COMMON_SETUP + spec.get("setup", "")
        tests = render(spec, setup, golden(setup, spec["calls"]))
        jobs.append((spec, tests))
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda j: admit(*j), jobs))
    from . import splits
    admitted = []
    for (spec, tests), res in zip(jobs, results):
        path = TESTS_DIR / f"test_{spec['id']}.py"
        log(f"{spec['id']:<34} original {'ok' if res['original_passes'] else 'FAILS'}  failing mutants "
            f"{len(res['failing'])}/{res['sites']}  {'admitted' if res['admitted'] else 'REJECTED'}")
        if not res["admitted"]:
            path.unlink(missing_ok=True)
            if not res["original_passes"]:
                log(res["output"][-800:])
            continue
        path.write_text(tests, encoding="utf-8")
        src = package_source(spec["file"])
        func = function_source(src, spec["qualname"])
        admitted.append({"id": spec["id"], "family": spec["family"], "repo": "click", "file": spec["file"],
                         "path": f"src/click/{spec['file']}", "qualname": spec["qualname"],
                         "name": spec["qualname"].split(".")[-1],
                         "function_sha256": hashlib.sha256(func.encode()).hexdigest(),
                         "tests_sha256": hashlib.sha256(tests.encode()).hexdigest(),
                         "mutation_sites": res["sites"], "failing_mutants": res["failing"],
                         "split_bucket": splits.bucket(spec["id"]), "license": "BSD-3-Clause"})
    return admitted


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m iq.codeedit_click")
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    admitted = build({x for x in a.only.split(",") if x} or None)
    doc = {"source": "pallets/click 8.5.1 cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 (corpus/click, BSD-3-Clause)",
           "license_of_tests": "MIT (authored for this repository; golden outputs recorded from the unmodified package)",
           "splits": "iq/splits.bucket(id): 0 development, 1-2 qualification, 3 holdout",
           "tasks": sorted(admitted, key=lambda t: t["id"])}
    TASKS.write_text(json.dumps(doc, indent=1) + "\n")
    print(f"admitted {len(admitted)} task(s) -> {TASKS.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())


# ------------------------------------------------------------------ harness integration (codeedit variant "click")
FIT_SHARE = 0.7   # the shown file, its tests and the failure must fit in this share of a case's prompt budget
LOCATE_EVERY = 2  # every 2nd case (odd index) is a locate case: the buggy function is not named and its file is not
                  # marked; the model must find it among the click files from the tests and their failure


def load_tasks(task_ids=None) -> list:
    """Admitted tasks with the original function, the file text and the tests (sha256-checked)."""
    out = []
    for t in json.loads(TASKS.read_text())["tasks"]:
        if task_ids is not None and t["id"] not in task_ids:
            continue
        src = package_source(t["file"])
        func = function_source(src, t["qualname"])
        if hashlib.sha256(func.encode()).hexdigest() != t["function_sha256"]:
            raise ValueError(f"{t['id']}: function differs from click_tasks.json")
        tests = (TESTS_DIR / f"test_{t['id']}.py").read_text(encoding="utf-8")
        if hashlib.sha256(tests.encode()).hexdigest() != t["tests_sha256"]:
            raise ValueError(f"{t['id']}: tests differ from click_tasks.json")
        out.append(dict(t, func=func, file_src=src, tests=tests))
    return out


def _show_locate(task: dict, mutated: str, output: str) -> tuple[str, str, str]:
    """Locate case: the mutated file looks like every other filler file; the tests are shown on their own."""
    file_block = f"# file: src/click/{task['file']}\n" + mutated + ("" if mutated.endswith("\n") else "\n") + "\n"
    tests_block = (f"# ===== {TEST_MODULE}.py =====\n" + task["tests"] + f"\n# ===== end of {TEST_MODULE}.py =====\n")
    tail = (f"\n\nRunning `python -m unittest {TEST_MODULE}` with this click package fails:\n\n```\n" + output[-3000:]
            + "\n```\n\nExactly one function or method in the click files above contains a bug that makes these tests "
            "fail. Find it and reply with that complete corrected function or method in one ```python code block and "
            "nothing else.")
    return file_block, tests_block, tail


def _show(task: dict, mutated: str, output: str) -> tuple[str, str]:
    show = (f"# ===== click/{task['file']} (contains a bug) =====\n" + mutated
            + f"\n# ===== {TEST_MODULE}.py =====\n" + task["tests"]
            + f"\n# ===== end of click/{task['file']} and {TEST_MODULE}.py =====\n")
    kind = "method" if "." in task["qualname"] else "function"
    tail = (f"\n\nRunning `python -m unittest {TEST_MODULE}` with this click package fails:\n\n```\n"
            + output[-3000:] + f"\n```\n\nFix the bug in the {kind} `{task['qualname']}` in click/{task['file']}. "
            f"Reply with the complete corrected {kind} `{task['name']}` in one ```python code block and nothing else.")
    return show, tail


def _choose(task: dict, seed: int, ctx: int, idx: int) -> tuple[str, int, str, dict]:
    from . import rng as rngmod
    sites = [tuple(s) for s in task["failing_mutants"]]
    rngmod.rng(seed, "codeedit-click", ctx, idx).shuffle(sites)
    for kind, site in sites:
        mutated = mutate(task["file_src"], task["qualname"], kind, site)
        res = run_tests(task["file"], mutated, task["tests"])
        if not res["passed"] and not res["timed_out"]:
            return kind, site, mutated, res
    raise RuntimeError(f"no failing mutant for {task['id']}")


def build_cases(ctx: int, seed: int, n: int, counter, task_ids=None) -> list:
    from .tests.common import corpus, insert_blocks, make_case
    from . import rng as rngmod
    tasks = load_tasks(task_ids)
    if not tasks:
        raise ValueError("no click code-edit tasks selected")

    def one(i, budget):
        fits = [t for t in tasks if counter.count(t["file_src"] + t["tests"]) + 1200 <= FIT_SHARE * budget]
        if not fits:
            raise ValueError(f"no click task fits a {budget}-token prompt")
        task = fits[(i // LOCATE_EVERY) % len(fits)] if LOCATE_EVERY else fits[i % len(fits)]
        locate = LOCATE_EVERY > 0 and i % LOCATE_EVERY == LOCATE_EVERY - 1
        kind, site, mutated, res = _choose(task, seed, ctx, i)
        r = rngmod.rng(seed, "codeedit-click", ctx, i)
        if locate:
            file_block, tests_block, tail = _show_locate(task, mutated, res["output"])
            head = ("Below is the source of the click package (pallets/click 8.5.1) and a test file "
                    f"{TEST_MODULE}.py.\n\n")
            fixed = counter.count(head + file_block + tests_block + tail)
            text, _ = corpus().filler(counter, max(200, budget - fixed), r,
                                      exclude=(f"click/src/click/{task['file']}",), repos=("click",))
            doc, depths = insert_blocks(text, [(r.uniform(0.15, 0.85), file_block)])
            doc = doc + "\n" + tests_block
        else:
            show, tail = _show(task, mutated, res["output"])
            head = (f"Below is the source of the click package (pallets/click 8.5.1), with the file click/{task['file']} and "
                    f"its test file {TEST_MODULE}.py somewhere inside it.\n\n")
            fixed = counter.count(head + show + tail)
            text, _ = corpus().filler(counter, max(200, budget - fixed), r, exclude=(f"click/src/click/{task['file']}",),
                                      repos=("click",))
            doc, depths = insert_blocks(text, [(r.uniform(0.15, 0.85), show)])
        truth = {"task": task["id"], "name": task["name"], "qualname": task["qualname"], "file": task["file"],
                 "original": task["func"], "kind": kind, "site": site, "variant": "click", "locate": locate}
        return [{"role": "user", "content": head + doc + tail}], truth, {
            "kind": kind, "site": site, "depth": depths[0], "task": task["id"], "family": task["family"], "locate": locate,
            "mutant_output_sha256": hashlib.sha256(res["output"].encode()).hexdigest()}

    return [make_case(ce.NAME, ctx, i, counter, lambda b, i=i: one(i, b), ce.MAX_TOKENS) for i in range(n)]


def _reply_function(block: str, name: str) -> str | None:
    try:
        tree = ast.parse(textwrap.dedent(block))
    except SyntaxError:
        return None
    node = next((x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == name), None)
    if node is None:
        return None
    text = textwrap.dedent(block)
    first = min([node.lineno] + [d.lineno for d in node.decorator_list])
    return "\n".join(text.splitlines()[first - 1:node.end_lineno]) + "\n"


def score_answer(case, answer_text: str, timeout: float = TIMEOUT) -> dict:
    t = case.truth
    task = next(x for x in load_tasks([t["task"]]))
    mutated = mutate(task["file_src"], t["qualname"], t["kind"], t["site"])
    m = {"kind": t["kind"], "block": False, "spliced": False, "timed_out": False, "family": task["family"],
         "task": t["task"],
         "locate": bool(t.get("locate"))}
    ok = 0.0
    block = ce.first_python_block(answer_text)
    func = _reply_function(block, t["name"]) if block is not None else None
    if block is not None:
        m["block"] = True
    if func is not None:
        m["spliced"] = True
        res = run_tests(task["file"], replace(mutated, t["qualname"], func), task["tests"], timeout)
        m["timed_out"] = res["timed_out"]
        ok = 1.0 if res["passed"] else 0.0
    # unintended modification: the reply's function against the original, outside the mutation site
    mutated_iso = _isolated(function_source(mutated, t["qualname"]))
    blocks = [textwrap.dedent(block)] if block is not None else []
    total = ce._edit_changes(t["name"], t["original"], mutated_iso, blocks)[0] if blocks else 0
    m.update({"unintended": 1 if total else 0, "extra_changes": total})
    return {"item_id": case.case_id, "score": ok, "metrics": m}
