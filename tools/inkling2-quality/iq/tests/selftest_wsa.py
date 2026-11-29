"""Self tests for the Phase II gates T, S, U, A (group wsa): the three-valued rule, constants of the old gates,
synthetic compare() runs, `unintended_modification` and `adherent`. CPU only."""
from __future__ import annotations
import ast
import contextlib
import io
import json
import math
import os
import re
import tempfile
import unittest
from .. import cli, report, splitpower, splits, stats
from ..adherence import adherent
from ..tokens import TokenCounter
from . import REGISTRY, codeedit
def _res(kv: str, spec: dict, mutate=None) -> dict:
    """spec {test: n_items}; every item is its own cluster, score 1.0. mutate(test, i, item_kwargs) may edit them."""
    res = report.new_results({"kv": kv, "profile": "full", "seed": 1, "max_context": 1000})
    for t, n in spec.items():
        for i in range(n):
            kw = {"test": t, "ctx": 1000, "item_id": f"{t}-{i}", "cluster": f"{t}-{i}", "prompt_hash": f"{t}{i}",
                  "score": 1.0, "metrics": {}, "finish_reason": "stop"}
            if mutate:
                mutate(t, i, kw)
            report.add_item(res, **kw)
    return res
SPEC = {"needle": 50, "crossfile": 200, "contradiction": 50, "toolcall": 150, "codeedit": 50}
def _cmp(mutate=None, spec=SPEC) -> dict:
    a = _res("a", spec)
    return report.compare(a, _res("b", spec, mutate), floor=_res("floor", spec))
class TriStateTests(unittest.TestCase):
    def test_loss_table(self):
        m = 5.0
        self.assertEqual(report.tri_state(-4.0, 1.0, m, "loss"), "pass")
        self.assertEqual(report.tri_state(-5.0, 1.0, m, "loss"), "pass")
        self.assertEqual(report.tri_state(-6.0, -1.0, m, "loss"), "INCONCLUSIVE")
        self.assertEqual(report.tri_state(-6.0, -5.0, m, "loss"), "INCONCLUSIVE")
        self.assertEqual(report.tri_state(-20.0, -5.1, m, "loss"), "FAIL")
    def test_increase_table(self):
        m = 2.0
        self.assertEqual(report.tri_state(-1.0, 2.0, m, "increase"), "pass")
        self.assertEqual(report.tri_state(-1.0, 3.0, m, "increase"), "INCONCLUSIVE")
        self.assertEqual(report.tri_state(2.0, 6.0, m, "increase"), "INCONCLUSIVE")
        self.assertEqual(report.tri_state(2.1, 6.0, m, "increase"), "FAIL")
    def test_unknown_kind(self):
        with self.assertRaises(ValueError):
            report.tri_state(0, 0, 1, "x")
    def test_old_gate_constants_unchanged(self):
        self.assertEqual((report.G1_MARGIN_PP, report.G2_MARGIN_PP), (5.0, 10.0))
        self.assertEqual((report.G3_RECALL_MARGIN_PP, report.G3_FP_MARGIN_PP), (10.0, 10.0))
        self.assertEqual((report.G4_MAX_KLD, report.G4_MIN_TOP1, report.G4_DEPTH_GROWTH), (0.0100, 0.95, 2.0))
        self.assertEqual(report.G4_CTX_RANGE, (32 * 1024, 256 * 1024))
        self.assertEqual((report.VALID_MIN_ITEMS, report.VALID_MIN_FP8_SCORE), (300, 0.70))
    def test_new_constants(self):
        self.assertEqual((report.TRUNC_MARGIN_PP, report.SEM_MARGIN_PP, report.UNINT_MARGIN_PP, report.ADH_MARGIN_PP),
                         (2.0, 5.0, 5.0, 5.0))
        self.assertTrue(report.TRUNC_GATE_ENFORCED)
