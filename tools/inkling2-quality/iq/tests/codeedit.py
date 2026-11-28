"""Test 6: code edit with executable tests. A stdlib-only function from the vendored MIT corpus is mutated (AST),
shown among other corpus files with its authored unittest file and the failing output; the model returns the fixed
function in a ```python block. The scorer splices it by function name and runs the tests in a subprocess
(timeout 20 s, empty env, temp dir). Pass = tests pass. No judge."""
from __future__ import annotations
import ast
import copy
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from .. import corpus as corpus_mod
from .. import rng as rngmod
from .common import corpus, insert_blocks, make_case, text_of

NAME = "codeedit"
MAX_TOKENS = 8192
TIMEOUT = 20
HERE = Path(__file__).resolve().parent.parent.parent / "codeedit"
HEADER = "from __future__ import annotations\n\n"
KINDS = ("cmp_flip", "off_by_one", "wrong_default", "swap_operands")
_FLIP = {ast.Lt: ast.GtE, ast.LtE: ast.Gt, ast.Gt: ast.LtE, ast.GtE: ast.Lt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
_SWAP_BIN = (ast.Sub, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow, ast.LShift, ast.RShift)
_SWAP_CMP = (ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn)


# ------------------------------------------------------------------ tasks
def load_tasks() -> list[dict]:
    """Tasks with the original function source (sha256 checked against tasks.json) and the authored test source."""
    spec = json.loads((HERE / "tasks.json").read_text())["tasks"]
    c = corpus()
    files = {f.key: f for f in c.files}
    out = []
    for t in sorted(spec, key=lambda x: x["id"]):
        src = c.read(files[f"{t['repo']}/{t['path']}"])
        node = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == t["name"])
        seg = ast.get_source_segment(src, node)
        if hashlib.sha256(seg.encode()).hexdigest() != t["function_sha256"]:
            raise corpus_mod.CorpusError(f"{t['id']}: function differs from tasks.json")
        out.append(dict(t, func=seg, module=HEADER + seg + "\n",
                        tests=(HERE / "tests" / f"test_{t['id']}.py").read_text()))
    return out


# ------------------------------------------------------------------ mutators
class _Mutator(ast.NodeTransformer):
    """Applies mutator `kind` at the `site`-th matching node (0-based); `count` ends as the number of sites."""

    def __init__(self, kind: str, site: int):
        self.kind, self.site, self.count = kind, site, 0

    def _hit(self) -> bool:
        hit = self.count == self.site
        self.count += 1
        return hit

    def visit_Compare(self, node):
        self.generic_visit(node)
        if len(node.ops) != 1:
            return node
        op = type(node.ops[0])
        if self.kind == "cmp_flip" and op in _FLIP and self._hit():
            node.ops = [_FLIP[op]()]
        elif self.kind == "swap_operands" and op in _SWAP_CMP and self._hit():
            node.left, node.comparators = node.comparators[0], [node.left]
        return node

    def visit_BinOp(self, node):
        self.generic_visit(node)
        if self.kind == "swap_operands" and isinstance(node.op, _SWAP_BIN) and self._hit():
            node.left, node.right = node.right, node.left
        return node

    def visit_Constant(self, node):
        if self.kind == "off_by_one" and type(node.value) is int and self._hit():
            return ast.copy_location(ast.Constant(node.value + 1), node)
        return node

    def visit_arguments(self, node):
        if self.kind == "wrong_default":
            for i, d in enumerate(node.defaults):
                if isinstance(d, ast.Constant) and d.value is not None and self._hit():
                    v = d.value
                    new = (not v) if isinstance(v, bool) else (v // 2 if isinstance(v, int) else
                                                               (v + 1.0 if isinstance(v, float) else ""))
                    node.defaults[i] = ast.copy_location(ast.Constant(new), d)
        self.generic_visit(node)
        return node


def _apply(tree: ast.Module, kind: str, site: int) -> tuple[ast.Module, int]:
    t = copy.deepcopy(tree)
    m = _Mutator(kind, site)
    t = m.visit(t)
    return ast.fix_missing_locations(t), m.count


def mutant_sites(module_src: str) -> list[tuple[str, int]]:
    """Every (kind, site) the mutators can produce on this module."""
    tree = ast.parse(module_src)
    sites = []
    for kind in KINDS:
        _, n = _apply(tree, kind, -1)
        sites += [(kind, k) for k in range(n)]
    return sites


def mutate(module_src: str, kind: str, site: int) -> str:
    tree, _ = _apply(ast.parse(module_src), kind, site)
    return ast.unparse(tree) + "\n"


# ------------------------------------------------------------------ running tests
def run_unittest(module_src: str, test_src: str, timeout: float = TIMEOUT) -> dict:
    """Write target.py and test_target.py into a fresh temp dir and run unittest in a subprocess with an empty
    environment. Returns {passed, timed_out, output}."""
    with tempfile.TemporaryDirectory(prefix="iq-ce-") as d:
        Path(d, "target.py").write_text(module_src, encoding="utf-8")
        Path(d, "test_target.py").write_text(test_src, encoding="utf-8")
        try:
            p = subprocess.run([sys.executable, "-m", "unittest", "test_target"], cwd=d, env={},
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"passed": False, "timed_out": True, "output": f"timeout after {timeout} s"}
        out = p.stdout.decode("utf-8", "replace").replace(d, ".")
        out = re.sub(r"in \d+\.\d+s", "in 0.000s", out)
        return {"passed": p.returncode == 0, "timed_out": False, "output": out}


