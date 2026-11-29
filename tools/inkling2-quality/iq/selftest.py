"""Self tests (stdlib unittest). Groups: core, t1-4, t5-7, e2e. CPU only, no network beyond localhost, no GPU."""
from __future__ import annotations

import hashlib
import importlib
import json
import math
import os
import random
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from . import corpus as corpus_mod
from . import engine, mock, rng, runinfo, stats
from .server import ChatClient
from .tokens import TokenCounter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


class CoreTests(unittest.TestCase):
    def test_manifest_verifies(self):
        c = corpus_mod.Corpus()
        n = c.verify()
        self.assertGreater(n, 100)
        m = c.manifest
        self.assertLessEqual(m["total_bytes"], m["cap_bytes"])
        self.assertLessEqual(m["cap_bytes"], 5 * 1024 * 1024)
        # the default filler (basalt, qwen) keeps the original 4 MiB bound; click is opt-in (default_filler false)
        default = [r for r, v in m["repos"].items() if v.get("default_filler", True)]
        self.assertEqual(sorted(default), ["basalt", "qwen"])
        self.assertLessEqual(sum(f["bytes"] for f in m["files"] if f["repo"] in default), 4 * 1024 * 1024)
        for f in m["files"]:
            for k in ("repo", "rev", "license", "sha256", "bytes", "path"):
                self.assertTrue(f.get(k), (k, f["path"]))
            self.assertEqual(f["license"], "BSD-3-Clause" if f["repo"] == "click" else "MIT")
        for r in m["repos"].values():
            self.assertTrue((c.root / r["license_file"]).is_file())

    def test_manifest_detects_tampering(self):
        with tempfile.TemporaryDirectory() as d:
            src = corpus_mod.CORPUS_DIR
            m = json.loads((src / "MANIFEST.json").read_text())
            f0 = m["files"][0]
            dst = Path(d) / f0["file"]
            dst.parent.mkdir(parents=True)
            dst.write_bytes((src / f0["file"]).read_bytes() + b"#x\n")
            (Path(d) / "MANIFEST.json").write_text(json.dumps({**m, "files": [f0]}))
            c = corpus_mod.Corpus(d)
            with self.assertRaises(corpus_mod.CorpusError):
                c.read(c.files[0])

    def test_rng_stable(self):
        want = int.from_bytes(hashlib.sha256(b"7|needle|32768|3").digest()[:8], "big")
        self.assertEqual(rng.derive(7, "needle", 32768, 3), want)
        code = ("import sys; sys.path.insert(0, %r); from iq import rng; print(rng.derive(7,'needle',32768,3))"
                % str(ROOT))
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout.strip()
        self.assertEqual(int(out), want)
        self.assertNotEqual(rng.derive(7, "needle", 32768, 4), want)
        self.assertEqual(rng.rng(1, "a", 2, 3).random(), rng.rng(1, "a", 2, 3).random())

    def test_filler_deterministic_and_sized(self):
        c = corpus_mod.Corpus()
        tc = TokenCounter.approximate()
        t1, u1 = c.filler(tc, 8000, rng.rng(1, "f", 8000, 0))
        t2, u2 = c.filler(tc, 8000, rng.rng(1, "f", 8000, 0))
        t3, _ = c.filler(tc, 8000, rng.rng(2, "f", 8000, 0))
        self.assertEqual(t1, t2)
        self.assertNotEqual(t1, t3)
        self.assertLessEqual(abs(tc.count(t1) - 8000) / 8000, 0.02)
        self.assertTrue(tc.approx)

    def test_filler_cycles_with_distinct_headers(self):
        c = corpus_mod.Corpus()
        tc = TokenCounter.approximate()
        total_tokens = tc.count("x" * c.manifest["total_bytes"])
        _, used = c.filler(tc, int(total_tokens * 1.1), rng.rng(1, "f", 0, 0))
        self.assertEqual(len(used), len(set(used)))

    def test_bootstrap_known_delta(self):
        # 200 prompts x 2 items; fp8 all 1; nvfp4 loses 1 item in 20% of prompts => delta = -10% items * ... exact
        pairs = []
        for c in range(200):
            for j in range(2):
                a = 1.0
                b = 0.0 if (c % 5 == 0 and j == 0) else 1.0
                pairs.append((c, a, b))
        r = stats.paired_cluster_bootstrap(pairs)
        self.assertAlmostEqual(r["delta_pp"], -10.0, places=9)  # 40 lost of 400 items
        self.assertEqual(r["n_items"], 400)
        self.assertLess(r["lower"], r["delta_pp"])
        self.assertGreater(r["upper"], r["delta_pp"])
        self.assertLess(r["upper"] - r["lower"], 10.0)
        self.assertEqual(r, stats.paired_cluster_bootstrap(pairs))  # fixed seed
        zero = stats.paired_cluster_bootstrap([(c, 1.0, 1.0) for c in range(50)])
        self.assertEqual((zero["delta_pp"], zero["lower"], zero["upper"]), (0.0, 0.0, 0.0))

    def test_exact_binomial(self):
        r = stats.exact_binomial(9, 1)
        self.assertAlmostEqual(r["p_loss"], 11 / 1024)
        self.assertAlmostEqual(r["p_two_sided"], 22 / 1024)
        self.assertEqual(stats.exact_binomial(0, 0)["p_loss"], 1.0)
        self.assertAlmostEqual(stats.exact_binomial(5, 5)["p_loss"], 638 / 1024)

    def test_block_bootstrap(self):
        r = stats.block_bootstrap([0.25] * 640)
        self.assertEqual((r["mean"], r["lo"], r["hi"]), (0.25, 0.25, 0.25))
        rnd = random.Random(1)
        v = [rnd.random() for _ in range(1280)]
        r = stats.block_bootstrap(v, reps=2000)
        self.assertLess(r["lo"], r["mean"])
        self.assertGreater(r["hi"], r["mean"])

    def test_power_table(self):
        rows = stats.power(300, 0.08, 5.0)
        self.assertAlmostEqual(rows[0]["se_pp"], 1.633, places=2)
        self.assertAlmostEqual(rows[0]["bound_offset_pp"], 2.686, places=2)
        by = {r["true_loss_pp"]: r for r in rows}
        self.assertAlmostEqual(by[4]["p_fail"], 0.85, delta=0.02)
        self.assertAlmostEqual(by[5]["p_pass"], 0.05, places=2)  # loss exactly at the margin: the bound is the cut
        pp = [r["p_pass"] for r in rows]
        self.assertEqual(pp, sorted(pp, reverse=True))

    def test_power_cli_prints_table(self):
        out = subprocess.run([sys.executable, str(ROOT / "inkling2-quality"), "power", "--n", "300",
                              "--discordance", "0.08", "--margin", "5"], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("P(flagged FAIL)", out.stdout)
        self.assertGreaterEqual(len(out.stdout.splitlines()), 10)

    LINES = ("10 77 -0.5 1.25 77:-0.5 12:-1.5 9:-3.0\n"
             "11 12 -1.5 1.30 77:-0.4 12:-1.5\n")

    def test_row_parser_and_shift(self):
        rows = engine.parse_rows(self.LINES)
        self.assertEqual(len(rows), 2)
        self.assertEqual((rows[0].pos, rows[0].target, rows[0].lp_target, rows[0].lse), (10, 77, -0.5, 1.25))
        self.assertEqual(rows[0].top, {77: -0.5, 12: -1.5, 9: -3.0})
        toks = [0] * 20
        toks[11], toks[12] = 77, 12
        self.assertEqual(engine.pos_shift(rows, toks), 1)  # target == tokens[pos+1]
        toks2 = [0] * 20
        toks2[10], toks2[11] = 77, 12
        self.assertEqual(engine.pos_shift(rows, toks2), 0)  # target == tokens[pos]
        with self.assertRaises(ValueError):
            engine.pos_shift(rows, [5] * 20)
        with self.assertRaises(ValueError):
            engine.parse_rows("1 2 3\n")
        with self.assertRaises(ValueError):
            engine.check_stream(list(range(10)), 8)
        with self.assertRaises(ValueError):
            engine.check_stream([0, engine.N_VOCAB, 2, 3, 4], 0)

    def test_mock_server_round_trip(self):
        def responder(req):
            if req["messages"][-1]["content"] == "refuse":
                return ("error", 400, "request exceeds context capacity")
            if req.get("tools"):
                return {"content": None, "tool_calls": [mock.tool_call("f", {"x": 1})], "finish_reason": "tool_calls"}
            return {"content": "hi " + str(req["seed"]), "prompt_tokens": 123}

        with mock.MockServer(responder) as srv:
            cl = ChatClient(srv.url, timeout=10)
            cl.wait_ready(10)
            r = cl.chat([{"role": "user", "content": "q"}], seed=5, max_tokens=64, effort="low")
            self.assertTrue(r["ok"])
            self.assertEqual((r["content"], r["prompt_tokens"]), ("hi 5", 123))
            sent = srv.requests[-1]
            self.assertEqual((sent["temperature"], sent["seed"], sent["max_tokens"], sent["reasoning_effort"]),
                             (0, 5, 64, "low"))
            r = cl.chat([{"role": "user", "content": "q"}], seed=1, max_tokens=8, tools=[{"type": "function"}])
            self.assertEqual(json.loads(r["tool_calls"][0]["function"]["arguments"]), {"x": 1})
            self.assertEqual(r["finish_reason"], "tool_calls")
            r = cl.chat([{"role": "user", "content": "refuse"}], seed=1, max_tokens=8)
            self.assertFalse(r["ok"])
            self.assertTrue(r["capacity_refused"])
        r = ChatClient("http://127.0.0.1:1", timeout=2).chat([{"role": "user", "content": "q"}], seed=1, max_tokens=8)
        self.assertFalse(r["ok"])
        self.assertFalse(r["capacity_refused"])

    def _fake_bin(self, d: str) -> str:
        p = os.path.join(d, "fake-basalt")
        with open(p, "w") as f:
            f.write(f"#!/bin/sh\nexec {sys.executable} {HERE / 'mock.py'} fake-engine \"$@\"\n")
        os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
        return p

    def test_fake_engine_round_trip(self):
        r = random.Random(3)
        ids = [r.randrange(1000) for _ in range(120)]
        with tempfile.TemporaryDirectory() as d:
            binp = self._fake_bin(d)
            res = {}
            for tag, kv in (("a", "fp8"), ("b", "fp8"), ("c", "nvfp4")):
                sc = engine.EngineScorer(engine_bin=binp, model="m", max_context=4096, kv=kv,
                                         rows_path=os.path.join(d, f"rows-{tag}.txt"),
                                         log_path=os.path.join(d, f"log-{tag}.txt"))
                sc.start(timeout=30)
                try:
                    st1, t1 = sc.score(ids, 100, top=8)
                    st2, t2 = sc.score(ids[:60], 10, top=8)  # second stream: split by byte offset
                finally:
                    sc.stop()
                self.assertEqual((st1, st2), ("ok", "ok"))
                res[tag] = (t1, t2)
            rows1, rows2 = engine.parse_rows(res["a"][0]), engine.parse_rows(res["a"][1])
            self.assertEqual(len(rows1), 120 - 1 - 100)  # FIRST..n-2
            self.assertEqual(len(rows2), 60 - 1 - 10)
            self.assertEqual((rows1[0].pos, rows1[-1].pos), (100, 118))
            self.assertEqual(engine.pos_shift(rows1, ids), 1)
            self.assertEqual(res["a"], res["b"])  # same format: identical rows
            self.assertNotEqual(res["a"][0], res["c"][0])  # other format differs
            self.assertTrue(all(set(r_.top) == set(q.top) for r_, q in zip(rows1, engine.parse_rows(res["c"][0]))))
            self.assertEqual(len(rows1[0].top), 8)
            lps = [math.exp(v) for v in rows1[0].top.values()]
            self.assertAlmostEqual(sum(lps), 1.0, places=3)

    def test_fake_engine_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            sc = engine.EngineScorer(engine_bin=self._fake_bin(d), model="m", max_context=50, kv="fp8",
                                     rows_path=os.path.join(d, "rows.txt"))
            sc.start(timeout=30)
            try:
                st, txt = sc.score(list(range(100)), 10, top=4)
                self.assertEqual(st, "capacity_refused")
                self.assertTrue(txt.startswith("ERR"))
                with self.assertRaises(ValueError):
                    sc.score(list(range(40)), 10, top=0)
            finally:
                sc.stop()

    def test_runinfo(self):
        info = runinfo.collect(argv=["x"], engine_bin="/nix/store/abc-basalt/bin/basalt", model="m", kv="fp8",
                               context=[32768], max_context=40000, seed=1, engine_args=["--a", "b"],
                               basalt_root=None, python="python3", profile="smoke", prompt_hashes={"t": "h"},
                               gpu=False)
        self.assertEqual(info["kv"], "fp8")
        self.assertEqual(info["engine_cmdline_serve"][-2:], ["--a", "b"])
        self.assertEqual(runinfo.store_path("/nix/store/abc-basalt/bin/basalt") is None, False)
        self.assertEqual(runinfo.signature(info), runinfo.signature(dict(info, time_utc="other")))
        self.assertNotEqual(runinfo.signature(info), runinfo.signature(dict(info, seed=2)))


GROUPS = {"core": [CoreTests]}
# later groups register their test modules here; a missing module means the group is not implemented yet
OPTIONAL_GROUPS = {"t1-4": "iq.tests.selftest_t14", "t5-7": "iq.tests.selftest_t57", "e2e": "iq.selftest_e2e", "fix": "iq.tests.selftest_fix", "kldfull": "iq.tests.selftest_kldfull", "power": "iq.tests.selftest_power", "wsa": "iq.tests.selftest_wsa", "click": "iq.selftest_click"}


def _suite(name: str) -> unittest.TestSuite:
    if name in GROUPS:
        classes = GROUPS[name]
    else:
        mod = importlib.import_module(OPTIONAL_GROUPS[name])
        classes = mod.CLASSES
    loader = unittest.TestLoader()
    return unittest.TestSuite(loader.loadTestsFromTestCase(c) for c in classes)


def main(only: str | None) -> int:
    names = [x.strip() for x in only.split(",")] if only else list(GROUPS) + list(OPTIONAL_GROUPS)
    suite = unittest.TestSuite()
    for n in names:
        if n not in GROUPS and n not in OPTIONAL_GROUPS:
            print(f"unknown group {n!r}; groups: core,t1-4,t5-7,e2e,fix,kldfull,power,wsa", file=sys.stderr)
            return 2
        try:
            suite.addTests(_suite(n))
        except ImportError:
            if only:
                print(f"group {n!r} is not implemented in this checkout", file=sys.stderr)
                return 2
            print(f"group {n!r}: not implemented yet, skipped")
    res = unittest.TextTestRunner(verbosity=1).run(suite)
    return 0 if res.wasSuccessful() else 1