class GateCompareTests(unittest.TestCase):
    @staticmethod
    def _lose(n_lost: int):
        def f(t, i, kw):
            if t == "toolcall" and i < n_lost:
                kw["score"] = 0.0
        return f
    def test_identical_runs_pass(self):
        c = _cmp()
        self.assertTrue(c["validity"]["ok"])
        for k in ("T", "S"):
            self.assertEqual(c["gates"][k]["gate"], "pass", k)
        self.assertEqual(c["gates"]["U"]["gate"], "n/a")
        self.assertEqual(c["gates"]["A"]["gate"], "n/a")
        self.assertEqual(c["verdict"], "PASS")
        self.assertIn("tri-state", report.compare_md(c))
    def test_small_nonsignificant_loss_is_inconclusive(self):
        c = _cmp(self._lose(3), dict(SPEC, toolcall=100))  # 3 of 100 toolcall items = 3 pp
        s = c["gates"]["S"]
        self.assertLess(s["lower"], -report.SEM_MARGIN_PP)
        self.assertGreaterEqual(s["upper"], -report.SEM_MARGIN_PP)
        self.assertEqual(s["gate"], "INCONCLUSIVE")
        self.assertEqual(c["verdict"], "INCONCLUSIVE")
        self.assertNotEqual(c["verdict"], "PASS")
    def test_demonstrated_loss_fails(self):
        c = _cmp(self._lose(15), dict(SPEC, toolcall=100))  # 15 of 100 = 15 pp
        self.assertEqual(c["gates"]["S"]["gate"], "FAIL")
        self.assertEqual(c["verdict"], "FAIL")
    def test_decoy_arg_counts_as_semantic_failure(self):
        def f(t, i, kw):
            if t == "toolcall" and i < 23:
                kw["metrics"] = {"decoy_arg": True}
        c = _cmp(f)
        self.assertEqual(c["gates"]["S"]["gate"], "FAIL")
    def test_truncation_gate_fails(self):
        def f(t, i, kw):
            if t == "crossfile" and i < 30:  # 30 of 500 prompts = 6 pp
                kw["finish_reason"] = "length"
        c = _cmp(f)
        t = c["gates"]["T"]
        self.assertGreater(t["lower"], report.TRUNC_MARGIN_PP)
        self.assertEqual(t["gate"], "FAIL")
        self.assertEqual(c["verdict"], "FAIL")
    def test_unintended_gate(self):
        def base(t, i, kw):
            if t == "codeedit":
                kw["metrics"] = {"unintended": 0}
        def worse(t, i, kw):
            if t == "codeedit":
                kw["metrics"] = {"unintended": 1 if i < 25 else 0}
        spec = dict(SPEC, codeedit=100)
        a = _res("a", spec, base)
        c = report.compare(a, _res("b", spec, worse), floor=_res("f", spec, base))
        self.assertEqual(c["gates"]["U"]["gate"], "FAIL")
        c = report.compare(a, _res("b", spec, base), floor=_res("f", spec, base))
        self.assertEqual(c["gates"]["U"]["gate"], "pass")
    def test_adherence_gate(self):
        good, bad = "```python\ndef f():\n    pass\n```", "Here you go:\n```python\ndef f():\n    pass\n```"
        def mk(bad_n):
            def f(t, i, kw):
                if t == "codeedit":
                    kw["answer"] = bad if i < bad_n else good
            return f
        spec = dict(SPEC, codeedit=100)
        a = _res("a", spec, mk(0))
        c = report.compare(a, _res("b", spec, mk(30)), floor=_res("f", spec, mk(0)))
        self.assertEqual(c["gates"]["A"]["gate"], "FAIL")
        c = report.compare(a, _res("b", spec, mk(0)), floor=_res("f", spec, mk(0)))
        self.assertEqual(c["gates"]["A"]["gate"], "pass")
        def trunc(t, i, kw):
            mk(100)(t, i, kw)
            kw["finish_reason"] = "length"
        c = report.compare(a, _res("b", spec, trunc), floor=_res("f", spec, mk(0)))
        self.assertEqual(c["gates"]["A"]["gate"], "n/a")  # truncated replies are skipped
class AdherenceTests(unittest.TestCase):
    def test_needle(self):
        self.assertTrue(adherent("needle", {"answer": "alpha: AB-12\nbeta: CD-34"}, 2))
        self.assertFalse(adherent("needle", {"answer": "alpha: AB-12\nbeta: CD-34\nthanks"}, 2))
        self.assertFalse(adherent("needle", {"answer": "alpha: AB-12"}, 2))
    def test_crossfile(self):
        self.assertTrue(adherent("crossfile", {"answer": "42"}, 1))
        self.assertFalse(adherent("crossfile", {"answer": "The value is\n42"}, 1))
        self.assertFalse(adherent("crossfile", {"answer": "x" * 201}, 1))
    def test_contradiction(self):
        self.assertTrue(adherent("contradiction", {"answer": ' {"conflicts": []} \n'}, 1))
        self.assertFalse(adherent("contradiction", {"answer": '{"conflicts": [], "notes": 1}'}, 1))
        self.assertFalse(adherent("contradiction", {"answer": 'Result: {"conflicts": []}'}, 1))
    def test_codeedit(self):
        blk = "```python\ndef f():\n    pass\n```"
        self.assertTrue(adherent("codeedit", {"answer": blk}, 1))
        self.assertFalse(adherent("codeedit", {"answer": "Fixed:\n" + blk}, 1))
        self.assertFalse(adherent("codeedit", {"answer": blk}, 1) and adherent("codeedit", {"answer": blk, "metrics": {"edits": 2}}, 1))
        self.assertTrue(adherent("codeedit", {"answer": blk + "\n\n" + blk, "metrics": {"edits": 2}}, 1))
    def test_toolcall(self):
        one = json.dumps([{"function": {"name": "f", "arguments": "{}"}}])
        two = json.dumps([{"function": {"name": "f"}}, {"function": {"name": "g"}}])
        self.assertTrue(adherent("toolcall", {"answer": one}, 1))
        self.assertFalse(adherent("toolcall", {"answer": two}, 1))
        self.assertFalse(adherent("toolcall", {"answer": "I will call f"}, 1))
    def test_not_evaluable(self):
        self.assertIsNone(adherent("retention", {"answer": "x"}, 1))
        self.assertIsNone(adherent("needle", {}, 1))
class UnintendedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = codeedit.build(4096, 1234, 4, TokenCounter.approximate("wsa"), "v2")
        cls.single, cls.multi = cases[0], cases[3]
        cls.orig = cls.single.truth["original"]
        task = codeedit._task_map("v2")[cls.single.truth["task"]]
        mut = codeedit.mutate(task["module"], cls.single.truth["kind"], cls.single.truth["site"])
        cls.mutant = ast.get_source_segment(mut, codeedit._func(mut, cls.single.truth["name"]))
    def u(self, body: str) -> dict:
        return codeedit.unintended_modification(self.single, f"```python\n{body}\n```")
    def test_exact_fix(self):
        self.assertEqual(self.u(self.orig), {"unintended": 0, "extra_changes": 0})
    def test_fix_with_renamed_local(self):
        r = self.u(re.sub(r"\benv\b", "result", self.orig))
        self.assertEqual(r["unintended"], 1)
        self.assertGreaterEqual(r["extra_changes"], 1)
    def test_fix_with_changed_default(self):
        r = self.u(self.orig.replace("(cfg)", "(cfg='-')", 1))
        self.assertEqual((r["unintended"], r["extra_changes"]), (1, 1))
    def test_fix_with_extra_helper(self):
        r = self.u(self.orig + "\n\ndef _helper(x):\n    return x")
        self.assertEqual((r["unintended"], r["extra_changes"]), (1, 1))
    def test_fix_with_docstring_and_comment_is_not_a_change(self):
        text = self.orig.replace("    env = {}", '    """Parse."""\n    env = {}  # start empty', 1)
        self.assertEqual(self.u(text)["unintended"], 0)
    def test_wrong_minimal_edit(self):
        self.assertNotEqual(self.mutant, self.orig)
        self.assertEqual(self.u(self.mutant), {"unintended": 0, "extra_changes": 0})
    def test_no_block_is_zero(self):
        self.assertEqual(codeedit.unintended_modification(self.single, "no code")["unintended"], 0)
    def test_multi_exact_and_extra_change(self):
        ed = self.multi.truth["multi"]
        ok = "\n\n".join(f"```python\n{e['original']}\n```" for e in ed)
        self.assertEqual(codeedit.unintended_modification(self.multi, ok)["unintended"], 0)
        first = ed[0]
        changed = ok.replace(first["original"], re.sub(r"\benv\b", "result", first["original"]), 1)
        self.assertEqual(codeedit.unintended_modification(self.multi, changed)["unintended"], 1)
    def test_score_source_carries_metrics_and_same_score(self):
        r = codeedit.score_source(self.single, codeedit.oracle(self.single))
        self.assertEqual(r["score"], 1.0)
        self.assertEqual((r["metrics"]["unintended"], r["metrics"]["extra_changes"]), (0, 0))
        r = codeedit.score_source(self.single, "```python\n" + re.sub(r"\benv\b", "result", self.orig) + "\n```")
        self.assertEqual(r["score"], 1.0)
        self.assertEqual(r["metrics"]["unintended"], 1)
        r = codeedit.score_source(self.multi, codeedit.oracle(self.multi))
        self.assertEqual((r["score"], r["metrics"]["unintended"]), (1.0, 0))
HERE = os.path.dirname(os.path.abspath(__file__))