_RESULTS: dict = {}


def _mutant_run(task: dict, kind: str, site: int) -> tuple[str, dict]:
    key = (task["id"], kind, site)
    if key not in _RESULTS:
        src = mutate(task["module"], kind, site)
        _RESULTS[key] = (src, run_unittest(src, task["tests"]))
    return _RESULTS[key]


def _choose(task: dict, seed: int, ctx: int, idx: int, ntasks: int) -> tuple[str, int, str, dict]:
    """A (kind, site, mutated module, failing result) for case idx; later rounds of the same task differ."""
    sites = mutant_sites(task["module"])
    prev = _choose(task, seed, ctx, idx - ntasks, ntasks)[:2] if idx >= ntasks else None
    rngmod.rng(seed, NAME, ctx, idx).shuffle(sites)
    # a different kind first, so the 2 mutations of one function differ in character
    if prev:
        sites.sort(key=lambda s: s[0] == prev[0])
    for kind, site in sites:
        if (kind, site) == prev:
            continue
        src, res = _mutant_run(task, kind, site)
        if not res["passed"] and not res["timed_out"]:
            return kind, site, src, res
    raise RuntimeError(f"no failing mutant for {task['id']}")


# ------------------------------------------------------------------ builder
def build(ctx: int, seed: int, n: int, counter) -> list:
    tasks = load_tasks()
    return [make_case(NAME, ctx, i, counter, lambda b, i=i: _one(tasks, ctx, seed, i, counter, b), MAX_TOKENS)
            for i in range(n)]


def _one(tasks, ctx, seed, idx, counter, budget):
    r = rngmod.rng(seed, NAME, ctx, idx)
    task = tasks[idx % len(tasks)]
    kind, site, mutated, res = _choose(task, seed, ctx, idx, len(tasks))
    show = ("# ===== target.py (contains a bug) =====\n" + mutated + "\n# ===== test_target.py =====\n"
            + task["tests"] + "\n# ===== end of target.py and test_target.py =====\n")
    tail = ("\n\nRunning `python -m unittest test_target` on target.py fails:\n\n```\n" + res["output"][-3000:]
            + "\n```\n\nFix the bug in the function `" + task["name"] + "` in target.py. Reply with the complete "
            "corrected function `" + task["name"] + "` in one ```python code block and nothing else.")
    head = ("Below is a part of a code base, with one file `target.py` and its tests `test_target.py` somewhere "
            "inside it.\n\n")
    fixed = counter.count(head + show + tail)
    text, _ = corpus().filler(counter, max(200, budget - fixed), r, exclude=(f"{task['repo']}/{task['path']}",))
    frac = r.uniform(0.15, 0.85)
    doc, depths = insert_blocks(text, [(frac, show)])
    msgs = [{"role": "user", "content": head + doc + tail}]
    truth = {"task": task["id"], "name": task["name"], "original": task["func"], "kind": kind, "site": site}
    return msgs, truth, {"kind": kind, "site": site, "depth": depths[0], "task": task["id"],
                         "mutant_output_sha256": hashlib.sha256(res["output"].encode()).hexdigest()}


# ------------------------------------------------------------------ scoring
_BLOCK = re.compile(r"```(?:python|py)[ \t]*\r?\n(.*?)```", re.S)


def first_python_block(text: str) -> str | None:
    m = _BLOCK.search(text)
    return m.group(1) if m else None


def splice(module_src: str, name: str, new_func_src: str) -> str | None:
    """Replace top-level function `name` in module_src by the function `name` found in new_func_src (by ast).
    None when either side has no such function or the block does not parse."""
    try:
        old = next(n for n in ast.parse(module_src).body if isinstance(n, ast.FunctionDef) and n.name == name)
        new_tree = ast.parse(new_func_src)
        new = next(n for n in new_tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    except (SyntaxError, StopIteration, ValueError):
        return None
    seg = ast.get_source_segment(new_func_src, new)
    lines = module_src.splitlines(keepends=True)
    start = (old.decorator_list[0].lineno if old.decorator_list else old.lineno) - 1
    return "".join(lines[:start]) + seg + "\n" + "".join(lines[old.end_lineno:])


def score_source(case, answer_text: str, timeout: float = TIMEOUT) -> dict:
    """Score the answer text for a case: returns the item dict."""
    task = next(t for t in load_tasks() if t["id"] == case.truth["task"])
    mutated = mutate(task["module"], case.truth["kind"], case.truth["site"])
    m = {"kind": case.truth["kind"], "block": False, "spliced": False, "timed_out": False}
    ok = 0.0
    block = first_python_block(answer_text)
    if block is not None:
        m["block"] = True
        merged = splice(mutated, case.truth["name"], block)
        if merged is not None:
            m["spliced"] = True
            res = run_unittest(merged, task["tests"], timeout)
            m["timed_out"] = res["timed_out"]
            ok = 1.0 if res["passed"] else 0.0
    return {"item_id": case.case_id, "score": ok, "metrics": m}


def score(case, response) -> dict:
    return {"items": [score_source(case, text_of(response))]}


def oracle(case) -> str:
    return "```python\n" + case.truth["original"] + "\n```"
