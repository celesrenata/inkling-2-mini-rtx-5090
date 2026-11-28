"""Self tests for tests 5-7 (group t5-7): tool-call scoring, code-edit mutants and splicing, teacher-forced KLD
metrics and driver. CPU only, no GPU, no network beyond localhost."""
from __future__ import annotations
import json
import math
import os
import random
import re
import stat
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from .. import engine, mock
from ..server import ChatClient
from ..tokens import TokenCounter
from . import REGISTRY, codeedit, kld, toolcall
from .common import prompt_hash

HERE = Path(__file__).resolve().parent.parent
COUNTER = TokenCounter.approximate("selftest")
CTX = 32 * 1024
SEED = 11
_CACHE: dict = {}


def cases(mod, ctx: int = CTX, n: int = 6, seed: int = SEED) -> list:
    key = (mod.NAME, ctx, n, seed)
    if key not in _CACHE:
        _CACHE[key] = mod.build(ctx, seed, n, COUNTER)
    return _CACHE[key]


def S(case, response) -> float:
    return REGISTRY[case.test].score(case, response)["items"][0]["score"]


def with_args(case, **changes) -> dict:
    """The oracle response with the call's arguments changed (a value of None removes the key)."""
    resp = toolcall.oracle(case)
    args = json.loads(resp["tool_calls"][0]["function"]["arguments"])
    for k, v in changes.items():
        if v is None:
            args.pop(k, None)
        else:
            args[k] = v
    resp["tool_calls"][0]["function"]["arguments"] = json.dumps(args)
    return resp


