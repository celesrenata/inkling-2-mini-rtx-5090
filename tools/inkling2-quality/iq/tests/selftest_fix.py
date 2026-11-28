"""Self tests for the smoke-run fixes (group fix): answer/finish storage, truncation reporting, max_tokens, KV pool
refusal cause. CPU only."""
from __future__ import annotations
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from .. import engine, profiles, report, runner
from ..tokens import TokenCounter
from . import REGISTRY, kld
HERE = Path(__file__).resolve().parent.parent
POOL_LINES = {
    "fp8": "basalt inkling2: KV pool: 178 MiB, 8192 positions across the 1 slot (8192 a slot when all are full; one slot can reach 8192)",
    "nvfp4": "basalt inkling2: KV pool: 178 MiB, 12280 positions across the 1 slot (12280 a slot when all are full; one slot can reach 12280)",
}
def _res(kv, rows):
    r = report.new_results({"kv": kv, "profile": "full", "seed": 1, "max_context": 9})
    for i, (test, score, fin) in enumerate(rows):
        report.add_item(r, test=test, ctx=1, item_id=f"{test}-{i}", cluster=f"c{i}", prompt_hash=f"h{i}", score=score,
                        answer="x" * 5000, finish_reason=fin, completion_tokens=7)
    return r
class FixTests(unittest.TestCase):
    def test_max_tokens(self):
        want = {"needle": 6144, "crossfile": 6144, "toolcall": 6144, "retention": 6144, "contradiction": 8192,
                "codeedit": 8192}
        for t, n in want.items():
            self.assertEqual(REGISTRY[t].MAX_TOKENS, n, t)
        self.assertGreater(profiles.MAX_CONTEXT_HEADROOM, 8192)
    def test_item_stores_answer_finish_tokens(self):
        r = _res("fp8", [("needle", 1.0, "length")])
        it = r["items"][0]
        self.assertEqual((len(it["answer"]), it["answer_truncated"]), (report.ANSWER_MAX_CHARS, True))
        self.assertEqual((it["finish_reason"], it["completion_tokens"]), ("length", 7))
    def test_answer_text_falls_back_to_tool_calls(self):
        self.assertEqual(runner._answer_text({"content": "hi", "tool_calls": None}), "hi")
        self.assertIn("f", runner._answer_text({"content": None, "tool_calls": [{"name": "f"}]}))
        self.assertEqual(runner._answer_text({"content": None, "tool_calls": None}), "")
    def test_summary_and_means_exclude_truncated(self):
        r = _res("fp8", [("needle", 0.0, "length"), ("needle", 1.0, "stop"), ("needle", 1.0, "stop"),
                         ("crossfile", 1.0, "stop")])
        m = report.per_test_means(r)["needle"]
        self.assertEqual((m["n"], m["truncated"], m["n_excl"]), (3, 1, 2))
        self.assertAlmostEqual(m["mean"], 2 / 3)
        self.assertEqual(m["mean_excl"], 1.0)
        self.assertEqual(report.truncation_counts(r), {"total": 1, "by_test": {"needle": 1}})
        self.assertIn("finish=length", report.summary_md(r))
    def test_compare_reports_truncation_both_ways(self):
        a = _res("fp8", [("needle", 1.0, "stop"), ("needle", 1.0, "stop"), ("needle", 1.0, "stop")])
        b = _res("nvfp4", [("needle", 0.0, "length"), ("needle", 1.0, "stop"), ("needle", 1.0, "stop")])
        c = report.compare(a, b)
        t = c["truncation"]
        self.assertEqual((t["a"]["total"], t["b"]["total"]), (0, 1))
        n = t["tests"]["needle"]
        self.assertEqual((n["all"]["n"], n["all"]["a"], n["all"]["b"]), (3, 1.0, 2 / 3))
        self.assertEqual((n["excl_truncated"]["n"], n["excl_truncated"]["b"]), (2, 1.0))
        self.assertEqual((n["truncated_a"], n["truncated_b"]), (0, 1))
        md = report.compare_md(c)
        self.assertIn("excluding truncated n=2", md)
    def test_old_results_without_finish_still_report(self):
        r = report.new_results({"kv": "fp8", "profile": "full"})
        r["items"].append({"test": "needle", "ctx": 1, "item_id": "n", "cluster": "c", "prompt_hash": "h", "score": 1.0})
        self.assertEqual(report.per_test_means(r)["needle"]["truncated"], 0)
    def test_parse_kv_pool_from_smoke_log_lines(self):
        a = engine.parse_kv_pool("x\n" + POOL_LINES["fp8"] + "\ny")
        b = engine.parse_kv_pool(POOL_LINES["nvfp4"])
        self.assertEqual((a["positions"], a["slot_reach"], a["mib"]), (8192, 8192, 178.0))
        self.assertEqual((b["positions"], b["slot_reach"]), (12280, 12280))
        self.assertIsNone(engine.parse_kv_pool("no pool here"))
    def test_refusal_entry_has_message_and_pool_cause(self):
        ids = list(range(6144))
        stream = {"ids": ids, "first": 6144 - 3073, "ids_sha256": "z"}
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "fake-basalt")
            with open(p, "w") as f:
                f.write(f"#!/bin/sh\nexec {sys.executable} {HERE / 'mock.py'} fake-engine \"$@\"\n")
            os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
            log = os.path.join(d, "engine.log")
            sc = engine.EngineScorer(engine_bin=p, model="m", max_context=100, kv="fp8",
                                     rows_path=os.path.join(d, "raw.txt"), log_path=log)
            sc.start(timeout=60)
            try:
                with open(log, "a") as f:
                    f.write("basalt inkling2: KV pool: 1 MiB, 4096 positions across the 1 slot (4096 a slot when all "
                            "are full; one slot can reach 4096)\n")
                e = kld.score_to_files(sc, stream, os.path.join(d, "r.txt"), os.path.join(d, "i.json"))
            finally:
                sc.stop()
        self.assertEqual(e["status"], "capacity_refused")
        self.assertTrue(e["message"].startswith("ERR"))
        self.assertEqual((e["kv_pool_positions"], e["n_tokens"]), (4096, 6144))
        self.assertIn("4096 positions", e["cause"])
    def test_g4_report_carries_refusal_reason(self):
        ent = {"status": "capacity_refused", "message": "ERR no room", "kv_pool_positions": 8192, "cause": "pool"}
        a, b = _res("fp8", [("needle", 1.0, "stop")]), _res("nvfp4", [("needle", 1.0, "stop")])
        a["kld"] = {"32768": dict(ent)}
        b["kld"] = {"32768": dict(ent)}
        v = report.compare(a, b)["gates"]["G4"]["contexts"][32768]
        self.assertEqual((v["capacity_refused"], v["message"], v["kv_pool_positions"]), (True, "ERR no room", 8192))
CLASSES = [FixTests]
