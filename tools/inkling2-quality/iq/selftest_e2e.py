"""Group e2e: the runner end to end on the mock chat server and the fake engine (no GPU, no model). Two synthetic
formats: `oracle` (answers every prompt from the truth) and `degraded` (drops a seeded share of answers)."""
from __future__ import annotations
import argparse
import contextlib
import io
import os
import shutil
import stat
import sys
import tempfile
import unittest
from pathlib import Path

from . import cli, mock, profiles, report, runner
from .server import ChatClient
from .tests import REGISTRY, kld
from .tests.common import prompt_hash
from .tests.selftest_t57 import Toy
from .tokens import TokenCounter

HERE = Path(__file__).resolve().parent
K = 1024
SMALL_FULL = {"needle": {32 * K: 2}, "crossfile": {32 * K: 4}, "contradiction": {32 * K: 3},
              "toolcall": {32 * K: 3}, "codeedit": {32 * K: 2}, "kld": {32 * K: 1}}
COUNTER = TokenCounter(Toy(), "toy")


def _as_response(x):
    return x if isinstance(x, dict) else {"content": x}


def responder(by_hash: dict, drop: float = 0.0, counter: list | None = None):
    def f(body):
        if counter is not None:
            counter.append(1)
        h = prompt_hash(body["messages"])
        case = by_hash[h]
        if drop and int(h[:8], 16) / 2 ** 32 < drop:
            return {"content": ""}
        return _as_response(REGISTRY[case.test].oracle(case))
    return f


def parse(argv: list[str]) -> argparse.Namespace:
    return cli.build_parser().parse_args(["run", *argv])