class ToolcallTests(unittest.TestCase):
    def test_six_schemas(self):
        self.assertEqual(len(toolcall.TOOLS), 6)
        for t in toolcall.TOOLS:
            self.assertEqual(t["type"], "function")
            self.assertTrue(set(t["function"]["parameters"]["required"]) <= set(t["function"]["parameters"]["properties"]))

    def test_history_shape(self):
        for c in cases(toolcall, n=3):
            roles = [m["role"] for m in c.messages]
            self.assertEqual(roles[0], "system")
            self.assertEqual(roles[-1], "user")
            self.assertGreaterEqual(roles.count("tool"), 6)
            self.assertEqual(roles.count("tool"), sum(1 for m in c.messages if m.get("tool_calls")))
            for i, m in enumerate(c.messages):
                if m.get("tool_calls"):
                    self.assertEqual(c.messages[i + 1]["tool_call_id"], m["tool_calls"][0]["id"])
                    json.loads(m["tool_calls"][0]["function"]["arguments"])
                self.assertIsInstance(m["content"], str)
                self.assertFalse(m["content"].startswith("<|"))  # never hand-rendered; corpus files may quote literals
            self.assertEqual(c.meta["tools"], toolcall.TOOLS)

    def test_planted_value_is_far_back_and_unique_to_one_message(self):
        for c in cases(toolcall, n=6):
            hits = [i for i, m in enumerate(c.messages) if c.truth["value"] in m["content"]]
            self.assertEqual(len(hits), 1, c.case_id)
            self.assertLess(hits[0], len(c.messages) * 0.5, c.case_id)
            self.assertEqual(c.messages[hits[0]]["role"], "tool")
            self.assertIn(c.truth["value"], c.truth["source"])

    def test_scenarios_cover_three_tools(self):
        self.assertEqual({c.truth["tool"] for c in cases(toolcall, n=6)}, {"run_tests", "read_file", "get_config"})

    def test_oracle_full_and_failures_zero(self):
        cs = cases(toolcall, n=6)
        for c in cs:
            r = S(c, toolcall.oracle(c))
            self.assertEqual(r, 1.0, c.case_id)
            it = toolcall.score(c, toolcall.oracle(c))["items"][0]
            self.assertEqual(it["metrics"]["finish_reason"], "tool_calls")
        c = next(c for c in cs if c.truth["tool"] == "get_config")
        good = toolcall.oracle(c)
        call = good["tool_calls"][0]
        bad = {
            "malformed json": dict(good, tool_calls=[{"function": {"name": c.truth["tool"], "arguments": "{key: 1"}}]),
            "not an object": dict(good, tool_calls=[{"function": {"name": c.truth["tool"], "arguments": "[1, 2]"}}]),
            "unknown tool": dict(good, tool_calls=[{"function": {"name": "delete_everything",
                                                                 "arguments": call["function"]["arguments"]}}]),
            "wrong known tool": dict(good, tool_calls=[{"function": {"name": "read_file",
                                                                     "arguments": json.dumps({"path": "x.py"})}}]),
            "missing key": with_args(c, key=None),
            "missing enum key": with_args(c, environment=None),
            "wrong type": with_args(c, key=123),
            "bad enum": with_args(c, environment="qa"),
            "wrong enum value": with_args(c, environment="dev"),
            "extra key": with_args(c, bogus="x"),
            "wrong value": with_args(c, key=c.truth["value"] + "zzz"),
            "two calls": dict(good, tool_calls=[call, call]),
            "no call": {"content": "I would call get_config.", "tool_calls": None, "finish_reason": "stop"},
        }
        for label, resp in bad.items():
            self.assertEqual(S(c, resp), 0.0, label)
        for empty in ("", None, {"content": None}, "text only"):
            self.assertEqual(S(c, empty), 0.0, empty)

    def test_bool_is_not_an_integer(self):
        c = next(c for c in cases(toolcall, n=6) if c.truth["tool"] == "read_file")
        self.assertFalse(toolcall._check_schema("read_file", {"path": "a", "start_line": True}))
        self.assertTrue(toolcall._check_schema("read_file", {"path": "a", "start_line": 3}))
        self.assertEqual(S(c, with_args(c, start_line=3)), 1.0)

    def test_substring_rule(self):
        c = next(c for c in cases(toolcall, n=6) if c.truth["tool"] == "run_tests")
        src, want = c.truth["source"], c.truth["value"]
        at = src.index(want)
        near = src[at:at + len(want) + 1]  # verbatim substring of the original file, a little longer
        self.assertEqual(S(c, with_args(c, target=near)), 1.0)
        far = src[at - 5:at + len(want) * 3]
        self.assertEqual(S(c, with_args(c, target=far)), 0.0)  # too long
        self.assertEqual(S(c, with_args(c, target=want + "zzz")), 0.0)  # not in the file
        self.assertEqual(S(c, with_args(c, target=want[:-1])), 0.0)  # does not contain the truth

    def test_http_round_trip_sends_tools(self):
        cs = cases(toolcall, n=3)
        by_hash = {c.prompt_hash: c for c in cs}
        with mock.MockServer(lambda body: toolcall.oracle(by_hash[prompt_hash(body["messages"])])) as srv:
            client = ChatClient(srv.url, timeout=60)
            got = []
            for c in cs:
                r = client.chat(c.messages, seed=SEED, max_tokens=c.max_tokens, tools=c.meta["tools"])
                self.assertTrue(r["ok"], r["error"])
                self.assertEqual(r["finish_reason"], "tool_calls")
                got.append(toolcall.score(c, r))
        self.assertTrue(all(g["items"][0]["score"] == 1.0 for g in got))
        self.assertTrue(all(len(q["tools"]) == 6 for q in srv.requests))


class CodeeditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = codeedit.load_tasks()

    def test_at_least_eight_tasks_with_provenance(self):
        self.assertGreaterEqual(len(self.tasks), 8)
        for t in self.tasks:
            self.assertTrue(t["repo"] in ("basalt", "qwen") and t["function_sha256"])
            self.assertTrue(t["rev"] and t["tests"].strip())
        self.assertTrue((HERE.parent / "codeedit" / "PROVENANCE.md").exists())

    def test_original_passes_and_every_function_has_failing_mutants(self):
        for t in self.tasks:
            r = codeedit.run_unittest(t["module"], t["tests"])
            self.assertTrue(r["passed"], (t["id"], r["output"]))
            sites = codeedit.mutant_sites(t["module"])
            failing = [(k, s) for k, s in sites if not codeedit.run_unittest(codeedit.mutate(t["module"], k, s),
                                                                              t["tests"])["passed"]]
            self.assertGreaterEqual(len(failing), 2, t["id"])  # two mutations per function at 32K
        kinds = {k for t in self.tasks for k, _ in codeedit.mutant_sites(t["module"])}
        self.assertEqual(kinds, set(codeedit.KINDS))

    def test_each_mutator_changes_the_code(self):
        src = "def f(a, b=4):\n    if a < b:\n        return a - 1\n    return b\n"
        base = ast_dump(src)
        for kind in codeedit.KINDS:
            sites = codeedit.mutant_sites(src)
            self.assertTrue([s for s in sites if s[0] == kind], kind)
            for k, s in sites:
                if k == kind:
                    self.assertNotEqual(ast_dump(codeedit.mutate(src, k, s)), base, (k, s))

    def test_chosen_mutants_fail_and_two_rounds_differ(self):
        n = len(self.tasks)
        for i in range(2 * n):
            t = self.tasks[i % n]
            kind, site, src, res = codeedit._choose(t, SEED, CTX, i, n)
            self.assertFalse(res["passed"], (t["id"], kind, site))
            self.assertFalse(codeedit.run_unittest(src, t["tests"])["passed"])
            if i >= n:
                self.assertNotEqual((kind, site), codeedit._choose(t, SEED, CTX, i - n, n)[:2], t["id"])

    def test_builder_prompt_and_token_targets(self):
        for ctx in (CTX, 128 * 1024):
            c = codeedit.build(ctx, SEED, 1, COUNTER)[0]
            self.assertLessEqual(abs(c.actual_tokens - ctx), 0.02 * ctx)
            text = c.messages[0]["content"]
            self.assertEqual(text.count("# ===== target.py (contains a bug) ====="), 1)
            self.assertIn("FAILED", text)
            self.assertIn("```python code block", text)

    def test_oracle_passes_and_wrong_patches_fail(self):
        c = cases(codeedit, n=3)[0]
        t = next(t for t in self.tasks if t["id"] == c.truth["task"])
        mutated = codeedit.mutate(t["module"], c.truth["kind"], c.truth["site"])
        S_ = lambda text, **kw: codeedit.score_source(c, text, **kw)["score"]
        self.assertEqual(S_(codeedit.oracle(c)), 1.0)
        self.assertEqual(S_("Here:\n```python\n" + c.truth["original"] + "\n```\nDone."), 1.0)
        self.assertEqual(S_("```py\n" + c.truth["original"] + "\n```"), 1.0)
        func = next(n for n in codeedit.ast.parse(mutated).body if isinstance(n, codeedit.ast.FunctionDef))
        wrong = codeedit.ast.get_source_segment(mutated, func)
        self.assertEqual(S_("```python\n" + wrong + "\n```"), 0.0)  # the buggy function again
        self.assertEqual(S_(c.truth["original"]), 0.0)  # no fenced block
        self.assertEqual(S_("```python\nx = 1\n```"), 0.0)  # no such function
        self.assertEqual(S_("```python\ndef " + c.truth["name"] + "(:\n```"), 0.0)  # syntax error
        self.assertEqual(S_("```python\n" + wrong + "\n```\n```python\n" + c.truth["original"] + "\n```"), 0.0)  # first block
        self.assertEqual(S_(""), 0.0)
        self.assertEqual(codeedit.score(c, None)["items"][0]["score"], 0.0)

    def test_splice_by_name_keeps_the_rest(self):
        mod = "A = 1\n\n\ndef f(x):\n    return x\n\n\ndef g(x):\n    return -x\n"
        out = codeedit.splice(mod, "f", "def f(x):\n    return x + 1\n")
        self.assertEqual(out, "A = 1\n\n\ndef f(x):\n    return x + 1\n\n\ndef g(x):\n    return -x\n")
        self.assertIsNone(codeedit.splice(mod, "h", "def f(x):\n    return 0\n"))
        self.assertIsNone(codeedit.splice(mod, "f", "def f(:\n"))

    def test_infinite_loop_is_killed_by_the_timeout(self):
        c = cases(codeedit, n=1)[0]
        loop = "```python\ndef " + c.truth["name"] + "(*a, **k):\n    while True:\n        pass\n```"
        r = codeedit.score_source(c, loop, timeout=2)
        self.assertEqual(r["score"], 0.0)
        self.assertTrue(r["metrics"]["timed_out"])

    def test_runs_in_empty_env_in_a_temp_dir(self):
        probe = "import os, sys\n\n\nclass T(__import__('unittest').TestCase):\n    def test_env(self):\n" \
                "        self.assertEqual(dict(os.environ).get('HOME'), None)\n        self.assertEqual(os.getcwd().count('iq-ce-'), 1)\n"
        self.assertTrue(codeedit.run_unittest("x = 1\n", probe)["passed"])


