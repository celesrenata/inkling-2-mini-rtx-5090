"""Test 6: code edit with executable tests. A stdlib-only function from the vendored MIT corpus is mutated (AST),
shown among other corpus files with its authored unittest file and the failing output; the model returns the fixed
function in a ```python block. The scorer splices it by function name and runs the tests in a subprocess
(timeout 20 s, empty env, temp dir). Pass = tests pass. No judge."""
from __future__ import annotations
import ast
import copy
import difflib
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
MULTI_EVERY = 4  # variant v2: every 4th case is a multi-edit item
HERE = Path(__file__).resolve().parent.parent.parent / "codeedit"
HEADER = "from __future__ import annotations\n\n"
KINDS = ("cmp_flip", "off_by_one", "wrong_default", "swap_operands")
_FLIP = {ast.Lt: ast.GtE, ast.LtE: ast.Gt, ast.Gt: ast.LtE, ast.GtE: ast.Lt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
_SWAP_BIN = (ast.Sub, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow, ast.LShift, ast.RShift)
_SWAP_CMP = (ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn)


# ------------------------------------------------------------------ tasks
def load_tasks(variant: str = "v1", task_ids=None) -> list[dict]:
    """Tasks with the original function source (sha256 checked against tasks.json) and the authored test source.
    variant "v2" adds the tasks of tasks2.json (tests in tests2/); "v1" is the 10 tasks of the `full` profile.
    `task_ids` (default None = all) keeps only those ids."""
    if variant == "click":
        from .. import codeedit_click
        return codeedit_click.load_tasks(task_ids)
    spec = [dict(t, tests_dir="tests") for t in json.loads((HERE / "tasks.json").read_text())["tasks"]]
    if variant == "v2":
        spec += [dict(t, tests_dir="tests2") for t in json.loads((HERE / "tasks2.json").read_text())["tasks"]]
    elif variant != "v1":
        raise ValueError(f"unknown codeedit variant {variant!r}")
    c = corpus()
    files = {f.key: f for f in c.files}
    out = []
    for t in sorted(spec, key=lambda x: x["id"]):
        if task_ids is not None and t["id"] not in task_ids:
            continue
        src = c.read(files[f"{t['repo']}/{t['path']}"])
        node = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == t["name"])
        seg = ast.get_source_segment(src, node)
        if hashlib.sha256(seg.encode()).hexdigest() != t["function_sha256"]:
            raise corpus_mod.CorpusError(f"{t['id']}: function differs from tasks.json")
        out.append(dict(t, func=seg, module=HEADER + seg + "\n",
                        tests=(HERE / t["tests_dir"] / f"test_{t['id']}.py").read_text()))
    return out


_TASK_MAPS: dict = {}


def _task_map(variant: str) -> dict:
    if variant not in _TASK_MAPS:
        _TASK_MAPS[variant] = {t["id"]: t for t in load_tasks(variant)}
    return _TASK_MAPS[variant]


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
        out = p.stdout.decode("utf-8", "replace").replace(os.path.realpath(d), ".").replace(d, ".")
        out = re.sub(r"in \d+\.\d+s", "in 0.000s", out)
        return {"passed": p.returncode == 0, "timed_out": False, "output": out}


_RESULTS: dict = {}


def _mutant_run(task: dict, kind: str, site: int) -> tuple[str, dict]:
    key = (task["id"], kind, site)
    if key not in _RESULTS:
        src = mutate(task["module"], kind, site)
        _RESULTS[key] = (src, run_unittest(src, task["tests"]))
    return _RESULTS[key]


def _choose(task: dict, seed: int, ctx: int, idx: int, ntasks: int, name: str = NAME) -> tuple[str, int, str, dict]:
    """A (kind, site, mutated module, failing result) for case idx; later rounds of the same task differ."""
    sites = mutant_sites(task["module"])
    prev = _choose(task, seed, ctx, idx - ntasks, ntasks, name)[:2] if idx >= ntasks else None
    rngmod.rng(seed, name, ctx, idx).shuffle(sites)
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
def build(ctx: int, seed: int, n: int, counter, variant: str = "v1", task_ids=None) -> list:
    """v1: the `full` profile's cases. v2: tasks of tasks.json + tasks2.json; every 4th case (index 3, 7, ...) is a
    multi-edit item (two functions from different tasks, both buggy), the others are single edits."""
    if variant == "click":   # package-level tasks on the vendored pallets/click (iq/codeedit_click.py)
        from .. import codeedit_click
        return codeedit_click.build_cases(ctx, seed, n, counter, task_ids)
    tasks = load_tasks(variant, task_ids)
    if not tasks:
        raise ValueError("no code-edit tasks selected")
    if variant == "v1":
        return [make_case(NAME, ctx, i, counter, lambda b, i=i: _one(tasks, ctx, seed, i, counter, b), MAX_TOKENS)
                for i in range(n)]
    return [make_case(NAME, ctx, i, counter, lambda b, i=i: _one_v2(tasks, ctx, seed, i, counter, b), MAX_TOKENS)
            for i in range(n)]