class SplitTests(unittest.TestCase):
    def test_seed_ranges_disjoint(self):
        names = ("development", "qualification", "holdout")
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                self.assertFalse(set(splits.seeds(a)) & set(splits.seeds(b)), (a, b))
        for n in names:
            self.assertNotIn(1234, splits.seeds(n))
        self.assertEqual(splits.seeds("regression"), (1234,))

    def test_task_partition_disjoint_and_complete(self):
        dev, qual, hold = (set(splits.task_ids(n)) for n in ("development", "qualification", "holdout"))
        self.assertFalse(dev & qual or dev & hold or qual & hold)
        everything = {t["id"] for t in codeedit.load_tasks("v2")}
        self.assertEqual(len(everything), 38)
        self.assertEqual(dev | qual | hold, everything)
        self.assertIsNone(splits.task_ids("regression"))

    def test_build_task_ids_filter_and_default_hashes(self):
        counter = TokenCounter.approximate("selftest")
        ids = splits.task_ids("holdout")
        cases = codeedit.build(32 * 1024, 9000, 6, counter, "v2", task_ids=ids)
        used = {c.truth["task"] for c in cases} | {m["task"] for c in cases for m in c.truth.get("multi", [])}
        self.assertTrue(used and used <= set(ids))
        with open(os.path.join(HERE, "fixtures_full_hashes.json")) as f:
            want = json.load(f)["codeedit"]
        got = {c.case_id: c.prompt_hash for c in REGISTRY["codeedit"].build(32 * 1024, 1234, 2, counter)}
        self.assertEqual(got, want)

    def test_holdout_ledger_refuses_repeat(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ledger.json")
            splits.register_holdout(path, "a", "sig1")
            splits.register_holdout(path, "b", "sig2")
            with self.assertRaises(splits.SplitError):
                splits.register_holdout(path, "a", "sig3")
            with open(path) as f:
                rows = json.load(f)
            self.assertEqual([r["label"] for r in rows], ["a", "b"])
            self.assertEqual(set(rows[0]), {"label", "signature", "utc"})

    def test_run_refuses_seed_outside_split(self):
        err = io.StringIO()
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            rc = cli.main(["run", "--kv", "x", "--out", d, "--engine-bin", "/nonexistent/bin/x", "--model", "/nonexistent/m", "--dry-run", "--split", "qualification", "--seed", "1"])
        self.assertEqual(rc, 2)
        self.assertIn("not in split", err.getvalue())

    def test_run_accepts_seed_in_split_and_holdout_needs_label(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["run", "--kv", "x", "--out", d, "--engine-bin", "/nonexistent/bin/x", "--model", "/nonexistent/m", "--dry-run", "--split", "qualification",
                                       "--seed", "2000"]), 0)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(cli.main(["run", "--kv", "x", "--out", d, "--engine-bin", "/nonexistent/bin/x", "--model", "/nonexistent/m", "--dry-run", "--split", "holdout",
                                           "--seed", "9000"]), 2)


class SplitPowerTests(unittest.TestCase):
    def test_closed_form_se_and_cross_check(self):
        # 40 clusters of 1 item, 4 with |d| = 1: V0 = mean(d^2) = 0.1, SE(K) = sqrt(V0 / K)
        rows = [(1, 1)] * 2 + [(1, -1)] * 2 + [(1, 0)] * 36
        st = splitpower.cluster_stats(rows)
        self.assertAlmostEqual(st["v0"], 0.1)
        self.assertAlmostEqual(splitpower.se_pp(st["v0"], 400), 100 * math.sqrt(0.1 / 400))
        want = {r["true_loss_pp"]: r["p_pass"] for r in stats.power(400, 0.1, 5.0, losses=(0, 3, 5))}
        for e in (0, 3, 5):
            self.assertAlmostEqual(splitpower.p_pass(st["v0"], 400, 5.0, e), want[e])
        k80 = splitpower.clusters_needed(0.1, 5.0)
        self.assertGreaterEqual(splitpower.p_pass(0.1, k80, 5.0, 0.0), 0.80)
        self.assertLess(splitpower.p_pass(0.1, k80 - 1, 5.0, 0.0), 0.80)

    def test_design_effect_with_clustered_items(self):
        # 10 clusters of 4 items; items inside a cluster move together: d = +-4 in 4 clusters, 0 elsewhere
        rows = [(4, 4)] * 2 + [(4, -4)] * 2 + [(4, 0)] * 6
        st = splitpower.cluster_stats(rows)
        self.assertAlmostEqual(st["deff"], 4.0)
        self.assertAlmostEqual(st["icc"], 1.0)

    def test_report_is_labelled_estimate(self):
        recs = [("crossfile", 32768, 1, 1 if i % 10 == 0 else 0, 0, False, False) for i in range(50)]
        recs += [(t, 32768, 1, 0, 0, i == 0, False) for t in ("needle", "contradiction", "toolcall", "codeedit")
                 for i in range(5)]
        text = splitpower.report_md({"recs": {"synthetic": recs}})
        self.assertIn("ESTIMATE", text.splitlines()[0])
        self.assertIn("not repository-disjoint", text)


CLASSES = [TriStateTests, GateCompareTests, AdherenceTests, UnintendedTests, SplitTests, SplitPowerTests]