def ast_dump(src: str) -> str:
    return codeedit.ast.dump(codeedit.ast.parse(src))


# ------------------------------------------------------------------ KLD
def lp(*ps):
    return [math.log(p) for p in ps]


def row(pos, target, probs: dict, lp_target=None):
    top = {i: math.log(p) for i, p in probs.items()}
    return engine.Row(pos, target, math.log(probs[target]) if lp_target is None else lp_target, 0.0, top)


class Toy:
    """Fast stand-in tokenizer (ids < 902): the exact tokenizer needs `regex` and a pack."""

    def encode(self, text, parse_special=False, plain=()):
        if parse_special and text == kld.BOS_TEXT:
            return [1]
        return [2 + zlib.crc32(w.encode()) % 900 for w in re.findall(r"\w+|\s+|[^\w\s]", text)]


class KldMetricTests(unittest.TestCase):
    def test_three_row_fixture_matches_hand_values(self):
        ref = [row(0, 1, {1: .5, 2: .3, 3: .2}),
               row(1, 1, {1: .6, 2: .4}),
               row(2, 1, {1: .7, 2: .2})]
        tst = [row(0, 1, {1: .5, 2: .3, 3: .2}),
               row(1, 1, {1: .5, 2: .5}),
               row(2, 1, {1: .2, 2: .7})]
        k2 = .6 * math.log(.6 / .5) + .4 * math.log(.4 / .5)
        k3 = .7 * math.log(.7 / .2) + .2 * math.log(.2 / .7) + .1 * math.log(.1 / .1)
        r = kld.compare_rows(ref, tst)
        for got, want in zip(r["kld"], (0.0, k2, k3)):
            self.assertAlmostEqual(got, want, places=12)
        self.assertAlmostEqual(k2, 0.0201355, places=6)
        self.assertAlmostEqual(k3, 0.6263817, places=6)
        self.assertEqual(r["top1"], [1.0, 1.0, 0.0])  # row 1 is a tie in the test list (.5/.5): the lower id wins
        self.assertEqual(r["missing_ids"], 0)
        self.assertEqual(kld.top1(row(0, 3, {5: .5, 3: .5})), 3)
        # delta NLL = mean(-lp_test + lp_ref) on the target
        want = ((-math.log(.5) + math.log(.5)) + (-math.log(.5) + math.log(.6)) + (-math.log(.2) + math.log(.7))) / 3
        self.assertAlmostEqual(sum(r["dnll"]) / 3, want, places=12)
        m = kld.metrics(ref, tst, copy_rows=1)
        self.assertAlmostEqual(m["mean_kld"], (k2 + k3) / 3, places=12)
        self.assertAlmostEqual(m["top1_agreement"], 2 / 3, places=12)
        self.assertAlmostEqual(m["regions"]["copy"]["kld"]["mean"], 0.0, places=12)
        self.assertAlmostEqual(m["regions"]["unseen"]["kld"]["mean"], (k2 + k3) / 2, places=12)
        self.assertEqual((m["regions"]["copy"]["n_rows"], m["regions"]["unseen"]["n_rows"]), (1, 2))
        self.assertLessEqual(m["kld"]["lo"], m["kld"]["mean"])
        self.assertGreaterEqual(m["kld"]["hi"], m["kld"]["mean"])

    def test_missing_ids_use_the_smallest_listed_logprob_and_are_counted(self):
        a = row(0, 1, {1: .5, 2: .3})
        b = row(0, 1, {1: .5, 3: .2})
        k, missing = kld.row_kld(a, b)
        self.assertEqual(missing, 2)
        self.assertAlmostEqual(k, 2 * .3 * math.log(.3 / .2), places=12)
        self.assertEqual(kld.compare_rows([a], [b])["missing_ids"], 2)

    def test_leftover_bucket(self):
        a = row(0, 1, {1: .5})  # leftover .5
        b = row(0, 1, {1: .25})  # leftover .75
        k, missing = kld.row_kld(a, b)
        self.assertEqual(missing, 0)
        self.assertAlmostEqual(k, .5 * math.log(2) + .5 * math.log(.5 / .75), places=12)

    def test_misaligned_rows_are_refused(self):
        with self.assertRaises(ValueError):
            kld.compare_rows([row(0, 1, {1: 1.0})], [row(0, 2, {2: 1.0})])
        with self.assertRaises(ValueError):
            kld.compare_rows([row(0, 1, {1: 1.0})], [])

    def test_align_detects_both_pos_conventions(self):
        ids = [5, 6, 7, 8, 9, 10]
        first = 1
        src = [engine.Row(p, ids[p + 1], -1.0, 0.0, {ids[p + 1]: -1.0}) for p in range(first, len(ids) - 1)]
        tgt = [engine.Row(p + 1, ids[p + 1], -1.0, 0.0, {ids[p + 1]: -1.0}) for p in range(first, len(ids) - 1)]
        self.assertEqual(kld.align(src, ids, first), 1)
        self.assertEqual(kld.align(tgt, ids, first), 0)
        with self.assertRaises(ValueError):
            kld.align(src[:-1], ids, first)
        with self.assertRaises(ValueError):
            kld.align([src[0], engine.Row(3, 99, -1.0, 0.0, {1: -1.0}), *src[2:]], ids, first)
        with self.assertRaises(ValueError):
            kld.align([engine.Row(1, 42, -1.0, 0.0, {1: -1.0})] * 4, ids, first)


