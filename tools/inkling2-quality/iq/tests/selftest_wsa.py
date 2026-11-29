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
import shutil
import subprocess
from .. import cli, gpusample, mock, pairing, report, runner, splitpower, splits, stats
from ..server import ChatClient
from .common import prompt_hash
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


K = 1024
OVER = {"items": {"needle": {32 * K: 1}, "crossfile": {32 * K: 2}, "contradiction": {32 * K: 2},
                  "toolcall": {32 * K: 2}, "codeedit": {32 * K: 1}}}
def _args(out, *extra, seed="7"):
    return cli.build_parser().parse_args(["run", "--kv", "x", "--profile", "full", "--out", out, "--engine-bin", "/x/bin/b",
                                          "--model", "m", "--seed", seed, *extra])
def _mock_run(out: str, cpt: float, *extra, seed="7", label=None, timings=None, bodies=None) -> dict:
    """One `full` run of OVER on an oracle mock server; cpt = chars per token of the approximate counter."""
    counter = TokenCounter.approximate("selftest", cpt)
    runner._CASES.clear()  # the case cache keys all approximate counters alike; these runs differ in chars/token
    a = _args(out, *extra, *(["--label", label] if label else []), seed=seed)
    rs = runner.resolve(a, OVER)
    cases = runner._chat_cases(rs, a, counter)
    by_hash = {c.prompt_hash: c for lst in cases.values() for _, c in lst}
    def respond(body):
        r = REGISTRY[by_hash[prompt_hash(body["messages"])].test].oracle(by_hash[prompt_hash(body["messages"])])
        r = r if isinstance(r, dict) else {"content": r}
        return dict(r, timings=timings) if timings else r
    with mock.MockServer(respond) as srv:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = runner.run(a, client=ChatClient(srv.url, timeout=120), counter=counter, overrides=OVER, argv=["selftest"])
        if bodies is not None:
            bodies.extend(srv.requests)
    assert rc == 0, rc
    return report.load_results(out)
class PairingTests(unittest.TestCase):
    def test_semantic_key_stable_across_tokenizers_for_all_builders(self):
        c34, c42 = TokenCounter.approximate("a", 3.4), TokenCounter.approximate("b", 4.2)
        for name, mod in REGISTRY.items():
            a, b = mod.build(32 * K, 1234, 2, c34), mod.build(32 * K, 1234, 2, c42)
            self.assertEqual([c.case_id for c in a], [c.case_id for c in b], name)
            self.assertEqual([pairing.semantic_key(name, c.truth) for c in a],
                             [pairing.semantic_key(name, c.truth) for c in b], name)
    def test_semantic_key_differs_across_seeds_and_the_layout_fields_are_the_only_exemption(self):
        c = TokenCounter.approximate("a", 3.4)
        for name in ("needle", "crossfile", "toolcall"):
            k1 = [pairing.semantic_key(name, x.truth) for x in REGISTRY[name].build(32 * K, 1, 2, c)]
            k2 = [pairing.semantic_key(name, x.truth) for x in REGISTRY[name].build(32 * K, 2, 2, c)]
            self.assertNotEqual(k1, k2, name)
        truth = REGISTRY["needle"].build(32 * K, 1, 1, c)[0].truth
        changed = json.loads(json.dumps(truth))
        changed["needles"][0]["code"] = "ZZZ"
        self.assertNotEqual(pairing.semantic_key("needle", truth), pairing.semantic_key("needle", changed))
class CrossModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="iq-wsa-xm-")
        cls.ref = _mock_run(os.path.join(cls.tmp, "ref"), 3.4, label="inkling")
        cls.other = _mock_run(os.path.join(cls.tmp, "other"), 4.2, label="qwen")
        cls.seed8 = _mock_run(os.path.join(cls.tmp, "seed8"), 4.2, seed="8")
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)
    def test_runs_store_pairing_and_speed_fields(self):
        it = self.ref["items"][0]
        self.assertTrue(it["semantic_key"] and it["prompt_tokens"] and it["seconds"] >= 0)
        self.assertNotIn("timings", it)
    def test_pairs_runs_with_different_prompt_hashes(self):
        ha = {i["prompt_hash"] for i in self.ref["items"]}
        hb = {i["prompt_hash"] for i in self.other["items"]}
        self.assertTrue(ha - hb and hb - ha)  # the filler differs with the tokenizer, so some prompt hashes differ
        with self.assertRaises(report.CompareError):
            report.compare(self.ref, self.other)
        c = report.compare(self.ref, self.other, cross_model=True)
        self.assertEqual((c["a_kv"], c["b_kv"]), ("inkling", "qwen"))
        self.assertEqual(c["gates"]["G4"]["gate"], "n/a")
        self.assertTrue(c["gates"]["G1"]["n_items"] > 0)
        self.assertIn("decision aid", report.compare_md(c))
        self.assertTrue(c["prompt_tokens_ratio"])
    def test_refuses_kld_entries(self):
        withkld = dict(self.other, kld={"32768": {"status": "ok"}})
        with self.assertRaises(report.CompareError):
            report.compare(self.ref, withkld, cross_model=True)
    def test_refuses_mismatched_seed(self):
        with self.assertRaises(report.CompareError):
            report.compare(self.ref, self.seed8, cross_model=True)
    def test_refuses_missing_key_unless_allowed(self):
        stripped = json.loads(json.dumps(self.other))
        for i in stripped["items"]:
            i.pop("semantic_key")
        with self.assertRaises(report.CompareError):
            report.compare(self.ref, stripped, cross_model=True)
        self.assertIn("gates", report.compare(self.ref, stripped, cross_model=True, allow_missing_key=True))
    def test_refuses_a_different_task_behind_the_same_id(self):
        bad = json.loads(json.dumps(self.other))
        bad["items"][0]["semantic_key"] = "0" * 64
        with self.assertRaises(report.CompareError):
            report.compare(self.ref, bad, cross_model=True)
    def test_compare_models_command(self):
        for name in ("ref", "other"):
            self.assertTrue(os.path.isdir(os.path.join(self.tmp, name)))
        out = os.path.join(self.tmp, "cmp")
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            rc = cli.main(["compare-models", os.path.join(self.tmp, "ref"), os.path.join(self.tmp, "other"), "--out", out])
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.exists(os.path.join(out, "compare.md")))
        self.assertIn("decision aid", buf.getvalue())
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(["compare-models", os.path.join(self.tmp, "ref"), os.path.join(self.tmp, "seed8")]), 2)
class DryRunCounterTests(unittest.TestCase):
    def test_endpoint_dry_run_uses_approximate_counter_without_connecting(self):
        import types
        a = types.SimpleNamespace(endpoint="http://127.0.0.1:1", dry_run=True, tokenize_url=None)
        orig = TokenCounter.remote
        TokenCounter.remote = classmethod(lambda cls, *x, **k: (_ for _ in ()).throw(AssertionError("contacted endpoint")))
        try:
            c = runner.make_counter(a)
        finally:
            TokenCounter.remote = orig
        self.assertTrue(c.approx)
        self.assertIn("not contacted", c.reason)