class E2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="iq-e2e-")
        cls.engine = os.path.join(cls.tmp, "fake-basalt")
        with open(cls.engine, "w") as f:
            f.write(f"#!/bin/sh\nexec {sys.executable} {HERE / 'mock.py'} fake-engine \"$@\"\n")
        os.chmod(cls.engine, os.stat(cls.engine).st_mode | stat.S_IXUSR)
        cls.runs: dict = {}
        for profile, over in (("smoke", None), ("full", {"items": SMALL_FULL})):
            for tag, kv, drop in (("oracle-a", "fp8", 0.0), ("oracle-b", "nvfp4", 0.0), ("degraded", "nvfp4", 0.6)):
                cls.runs[(profile, tag)] = cls._run(profile, over, tag, kv, drop)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @classmethod
    def _args(cls, profile, out, kv, extra=()):
        return parse(["--kv", kv, "--profile", profile, "--out", out, "--engine-bin", cls.engine, "--model", "m",
                      "--seed", "7", *extra])

    @classmethod
    def _run(cls, profile, over, tag, kv, drop, extra=(), out=None, counter=None):
        out = out or os.path.join(cls.tmp, f"{profile}-{tag}")
        a = cls._args(profile, out, kv, extra)
        rs = runner.resolve(a, over)
        cases = runner._chat_cases(rs, a, COUNTER)
        by_hash = {c.prompt_hash: c for lst in cases.values() for _, c in lst}
        n = counter if counter is not None else []
        with mock.MockServer(responder(by_hash, drop, n)) as srv:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = runner.run(a, client=ChatClient(srv.url, timeout=120), counter=COUNTER, overrides=over,
                                argv=["selftest"])
        return {"rc": rc, "out": out, "requests": len(n)}

    def res(self, profile, tag):
        r = self.runs[(profile, tag)]
        self.assertEqual(r["rc"], 0)
        return report.load_results(r["out"])

    def test_smoke_plan_and_counts(self):
        res = self.res("smoke", "oracle-a")
        self.assertTrue(res["complete"])
        counts = {t: s["n"] for t, s in report.per_test_means(res).items()}
        self.assertEqual(counts["crossfile"], 10)
        self.assertEqual(counts["needle"], 4 * 8)
        self.assertEqual(counts["contradiction"], 8)
        self.assertEqual(counts["toolcall"], 8)
        self.assertEqual(counts["codeedit"], 6)
        self.assertEqual(self.runs[("smoke", "oracle-a")]["requests"], 4 + 10 + 8 + 8 + 6)
        e = res["kld"][str(32 * K)]
        self.assertEqual((e["status"], e["n_rows"], e["copy_rows"]), ("ok", profiles.SMOKE_KLD_ROWS, 0))
        self.assertTrue(all(i["score"] == 1.0 for i in res["items"]))
        self.assertEqual(sum(len(v) for v in res["run"]["prompt_hashes"].values()) - 1, 4 + 10 + 8 + 8 + 6)
        summ = Path(self.runs[("smoke", "oracle-a")]["out"], "summary.md").read_text()
        for word in ("kv=fp8", "seed 7", "max-context", "prompt hashes", report.SMOKE_TEXT):
            self.assertIn(word, summ)

    def test_smoke_oracle_vs_oracle_has_no_verdict(self):
        c = report.compare(self.res("smoke", "oracle-a"), self.res("smoke", "oracle-b"), kld_fn=kld.kld_fn)
        self.assertEqual(c["verdict"], report.SMOKE_TEXT)
        self.assertEqual(c["gates"]["G1"]["gate"], "pass")
        self.assertEqual(c["gates"]["G1"]["delta_pp"], 0.0)
        self.assertNotEqual(c["gates"]["G4"]["gate"], "n/a")
        self.assertIn("SMOKE: no verdict", report.compare_md(c))

    def test_smoke_degraded_gates_fail_without_verdict(self):
        c = report.compare(self.res("smoke", "oracle-a"), self.res("smoke", "degraded"), kld_fn=kld.kld_fn)
        self.assertEqual(c["verdict"], report.SMOKE_TEXT)
        self.assertEqual(c["gates"]["G1"]["gate"], "FAIL")

    def test_full_profile_few_items_is_inconclusive(self):
        c = report.compare(self.res("full", "oracle-a"), self.res("full", "oracle-b"), kld_fn=kld.kld_fn)
        self.assertLess(c["validity"]["items_in_G1"], report.VALID_MIN_ITEMS)
        self.assertEqual(c["verdict"], "INCONCLUSIVE")

    def test_full_profile_oracle_vs_degraded_fails(self):
        c = report.compare(self.res("full", "oracle-a"), self.res("full", "degraded"), kld_fn=kld.kld_fn)
        self.assertEqual(c["verdict"], "FAIL")
        self.assertIn("FAIL", report.compare_md(c))

    def test_compare_cli_prints_and_refuses_mismatch(self):
        a, b = self.runs[("smoke", "oracle-a")]["out"], self.runs[("smoke", "oracle-b")]["out"]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli.main(["compare", a, b, "--out", os.path.join(self.tmp, "cmp")])
        self.assertEqual(rc, 0)
        self.assertIn("SMOKE: no verdict", buf.getvalue())
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "cmp", "compare.json")))
        ra, rb = self.res("smoke", "oracle-a"), self.res("smoke", "oracle-b")
        with self.assertRaises(report.CompareError):
            report.compare(ra, dict(rb, run=dict(rb["run"], seed=8)))
        with self.assertRaises(report.CompareError):
            report.compare(ra, dict(rb, run=dict(rb["run"], max_context=1)))
        items = [dict(i) for i in rb["items"]]
        items[0]["prompt_hash"] = "0" * 64
        with self.assertRaises(report.CompareError):
            report.compare(ra, dict(rb, items=items))

    def test_resume_skips_done_and_refuses_other_signature(self):
        r = self.runs[("smoke", "oracle-a")]
        n: list = []
        again = self._run("smoke", None, "oracle-a", "fp8", 0.0, out=r["out"], counter=n)
        self.assertEqual((again["rc"], again["requests"]), (0, 0))
        n2: list = []
        other = self._run("smoke", None, "oracle-a", "fp8", 0.0, out=r["out"], counter=n2, extra=("--seed", "9"))
        self.assertEqual((other["rc"], other["requests"]), (2, 0))

    def test_budget_aborts_and_saves_partial(self):
        r = self._run("smoke", None, "budget", "fp8", 0.0, extra=("--budget-seconds", "1e-9"))
        self.assertEqual(r["rc"], 3)
        res = report.load_results(r["out"])
        self.assertFalse(res["complete"])
        self.assertIn("budget", res["aborted"])

    def test_dry_run_starts_nothing(self):
        out = os.path.join(self.tmp, "dry")
        a = self._args("smoke", out, "fp8", ("--dry-run",))
        a.engine_bin, a.model = "/nonexistent", "/nonexistent"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = runner.run(a)
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.exists(os.path.join(out, "results.json")))
        self.assertTrue(os.path.exists(os.path.join(out, "plan.json")))
        text = buf.getvalue()
        self.assertIn("ESTIMATE", text)
        est = profiles.estimate_seconds(profiles.plan_items("smoke"), "smoke")
        self.assertLess(est, profiles.SMOKE_BUDGET_SECONDS)


CLASSES = [E2E]