class KldStreamTests(unittest.TestCase):
    CTX = 8192

    def test_stream_layout(self):
        ctr = TokenCounter(Toy(), "toy")
        s = kld.build_stream(self.CTX, 3, ctr)
        ids, first = s["ids"], s["first"]
        self.assertEqual(len(ids), self.CTX)
        self.assertEqual(ids[0], 1)  # BOS
        self.assertEqual(first, len(ids) - 3073)
        self.assertEqual(len(ids) - 1 - first, 3072)  # rows
        copy = ids[len(ids) - 3072:len(ids) - 1536]
        self.assertEqual(len(copy), 1536)
        self.assertEqual(ids[s["copy_src"]:s["copy_src"] + 1536], copy)  # verbatim copy of an earlier segment
        self.assertAlmostEqual(s["copy_src"] / (len(ids) - 3072), 0.10, delta=0.01)  # from 10% depth
        self.assertNotEqual(ids[-1536:], copy)
        self.assertEqual(kld.build_stream(self.CTX, 3, ctr)["ids_sha256"], s["ids_sha256"])
        self.assertNotEqual(kld.build_stream(self.CTX, 4, ctr)["ids_sha256"], s["ids_sha256"])
        self.assertTrue(all(0 <= i < engine.N_VOCAB for i in ids))

    def test_approximate_counter_cannot_build_a_stream(self):
        with self.assertRaises(engine.EngineError):
            kld.build_stream(self.CTX, 3, COUNTER)

    def test_contexts(self):
        self.assertEqual(kld.CONTEXTS, (32768, 65536, 131072, 262144))
        self.assertEqual(kld.OPTIONAL_CONTEXT, 500000)