class RunOptionTests(unittest.TestCase):
    def _bodies(self, *extra):
        bodies: list = []
        with tempfile.TemporaryDirectory() as d:
            _mock_run(os.path.join(d, "r"), 3.4, *extra, bodies=bodies)
        self.assertTrue(bodies)
        return bodies
    def test_defaults_send_effort_low_and_temperature_zero(self):
        b = self._bodies()
        self.assertTrue(all(x["reasoning_effort"] == "low" and x["temperature"] == 0 for x in b))
    def test_effort_default_omits_reasoning_effort(self):
        self.assertTrue(all("reasoning_effort" not in x and x["temperature"] == 0 for x in self._bodies("--effort", "default")))
    def test_temperature_default_omits_temperature_and_a_number_is_sent(self):
        self.assertTrue(all("temperature" not in x and x["reasoning_effort"] == "low"
                            for x in self._bodies("--temperature", "default")))
        self.assertTrue(all(x["temperature"] == 0.6 for x in self._bodies("--temperature", "0.6")))
    def test_run_info_records_options_only_when_non_default(self):
        with tempfile.TemporaryDirectory() as d:
            base = _mock_run(os.path.join(d, "a"), 3.4)["run"]
            dflt = _mock_run(os.path.join(d, "b"), 3.4, "--effort", "default", "--temperature", "default")["run"]
        self.assertNotIn("temperature", base)
        self.assertEqual((dflt["effort"], dflt["temperature"]), ("default", "default"))
        self.assertNotEqual(base["signature"], dflt["signature"])
    def test_bad_temperature_is_refused(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(["run", "--kv", "x", "--out", d, "--engine-bin", "/x/bin/b", "--model", "/x/m",
                                       "--dry-run", "--temperature", "warm"]), 2)
    def test_timings_are_stored_and_summarized(self):
        tm = {"prompt_per_second": 100.0, "predicted_per_second": 20.0}
        with tempfile.TemporaryDirectory() as d:
            res = _mock_run(os.path.join(d, "t"), 3.4, timings=tm)
            self.assertEqual(res["items"][0]["timings"], tm)
            md = report.speed_md(res)
            self.assertIn("| crossfile | 32K | 2 | 2 | 100.0 | 20.0 |", md)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(["speed-summary", os.path.join(d, "t")]), 0)
            self.assertTrue(os.path.exists(os.path.join(d, "t", "speed-summary.md")))
class GpuSampleTests(unittest.TestCase):
    ROWS = ["2026/11/29 10:00:00.000, 100.0, 1000, 10, 2000", "2026/11/29 10:00:01.000, 200.0, 1500, 50, 2100",
            "2026/11/29 10:00:02.000, 300.0, 3000, 90, 2200", "2026/11/29 10:00:03.000, [N/A], 2000, 40, 2100",
            "2026/11/29 10:00:04.000, 100.0, 1200, 5, 1900"]
    def _csv(self, d):
        path = os.path.join(d, "gpu.csv")
        with open(path, "w") as f:
            f.write("\n".join(self.ROWS) + "\n")
        return path
    def test_hand_computed_summary(self):
        import datetime as dt
        with tempfile.TemporaryDirectory() as d:
            g = gpusample.summarize(self._csv(d))
            # power samples 100, 200, 300 (1 s apart), the N/A row skipped, then 100 two seconds later:
            # trapezoids 150 + 250 + (300 + 100) / 2 * 2 = 800 J
            self.assertEqual(g["samples"], 5)
            self.assertAlmostEqual(g["energy_j"], 150 + 250 + 400)
            self.assertAlmostEqual(g["mean_power_w"], 175.0)
            self.assertEqual((g["max_power_w"], g["peak_mem_mib"]), (300.0, 3000.0))
            self.assertAlmostEqual(g["seconds"], 4.0)
            t = dt.datetime(2026, 11, 29, 10, 0, 1).timestamp()
            w = gpusample.summarize(self._csv(d), t, t + 1)  # rows at +1 s and +2 s
            self.assertEqual(w["samples"], 2)
            self.assertAlmostEqual(w["energy_j"], 250.0)
class ScriptTests(unittest.TestCase):
    PATH = os.path.join(os.path.dirname(os.path.dirname(HERE)), "run-qwen-baseline.sh")
    @unittest.skipUnless(shutil.which("bash"), "bash not available")
    def test_bash_syntax(self):
        r = subprocess.run(["bash", "-n", self.PATH], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
    def test_script_is_marked_not_executed_and_strict(self):
        text = open(self.PATH).read()
        self.assertIn("set -euo pipefail", text)
        self.assertIn("NOT EXECUTED", text)
        self.assertTrue(os.access(self.PATH, os.X_OK))
CLASSES = [TriStateTests, GateCompareTests, AdherenceTests, UnintendedTests, SplitTests, SplitPowerTests, PairingTests,
           CrossModelTests, RunOptionTests, DryRunCounterTests, GpuSampleTests, ScriptTests]