def _one_v2(tasks, ctx, seed, idx, counter, budget):
    if idx % MULTI_EVERY != MULTI_EVERY - 1:
        msgs, truth, meta = _one(tasks, ctx, seed, idx - idx // MULTI_EVERY, counter, budget)
        return msgs, dict(truth, variant="v2"), dict(meta, edits=1)
    return _one_multi(tasks, ctx, seed, idx, counter, budget)


def _rename(text: str, suffix: str) -> str:
    """Show a task's files as target_<suffix>.py / test_target_<suffix>.py."""
    text = re.sub(r"\btest_target\b", f"test_target_{suffix}", text)
    return re.sub(r"\btarget\b", f"target_{suffix}", text)


def _one_multi(tasks, ctx, seed, idx, counter, budget):
    r = rngmod.rng(seed, NAME + "-multi", ctx, idx)
    m, n = idx // MULTI_EVERY, len(tasks)
    a = tasks[(2 * m) % n]
    b = next(t for t in (tasks[(2 * m + n // 2 + j) % n] for j in range(n)) if t["name"] != a["name"])
    edits = []
    for slot, (task, suffix) in enumerate(((a, "a"), (b, "b"))):
        kind, site, mutated, res = _choose(task, seed, ctx, 2 * m + slot, 10 ** 9, NAME + "-multi")
        edits.append({"task": task["id"], "name": task["name"], "original": task["func"], "kind": kind,
                      "site": site, "suffix": suffix, "mutated": mutated, "tests": task["tests"], "res": res,
                      "repo": task["repo"], "path": task["path"]})
    shows = [(f"# ===== target_{e['suffix']}.py (contains a bug) =====\n" + e["mutated"]
              + f"\n# ===== test_target_{e['suffix']}.py =====\n" + _rename(e["tests"], e["suffix"])
              + f"\n# ===== end of target_{e['suffix']}.py and test_target_{e['suffix']}.py =====\n") for e in edits]
    tail = "".join(f"\n\nRunning `python -m unittest test_target_{e['suffix']}` on target_{e['suffix']}.py fails:\n\n```\n"
                   + _rename(e["res"]["output"][-2500:], e["suffix"]) + "\n```" for e in edits)
    tail += ("\n\nFix the bug in the function `" + a["name"] + "` in target_a.py and the bug in the function `"
             + b["name"] + "` in target_b.py. Reply with the two complete corrected functions, each in its own "
             "```python code block, in that order, and nothing else.")
    head = ("Below is a part of a code base, with two files `target_a.py` and `target_b.py` and their tests "
            "`test_target_a.py` and `test_target_b.py` somewhere inside it.\n\n")
    fixed = counter.count(head + "".join(shows) + tail)
    text, _ = corpus().filler(counter, max(200, budget - fixed), r,
                              exclude=tuple(f"{e['repo']}/{e['path']}" for e in edits))
    f1, f2 = r.uniform(0.1, 0.4), r.uniform(0.6, 0.9)
    doc, depths = insert_blocks(text, [(f1, shows[0]), (f2, shows[1])])
    keep = ("task", "name", "original", "kind", "site")
    truth = {"task": a["id"], "name": a["name"], "original": a["func"], "kind": edits[0]["kind"],
             "site": edits[0]["site"], "variant": "v2", "multi": [{k: e[k] for k in keep} for e in edits]}
    return [{"role": "user", "content": head + doc + tail}], truth, {
        "kind": "multi", "edits": 2, "tasks": [e["task"] for e in edits], "depths": depths,
        "mutant_output_sha256": [hashlib.sha256(e["res"]["output"].encode()).hexdigest() for e in edits]}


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


def _func(src: str, name: str) -> ast.FunctionDef | None:
    try:
        return next((n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == name), None)
    except (SyntaxError, ValueError):
        return None
def _stmts(fn: ast.FunctionDef) -> list[str]:
    body = list(fn.body)
    if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
            and isinstance(body[0].value.value, str):
        body = body[1:]
    return [ast.unparse(x) for x in body]
def _signature(fn: ast.FunctionDef) -> tuple:
    return (fn.name, ast.dump(fn.args), tuple(ast.dump(d) for d in fn.decorator_list))
def _edit_changes(name: str, original: str, mutated_module: str, blocks: list[str]) -> tuple[int, bool]:
    """(extra changes, found) for one edit: the first block that defines `name` is compared with the original."""
    orig, mut = _func(original, name), _func(mutated_module, name)
    for b in blocks:
        new = _func(b, name)
        if new is None or orig is None or mut is None:
            continue
        n = 0
        if _signature(new) != _signature(orig):
            n += 1
        o, m, w = _stmts(orig), _stmts(mut), _stmts(new)
        site = {i for i in range(len(o)) if i >= len(m) or o[i] != m[i]}
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, o, w, autojunk=False).get_opcodes():
            if tag == "equal":
                continue
            n += sum(1 for i in range(i1, i2) if i not in site) + max(0, (j2 - j1) - (i2 - i1))
        return n, True
    return 0, False
def _extra_names(blocks: list[str], allowed: set) -> int:
    n = 0
    for b in blocks:
        try:
            body = ast.parse(b).body
        except (SyntaxError, ValueError):
            continue
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                n += node.name not in allowed
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                n += len(node.targets) if isinstance(node, ast.Assign) else 1
    return n
def unintended_modification(case, answer_text: str) -> dict:
    """Did a reply change more than the bug? {"unintended": 0/1, "extra_changes": n}. For each spliced function:
    the signature (name, args with defaults, decorators) differs from truth["original"], or a body statement outside
    the mutation site differs from the original (ast.unparse, docstrings and comments ignored, matched with
    difflib.SequenceMatcher; the site is where the original and the mutant differ), or inserted statements; plus
    every extra top-level def, class or assignment in the blocks. A wrong but minimal edit is 0: that is a score
    failure, not a modification."""
    blocks = _BLOCK.findall(answer_text) if case.truth.get("multi") else (
        [first_python_block(answer_text)] if first_python_block(answer_text) is not None else [])
    if case.truth.get("multi"):
        tasks = _task_map("v2")
        edits = [(e["name"], e["original"], mutate(tasks[e["task"]]["module"], e["kind"], e["site"]))
                 for e in case.truth["multi"]]
    else:
        task = _task_map(case.truth.get("variant", "v1"))[case.truth["task"]]
        edits = [(case.truth["name"], case.truth["original"],
                  mutate(task["module"], case.truth["kind"], case.truth["site"]))]
    total = 0
    for name, original, mutated in edits:
        total += _edit_changes(name, original, mutated, blocks)[0]
    if any(_func(b, e[0]) is not None for b in blocks for e in edits):
        total += _extra_names(blocks, {e[0] for e in edits})
    return {"unintended": 1 if total else 0, "extra_changes": total}
def score_source(case, answer_text: str, timeout: float = TIMEOUT) -> dict:
    """Score the answer text for a case: returns the item dict."""
    if case.truth.get("variant") == "click":
        from .. import codeedit_click
        return codeedit_click.score_answer(case, answer_text, timeout)
    if case.truth.get("multi"):
        return _score_multi(case, answer_text, timeout)
    task = _task_map(case.truth.get("variant", "v1"))[case.truth["task"]]
    mutated = mutate(task["module"], case.truth["kind"], case.truth["site"])
    m = {"kind": case.truth["kind"], "block": False, "spliced": False, "timed_out": False,
         "task": case.truth["task"]}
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
    m.update(unintended_modification(case, answer_text))
    return {"item_id": case.case_id, "score": ok, "metrics": m}


def _score_multi(case, answer_text: str, timeout: float) -> dict:
    """1.0 only when every edit's function is found in some python block, spliced, and its test file passes."""
    tasks = _task_map("v2")
    blocks = _BLOCK.findall(answer_text)
    m = {"kind": "multi", "block": bool(blocks), "spliced": False, "timed_out": False,
         "edits": len(case.truth["multi"]), "fixed": 0, "task": "+".join(e["task"] for e in case.truth["multi"])}
    spliced = 0
    for e in case.truth["multi"]:
        task = tasks[e["task"]]
        mutated = mutate(task["module"], e["kind"], e["site"])
        merged = next((x for x in (splice(mutated, e["name"], b) for b in blocks) if x is not None), None)
        if merged is None:
            continue
        spliced += 1
        res = run_unittest(merged, task["tests"], timeout)
        m["timed_out"] = m["timed_out"] or res["timed_out"]
        m["fixed"] += bool(res["passed"])
    m["spliced"] = spliced == m["edits"]
    m.update(unintended_modification(case, answer_text))
    return {"item_id": case.case_id, "score": 1.0 if m["fixed"] == m["edits"] else 0.0, "metrics": m}


def score(case, response) -> dict:
    return {"items": [score_source(case, text_of(response))]}


def oracle(case) -> str:
    if case.truth.get("multi"):
        return "\n\n".join("```python\n" + e["original"] + "\n```" for e in case.truth["multi"])
    return "```python\n" + case.truth["original"] + "\n```"