class KldEngineTests(unittest.TestCase):
    CTX = 6144

    def _fake_bin(self, d: str) -> str:
        p = os.path.join(d, "fake-basalt")
        with open(p, "w") as f:
            f.write(f"#!/bin/sh\nexec {sys.executable} {HERE / 'mock.py'} fake-engine \"$@\"\n")
        os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
        return p

    def _run(self, d, tag, kv, stream):
        sc = engine.EngineScorer(engine_bin=self._fake_bin(d), model="m", max_context=self.CTX, kv=kv,
                                 rows_path=os.path.join(d, f"raw-{tag}.txt"), log_path=os.path.join(d, f"log-{tag}.txt"))
        sc.start(timeout=60)
        try:
            return kld.score_to_files(sc, stream, os.path.join(d, f"rows-{tag}.txt"), os.path.join(d, f"ids-{tag}.json"))
        finally:
            sc.stop()

    def test_fake_engine_two_formats(self):
        stream = kld.build_stream(self.CTX, 5, TokenCounter(Toy(), "toy"))
        ids, first = stream["ids"], stream["first"]
        with tempfile.TemporaryDirectory() as d:
            a = self._run(d, "a", "fp8", stream)
            a2 = self._run(d, "a2", "fp8", stream)
            b = self._run(d, "b", "nvfp4", stream)
            self.assertEqual((a["status"], a["n_rows"]), ("ok", 3072))
            floor = kld.kld_fn(self.CTX, a, a2)  # fp8 vs fp8 rerun: noise floor is exactly 0 for the fake engine
            self.assertEqual((floor["mean_kld"], floor["top1"], floor["dnll"]), (0.0, 1.0, 0.0))
            got = kld.kld_fn(self.CTX, a, b)
            ra, _ = kld.load_entry_rows(a)
            rb, _ = kld.load_entry_rows(b)
            m = kld.metrics(ra, rb)
        # independent expectation from the fake engine's own distributions
        kl, agree = [], []
        for pos in range(first, len(ids) - 1):
            p = mock._row_dist("fp8", 0.0, ids, pos, 16)
            q = dict(mock._row_dist("nvfp4", 0.05, ids, pos, 16))
            kl.append(sum(math.exp(lp_) * (lp_ - q[i]) for i, lp_ in p))
            agree.append(1.0 if p[0][0] == max(q.items(), key=lambda kv: (kv[1], -kv[0]))[0] else 0.0)
        self.assertGreater(sum(kl), 0)
        self.assertAlmostEqual(got["mean_kld"], sum(kl) / len(kl), delta=5e-5)
        self.assertAlmostEqual(got["top1"], sum(agree) / len(agree), places=9)
        self.assertEqual(got["missing_ids"], 0)
        self.assertAlmostEqual(got["regions"]["copy"]["mean_kld"], sum(kl[:1536]) / 1536, delta=5e-5)
        self.assertAlmostEqual(got["regions"]["unseen"]["mean_kld"], sum(kl[1536:]) / 1536, delta=5e-5)
        self.assertEqual(m["n_rows"], 3072)
        self.assertLess(m["kld"]["lo"], m["mean_kld"] + 1e-12)

    def test_score_top_is_never_zero(self):
        stream = {"ids": list(range(20)), "first": 5, "ids_sha256": "x"}

        class Rec:
            tops = []

            def score(self, ids, first, top=0):
                Rec.tops.append(top)
                return "capacity_refused", "ERR"

        self.assertEqual(kld.run_stream(Rec(), stream)[0], "capacity_refused")
        self.assertEqual(Rec.tops, [256])
        for bad in (0, -1, 257):
            with self.assertRaises(ValueError):
                kld.run_stream(Rec(), stream, top=bad)
        self.assertNotIn("score_top=0", (HERE / "tests" / "kld.py").read_text())

    def test_refusal_entry(self):
        stream = kld.build_stream(self.CTX, 5, TokenCounter(Toy(), "toy"))
        with tempfile.TemporaryDirectory() as d:
            sc = engine.EngineScorer(engine_bin=self._fake_bin(d), model="m", max_context=100, kv="fp8",
                                     rows_path=os.path.join(d, "raw.txt"))
            sc.start(timeout=60)
            try:
                e = kld.score_to_files(sc, stream, os.path.join(d, "r.txt"), os.path.join(d, "i.json"))
            finally:
                sc.stop()
        self.assertEqual(e["status"], "capacity_refused")
        self.assertNotIn("rows_path", e)


CLASSES = [ToolcallTests, CodeeditTests, KldMetricTests, KldStreamTests, KldEngineTests]
