"""Self tests for the power simulator and the full-builder regression fixture (group power). CPU only."""
from __future__ import annotations
import contextlib
import io
import json
import math
import os
import random
import shutil
import tempfile
import unittest
from .. import mock, power, profiles, report, runner
from .. import selftest_e2e as e2e
from ..server import ChatClient
from ..tokens import TokenCounter
from . import REGISTRY, codeedit, needle, toolcall
from .common import corpus

HERE = os.path.dirname(os.path.abspath(__file__))


def _design(n: int, test: str = "crossfile") -> dict:
    return {"k": 8, "scales": {}, "items": {test: {32768: n}}}


def _pool(d: float, test: str = "crossfile", size: int = 1000) -> dict:
    """Records of one item each; a fraction d is a worse event (the sign is randomised by the simulator)."""
    k = int(round(d * size))
    recs = [(1, 1, 0, False, False)] * k + [(1, 0, 0, False, False)] * (size - k)
    return {(test, 32768): recs}


class FixtureTests(unittest.TestCase):
    def test_full_builders_unchanged(self):
        with open(os.path.join(HERE, "fixtures_full_hashes.json")) as f:
            want = json.load(f)
        counter = TokenCounter.approximate("selftest")
        self.assertEqual(sorted(want), ["codeedit", "contradiction", "crossfile", "needle", "toolcall"])
        for t, hashes in want.items():
            got = {c.case_id: c.prompt_hash for c in REGISTRY[t].build(32 * 1024, 1234, 2, counter)}
            self.assertEqual(got, hashes, t)


class PowerTests(unittest.TestCase):
    def test_matches_analytic_value(self):
        # 400 prompts, 10% discordant, true effect 0: SE = sqrt(0.1/400); pass when delta >= -5pp + 1.645 SE
        d, n = 0.10, 400
        se = (d / n) ** 0.5
        z = (-0.05 + power.Z95 * se) / se
        want = 0.5 * (1.0 + math.erf(-z / 2 ** 0.5))
        got = power.power_analytic(_design(n), _pool(d), "A", sims=1500)["G1"]
        self.assertLess(abs(got - want), 0.07, (got, want))

    def test_power_rises_with_clusters(self):
        lo = power.power_analytic(_design(60), _pool(0.2), "A", sims=600)["G1"]
        hi = power.power_analytic(_design(500), _pool(0.2), "A", sims=600)["G1"]
        self.assertLess(lo, hi)

    def test_true_effect_zero_is_symmetric(self):
        rnd = random.Random(5)
        net = tot = 0
        for _ in range(4000):
            m, w, b, ta, tb = power.draw((1, 3, 0, False, False), "crossfile", 8, "A", rnd, None)
            self.assertEqual(w + b, 3)
            net += b - w
            tot += w + b
        self.assertLess(abs(net) / tot, 0.04)
        ta_count = sum(power.draw((1, 0, 1, True, False), "crossfile", 8, "A", rnd, None)[3] for _ in range(4000))
        self.assertTrue(1700 < ta_count < 2300)

    def test_scenario_b_removes_truncation_events(self):
        rnd = random.Random(6)
        for _ in range(50):
            self.assertEqual(power.draw((8, 8, 0, True, False), "needle", 3, "B", rnd, None), (3, 0, 0, False, False))
        w = [power.draw((8, 8, 0, True, False), "needle", 3, "A", rnd, None) for _ in range(50)]
        self.assertTrue(all(x[0] == 3 and x[1] + x[2] == 3 for x in w))

    def test_bound_and_cost(self):
        delta, lo, hi = power.bound([(1, 0.0)] * 50 + [(1, 1.0)] * 50)
        self.assertAlmostEqual(delta, 50.0)
        self.assertLess(lo, delta)
        self.assertGreater(hi, delta)
        d = power.make_design({t: 1.0 for t in power.TESTS}, 3)
        c = power.cost_seconds(d, {"x": {"needle": 1000.0}}, {"needle": 0.1}, True)["x"]
        self.assertGreater(c["worst_case_truncation_addon"], 0)

    def test_real_table_needle_legacy_row(self):
        if not os.path.isdir(os.path.join(power.RESULTS, "2026-11-27-quality-full", "fp8")):
            self.skipTest("results not present")
        data = power.load_records()
        rows = [r for r in data["recs"]["legacy"] if r[0] == "needle"]
        self.assertEqual((sum(r[3] for r in rows), sum(r[4] for r in rows)), (17, 16))
K = 1024
COUNTER = TokenCounter.approximate("selftest")
class NeedleKTests(unittest.TestCase):
    def test_k_needles_per_prompt(self):
        for k in (3, 2):
            for c in needle.build(32 * K, 1234, 2, COUNTER, needles_per_prompt=k):
                self.assertLessEqual(abs(c.actual_tokens - 32 * K), 0.02 * 32 * K)
                self.assertEqual(len(c.truth["needles"]), k)
                self.assertEqual((c.meta["n_targets"], c.meta["n_distractors"]), (k, k))
                items = needle.score(c, needle.oracle(c))["items"]
                self.assertEqual([i["score"] for i in items], [1.0] * k)
                echo = needle.score(c, needle.distractor_echo(c))["items"]
                self.assertEqual([i["score"] for i in echo], [0.0] * k)
                self.assertTrue(all(i["metrics"]["distractor_in_answer"] == 1.0 for i in echo))
    def test_deterministic_and_default_is_eight(self):
        a = [c.prompt_hash for c in needle.build(32 * K, 5, 2, COUNTER, needles_per_prompt=3)]
        b = [c.prompt_hash for c in needle.build(32 * K, 5, 2, COUNTER, needles_per_prompt=3)]
        self.assertEqual(a, b)
        d = needle.build(32 * K, 5, 1, COUNTER)[0]
        self.assertEqual(len(d.truth["needles"]), 8)
        self.assertEqual(d.prompt_hash, needle.build(32 * K, 5, 1, COUNTER, needles_per_prompt=8)[0].prompt_hash)
class ToolcallV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = toolcall.build(32 * K, 1234, 6, COUNTER, variant="v2")
    @staticmethod
    def _resp(case, **over):
        args = dict(case.truth["args"], **over)
        return {"content": None, "finish_reason": "tool_calls", "tool_calls": [{
            "id": "c", "type": "function", "function": {"name": case.truth["tool"], "arguments": json.dumps(args)}}]}
    def test_six_scenarios_and_oracle(self):
        self.assertEqual([c.truth["tool"] for c in self.cases], list(toolcall.SCENARIOS_V2))
        for c in self.cases:
            self.assertLessEqual(abs(c.actual_tokens - 32 * K), 0.02 * 32 * K)
            it = toolcall.score(c, toolcall.oracle(c))["items"][0]
            self.assertEqual(it["score"], 1.0, c.case_id)
            m = it["metrics"]
            self.assertTrue(m["tool_ok"] and not m["decoy_arg"])
            self.assertTrue(all(m[f"arg_{k}"] for k in c.truth["args"]))
            self.assertGreaterEqual(len(c.truth["args"]), 2)
    def test_decoy_argument_scores_zero(self):
        for c in self.cases:
            k = next(k for k, v in c.truth["decoys"].items() if v)
            it = toolcall.score(c, self._resp(c, **{k: c.truth["decoys"][k][0]}))["items"][0]
            self.assertEqual(it["score"], 0.0, c.case_id)
            self.assertTrue(it["metrics"]["decoy_arg"], c.case_id)
            self.assertFalse(it["metrics"][f"arg_{k}"])
    def test_wrong_enum_and_schema_violation_score_zero(self):
        c = next(c for c in self.cases if c.truth["tool"] == "create_ticket")
        bad = toolcall.score(c, self._resp(c, severity="urgent"))["items"][0]
        self.assertEqual((bad["score"], bad["metrics"]["schema_ok"]), (0.0, False))
        other = next(v for v in ("low", "medium", "high", "critical") if v != c.truth["args"]["severity"])
        wrong = toolcall.score(c, self._resp(c, severity=other))["items"][0]
        self.assertEqual((wrong["score"], wrong["metrics"]["arg_severity"], wrong["metrics"]["arg_component"]),
                         (0.0, False, True))
        extra = toolcall.score(c, self._resp(c, bogus=1))["items"][0]
        self.assertEqual(extra["score"], 0.0)
        wrong_tool = dict(self._resp(c))
        wrong_tool["tool_calls"][0]["function"]["name"] = "read_file"
        self.assertEqual(toolcall.score(c, wrong_tool)["items"][0]["score"], 0.0)
    def test_v1_unchanged_and_two_notes_per_project(self):
        v1 = toolcall.build(32 * K, 1234, 1, COUNTER)[0]
        self.assertNotIn("decoys", v1.truth)
        self.assertEqual(set(v1.truth["args"]), {"target"})
        c = self.cases[0]
        asked = c.meta["asked_project"]
        text = "\n".join(m["content"] for m in c.messages if m["role"] == "tool")
        self.assertEqual(sum(1 for ln in text.splitlines() if ln.startswith("# ") and f"project {asked} " in ln), 2)
    def test_default_score_is_strict_and_norm_agrees_on_oracle(self):
        for c in self.cases:
            o = toolcall.oracle(c)
            strict, norm = toolcall.score(c, o), toolcall.score(c, o, scorer="norm")
            self.assertEqual(strict["items"][0]["score"], 1.0)
            self.assertEqual(norm["items"][0]["score"], 1.0)
            self.assertNotIn("scorer", strict["items"][0]["metrics"])
            self.assertEqual(norm["items"][0]["metrics"]["scorer"], "norm")
            self.assertEqual(toolcall.score(c, o, scorer="strict"), strict)
        with self.assertRaises(ValueError):
            toolcall.score(self.cases[0], toolcall.oracle(self.cases[0]), scorer="loose")
    def test_default_score_matches_recorded_strict_results(self):
        """Replies recorded in results/2026-11-28-quality-full2/fp8: (case index, reply args, strict score)."""
        by_tool = {c.truth["tool"]: c for c in self.cases}
        table = [("search_code", {"query": "harbor"}, 0.0), ("search_code", {"query": by_tool["search_code"].truth["args"]["query"]}, 0.0),
                 ("http_request", {"method": "GET", "url": by_tool["http_request"].truth["args"]["url"]},
                  float(by_tool["http_request"].truth["args"]["method"] == "GET")),
                 ("run_tests", dict(by_tool["run_tests"].truth["args"]), 1.0)]
        for tool, args, want in table:
            c = by_tool[tool]
            r = {"finish_reason": "tool_calls", "tool_calls": [{"id": "c", "type": "function",
                                                                 "function": {"name": tool, "arguments": json.dumps(args)}}]}
            self.assertEqual(toolcall.score(c, r)["items"][0]["score"], want, (tool, args))
    def test_norm_normalizations_accept_variants_and_reject_near_misses(self):
        rf = next(c for c in self.cases if c.truth["tool"] == "read_file")
        sc = next(c for c in self.cases if c.truth["tool"] == "search_code")
        def norm(c, **over):
            return toolcall.score(c, self._resp(c, **over), scorer="norm")["items"][0]["score"]
        def strict(c, **over):
            return toolcall.score(c, self._resp(c, **over))["items"][0]["score"]
        t = rf.truth["args"]
        self.assertEqual((strict(rf, path="\t" + t["path"] + "\t"), norm(rf, path="\t" + t["path"] + "\t")), (0.0, 1.0))
        self.assertEqual(norm(rf, path=t["path"][:-1]), 0.0)  # a truncated value is still wrong
        self.assertEqual((strict(rf, start_line=float(t["start_line"])), norm(rf, start_line=float(t["start_line"]))), (0.0, 1.0))
        self.assertEqual(norm(rf, start_line=t["start_line"] + 0.5), 0.0)
        self.assertEqual(norm(rf, start_line=t["start_line"] + 1), 0.0)
        q = sc.truth["args"]
        self.assertEqual(norm(sc, path_prefix=q["path_prefix"].rstrip("/")), 0.0)  # trailing slash is not normalized
        self.assertEqual(norm(sc, query="`" + q["query"] + "`"), 0.0)  # backticks are not normalized
        self.assertEqual(norm(sc, path_prefix="./" + q["path_prefix"]), 0.0)
        # a whitespace-padded decoy value stays a decoy
        dec = sc.truth["decoys"]["query"][0]
        got = toolcall.score(sc, self._resp(sc, query=" " + dec + " "), scorer="norm")["items"][0]
        self.assertEqual(got["score"], 0.0)
        self.assertFalse(got["metrics"]["arg_query"])
    def test_v3_default_is_norm(self):
        c = self.cases[0]
        v3 = type(c)(**{**c.to_dict(), "meta": dict(c.meta, variant="v3")})
        r = self._resp(v3, **{next(k for k, v in v3.truth["args"].items() if isinstance(v, str)): " " + next(
            v for v in v3.truth["args"].values() if isinstance(v, str)) + " "})
        self.assertEqual(toolcall.score(v3, r)["items"][0]["metrics"].get("scorer"), "norm")
class CodeeditV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v1 = codeedit.load_tasks()
        cls.v2 = codeedit.load_tasks("v2")
    def test_task_counts_and_licenses(self):
        self.assertEqual(len(self.v1), 10)
        self.assertGreaterEqual(len(self.v2) - len(self.v1), 25)
        manifest = {f"{f['repo']}/{f['path']}": f["license"] for f in corpus().manifest["files"]}
        for t in self.v2:
            self.assertEqual(manifest[f"{t['repo']}/{t['path']}"], "MIT", t["id"])
    def test_originals_pass_and_three_mutants_fail(self):
        for t in [t for t in self.v2 if t["tests_dir"] == "tests2"]:
            self.assertTrue(codeedit.run_unittest(t["module"], t["tests"])["passed"], t["id"])
            failing = 0
            for kind, site in codeedit.mutant_sites(t["module"]):
                failing += not codeedit.run_unittest(codeedit.mutate(t["module"], kind, site), t["tests"])["passed"]
                if failing >= 3:
                    break
            self.assertGreaterEqual(failing, 3, t["id"])
    def test_multi_edit_needs_both_fixes(self):
        cases = codeedit.build(32 * K, 1234, 4, COUNTER, variant="v2")
        self.assertEqual([c.meta["edits"] for c in cases], [1, 1, 1, 2])
        for c in cases:
            self.assertEqual(codeedit.score(c, codeedit.oracle(c))["items"][0]["score"], 1.0, c.case_id)
        m = cases[3]
        blocks = codeedit.oracle(m).split("\n\n```python")
        self.assertEqual(len(blocks), 2)
        one = codeedit.score(m, blocks[0])["items"][0]
        self.assertEqual((one["score"], one["metrics"]["fixed"]), (0.0, 1))
        self.assertEqual(codeedit.score(m, "")["items"][0]["score"], 0.0)
        swapped = "```python" + blocks[1].replace("```python", "") + "\n\n" + blocks[0].replace("```python", "```python", 1)
        self.assertEqual(codeedit.score(m, swapped)["items"][0]["score"], 1.0)
        self.assertEqual(len({e["name"] for e in m.truth["multi"]}), 2)
class Full2ProfileTests(unittest.TestCase):
    SMALL = {"needle": {32 * K: 2}, "crossfile": {32 * K: 3}, "contradiction": {32 * K: 2},
             "toolcall": {32 * K: 6}, "codeedit": {32 * K: 4}}
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="iq-full2-")
        cls.runs = {tag: cls._run(tag, drop) for tag, drop in (("a", 0.0), ("b", 0.0), ("degraded", 0.6))}
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)
    @classmethod
    def _run(cls, tag, drop):
        out = os.path.join(cls.tmp, tag)
        over = {"items": cls.SMALL}
        a = e2e.parse(["--kv", "fp8", "--profile", "full", "--out", out, "--engine-bin", "/nonexistent",
                       "--model", "m", "--seed", "7"])
        a.profile = "full2"  # the CLI choices list is outside this task's files (iq/cli.py)
        rs = runner.resolve(a, over)
        cases = runner._chat_cases(rs, a, e2e.COUNTER)
        by_hash = {c.prompt_hash: c for lst in cases.values() for _, c in lst}
        with mock.MockServer(e2e.responder(by_hash, drop)) as srv:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = runner.run(a, client=ChatClient(srv.url, timeout=120), counter=e2e.COUNTER, overrides=over,
                                argv=["selftest"])
        return {"rc": rc, "out": out, "rs": rs, "cases": cases}
    def test_run_completes_with_full2_wiring(self):
        r = self.runs["a"]
        self.assertEqual(r["rc"], 0)
        res = report.load_results(r["out"])
        self.assertTrue(res["complete"] and all(i["score"] == 1.0 for i in res["items"]))
        counts = {t: s["n"] for t, s in report.per_test_means(res).items()}
        self.assertEqual((counts["needle"], counts["toolcall"], counts["codeedit"]), (2 * 3, 6, 4))
        self.assertEqual(res["run"]["build_opts"]["needle"], {"needles_per_prompt": 3})
        self.assertEqual(r["rs"]["max_context"], 32 * K + 13312)
        caps = {t: {c.max_tokens for _, c in lst} for t, lst in r["cases"].items()}
        self.assertEqual((caps["needle"], caps["crossfile"], caps["contradiction"]), ({12288}, {12288}, {8192}))
        self.assertEqual(caps["toolcall"], {toolcall.MAX_TOKENS})
    def test_compare_runs_on_full2_results(self):
        c = report.compare(report.load_results(self.runs["a"]["out"]), report.load_results(self.runs["b"]["out"]))
        self.assertEqual(c["gates"]["G1"]["delta_pp"], 0.0)
        d = report.compare(report.load_results(self.runs["a"]["out"]), report.load_results(self.runs["degraded"]["out"]))
        self.assertEqual(d["gates"]["G1"]["gate"], "FAIL")
    def test_signature_differs_from_full_and_hashes_differ(self):
        full = e2e.parse(["--kv", "fp8", "--profile", "full", "--out", self.tmp, "--engine-bin", "/nonexistent",
                          "--model", "m", "--seed", "7"])
        rs = runner.resolve(full, {"items": self.SMALL})
        old = runner._chat_cases(rs, full, e2e.COUNTER)
        new = self.runs["a"]["cases"]
        for t in ("needle", "toolcall", "codeedit"):
            self.assertNotEqual({c.prompt_hash for _, c in old[t]}, {c.prompt_hash for _, c in new[t]})
        for t in ("crossfile", "contradiction"):
            self.assertEqual([c.prompt_hash for _, c in old[t]], [c.prompt_hash for _, c in new[t]])
    def test_profile_table_and_estimate(self):
        self.assertEqual(profiles.ITEMS["full"]["codeedit"], {32 * K: 16, 128 * K: 8})
        plan = profiles.plan_items("full2")
        self.assertEqual(sum(plan["needle"].values()), 19)
        self.assertEqual(sum(plan["codeedit"].values()), 30)
        self.assertEqual(profiles.max_context_headroom("full"), 9216)
        self.assertLessEqual(profiles.estimate_seconds(plan, "full2"), power.TARGET_SECONDS)
        self.assertEqual(round(profiles.estimate_seconds(profiles.plan_items("full"), "full")), 2077)
class TruncationReportTests(unittest.TestCase):
    """Plan item 7(f): operational split and the proposed truncation gate T on synthetic results."""
    @staticmethod
    def _res(kv, spec):
        """spec: list of (score, truncated) for 40 single-item needle prompts."""
        res = report.new_results({"kv": kv, "profile": "full", "seed": 1, "max_context": 1})
        for i, (score, trunc) in enumerate(spec):
            report.add_item(res, test="needle", ctx=32768, item_id=f"i{i}", cluster=f"p{i}", prompt_hash=f"h{i}",
                            score=score, finish_reason="length" if trunc else "stop")
        return res
    def test_split_and_gate_t(self):
        a = self._res("fp8", [(1, False)] * 4 + [(0, True)] * 2 + [(1, False)] * 34)
        b = self._res("nvfp4", [(0, True)] * 4 + [(0, True)] * 2 + [(1, False)] * 34)
        c = report.compare(a, b)
        self.assertEqual(c["gates"]["G1"]["n_items"], 40)
        self.assertAlmostEqual(c["gates"]["G1"]["delta_pp"], -10.0)
        x = c["gates_excl_trunc"]
        self.assertEqual((x["G1"]["n_items"], x["G2"]["needle"]["n_items"]), (34, 34))
        self.assertEqual((x["G1"]["delta_pp"], x["G1"]["gate"]), (0.0, "pass"))
        t = c["gates"]["T"]
        self.assertAlmostEqual(t["rate_a_pp"], 5.0)
        self.assertAlmostEqual(t["rate_b_pp"], 15.0)
        self.assertAlmostEqual(t["delta_pp"], 10.0)
        self.assertGreater(t["upper"], report.TRUNC_MARGIN_PP)
        self.assertEqual((t["gate"], t["proposal"], t["enforced"]), ("FAIL", False, True))
        self.assertIn("T finish=length rate (in verdict)", report.compare_md(c))
    def test_t_enforced_changes_verdict(self):
        """Phase II: T is enforced (docs/quality.md); a demonstrated truncation increase fails the verdict."""
        a = self._res("fp8", [(1, False)] * 40)
        b = self._res("nvfp4", [(1, True)] * 5 + [(1, False)] * 35)
        c = report.compare(a, b)
        self.assertEqual(c["gates"]["T"]["gate"], "FAIL")
        self.assertEqual(c["gates"]["G1"]["gate"], "pass")
        self.assertEqual(c["verdict"], "FAIL")
        same = report.compare(a, self._res("nvfp4", [(1, False)] * 40))
        self.assertEqual(same["gates"]["T"]["gate"], "pass")
        self.assertNotEqual(same["verdict"], "FAIL")
    def test_summary_has_rate_per_test(self):
        self.assertIn("finish=length rate per test (items): needle 5/40 (12.5%)",
                      report.summary_md(self._res("fp8", [(1, True)] * 5 + [(1, False)] * 35)))
    def test_margins_unchanged(self):
        self.assertEqual((report.G1_MARGIN_PP, report.G2_MARGIN_PP, report.G3_RECALL_MARGIN_PP, report.G4_MAX_KLD),
                         (5.0, 10.0, 10.0, 0.0100))
        self.assertEqual((report.TRUNC_MARGIN_PP, report.TRUNC_GATE_ENFORCED), (2.0, True))
class ToolcallV2HashTests(unittest.TestCase):
    def test_v1_and_v2_prompt_hashes_unchanged(self):
        """Hashes recorded BEFORE variant v3 was added (approximate counter, seed 1234, 32K, n=2)."""
        with open(os.path.join(HERE, "fixtures_toolcall_v2_hashes.json")) as f:
            want = json.load(f)
        for v in ("v1", "v2"):
            got = [c.prompt_hash for c in toolcall.build(32 * K, 1234, 2, COUNTER, variant=v)]
            self.assertEqual(got, want[v], v)
class ToolcallV3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = toolcall.build(32 * K, 1234, 12, COUNTER, variant="v3")
    @staticmethod
    def _resp(case, **over):
        args = dict(case.truth["args"], **over)
        return {"content": None, "finish_reason": "tool_calls", "tool_calls": [{
            "id": "c", "type": "function", "function": {"name": case.truth["tool"], "arguments": json.dumps(args)}}]}
    def test_twelve_scenarios_oracle_both_scorers(self):
        self.assertEqual([c.truth["tool"] for c in self.cases], list(toolcall.SCENARIOS_V3))
        self.assertGreaterEqual(len(toolcall.SCENARIOS_V3) - len(toolcall.SCENARIOS_V2), 6)
        for c in self.cases:
            self.assertLessEqual(abs(c.actual_tokens - 32 * K), 0.02 * 32 * K)
            self.assertEqual(c.meta["variant"], "v3")
            for scorer in (None, "strict", "norm"):
                it = toolcall.score(c, toolcall.oracle(c), scorer=scorer)["items"][0]
                self.assertEqual(it["score"], 1.0, (c.case_id, scorer))
                self.assertTrue(it["metrics"]["tool_ok"] and not it["metrics"]["decoy_arg"])
                self.assertTrue(all(it["metrics"][f"arg_{k}"] for k in c.truth["args"]))
            self.assertGreaterEqual(len(c.truth["args"]), 2)
    def test_tools_list_has_twelve_distinct_schemas(self):
        names = [t["function"]["name"] for t in self.cases[0].meta["tools"]]
        self.assertEqual(len(set(names)), len(names))
        self.assertGreaterEqual(len(names), 12)
        self.assertEqual(set(names), set(toolcall.SCENARIOS_V3))
        for t in toolcall.TOOLS3[6:]:
            props = t["function"]["parameters"]["properties"]
            self.assertGreaterEqual(len(props), 2)
            self.assertTrue(any("enum" in p or p["type"] in ("boolean", "integer") for p in props.values()))
        self.assertEqual(toolcall.TOOLS3[:6], toolcall.TOOLS)  # v2's schemas are a prefix
    def test_decoy_value_scores_zero_and_enum_violation(self):
        for c in self.cases:
            k = next(k for k, v in c.truth["decoys"].items() if v)
            it = toolcall.score(c, self._resp(c, **{k: c.truth["decoys"][k][0]}))["items"][0]
            self.assertEqual(it["score"], 0.0, c.case_id)
            self.assertTrue(it["metrics"]["decoy_arg"], c.case_id)
        dep = next(c for c in self.cases if c.truth["tool"] == "deploy_service")
        self.assertEqual(toolcall.score(dep, self._resp(dep, environment="qa"))["items"][0]["metrics"]["schema_ok"], False)
        self.assertEqual(toolcall.score(dep, self._resp(dep, replicas=str(dep.truth["args"]["replicas"])))["items"][0]["score"], 0.0)
        flag = next(c for c in self.cases if c.truth["tool"] == "set_feature_flag")
        self.assertEqual(toolcall.score(flag, self._resp(flag, enabled=not flag.truth["args"]["enabled"]))["items"][0]["score"], 0.0)
    def test_note_nouns_match_the_ask(self):
        for c in self.cases:
            text = "\n".join(m["content"] for m in c.messages if m["role"] == "tool")
            asked = c.meta["asked_project"]
            notes = [ln for ln in text.splitlines() if ln.startswith("# ") and f"project {asked} " in ln + " "
                     or ln.startswith("# ") and f"the {asked} " in ln]
            self.assertGreaterEqual(len(notes), 2, c.case_id)
        ticket = next(c for c in self.cases if c.truth["tool"] == "create_ticket")
        text = "\n".join(m["content"] for m in ticket.messages if m["role"] == "tool")
        self.assertNotIn("incidents for project", text)
        self.assertIn("tickets for project", text)
    def test_deterministic_and_v2_scorer_untouched(self):
        again = toolcall.build(32 * K, 1234, 12, COUNTER, variant="v3")
        self.assertEqual([c.prompt_hash for c in self.cases], [c.prompt_hash for c in again])
        v2 = toolcall.build(32 * K, 1234, 1, COUNTER, variant="v2")[0]
        self.assertNotIn("scorer", toolcall.score(v2, toolcall.oracle(v2))["items"][0]["metrics"])
        self.assertEqual(toolcall.score(self.cases[0], toolcall.oracle(self.cases[0]))["items"][0]["metrics"]["scorer"], "norm")
    def test_project_names_vary_beyond_v2(self):
        self.assertGreaterEqual(len(toolcall.PROJECTS3), 30)
        self.assertTrue(set(toolcall.PROJECTS) <= set(toolcall.PROJECTS3))
        self.assertGreaterEqual(len({c.meta["asked_project"] for c in self.cases}), 8)
    def test_128k_case_within_two_percent(self):
        c = toolcall.build(128 * K, 1234, 1, COUNTER, variant="v3")[0]
        self.assertLessEqual(abs(c.actual_tokens - 128 * K), 0.02 * 128 * K)
        self.assertEqual(toolcall.score(c, toolcall.oracle(c))["items"][0]["score"], 1.0)
class Full3ProfileTests(unittest.TestCase):
    def test_full_and_full2_unchanged(self):
        """Literal values captured from the code BEFORE full3 was added."""
        full = {"needle": {32768: 6, 65536: 6, 131072: 4, 262144: 3},
                "crossfile": {32768: 40, 65536: 40, 131072: 40}, "contradiction": {32768: 24, 65536: 24, 131072: 24},
                "retention": {32768: 16}, "toolcall": {32768: 30, 131072: 30}, "codeedit": {32768: 16, 131072: 8},
                "kld": {32768: 1, 65536: 1, 131072: 1, 262144: 1}}
        self.assertEqual(profiles.plan_items("full"), full)
        self.assertEqual(profiles.plan_items("full2"), dict(full, codeedit={32768: 20, 131072: 10}))
        self.assertAlmostEqual(profiles.estimate_seconds(profiles.plan_items("full"), "full"), 2076.7849172576834, 6)
        self.assertAlmostEqual(profiles.estimate_seconds(profiles.plan_items("full2"), "full2"), 2179.9895508274235, 6)
        self.assertEqual(profiles.BUILD_OPTS["full2"], {"needle": {"needles_per_prompt": 3}, "toolcall": {"variant": "v2"},
                                                        "codeedit": {"variant": "v2"}})
        self.assertNotIn("full", profiles.BUILD_OPTS)
        self.assertEqual(profiles.MAX_TOKENS_OVERRIDE["full2"], {"needle": 12288, "crossfile": 12288})
        self.assertEqual(profiles.max_context_headroom("full2"), 13312)
        self.assertEqual(profiles.answer_tokens("full2", "toolcall"), 150)
    def test_full3_plan(self):
        plan = profiles.plan_items("full3")
        full2 = profiles.plan_items("full2")
        self.assertEqual({t: row for t, row in plan.items() if t != "toolcall"},
                         {t: row for t, row in full2.items() if t != "toolcall"})
        self.assertEqual(plan["toolcall"], {32 * K: 125, 128 * K: 20, 256 * K: 5})
        self.assertEqual(profiles.PROFILES["full3"]["prompts"]["toolcall"], 150)
        self.assertEqual(profiles.BUILD_OPTS["full3"], dict(profiles.BUILD_OPTS["full2"], toolcall={"variant": "v3"}))
        self.assertEqual(profiles.MAX_TOKENS_OVERRIDE["full3"], {"needle": 12288, "crossfile": 12288, "toolcall": 12288})
        est = profiles.estimate_seconds(plan, "full3")
        self.assertLessEqual(est, 3000)
        self.assertLessEqual(est, power.TARGET_SECONDS)
        # calibrated against the measured full2 wall times (mean 2,587 s): about 50 min per format, ESTIMATE
        self.assertLessEqual(est * profiles.MEASURED_OVER_ESTIMATE, 3100)
    def test_resolve_and_cli(self):
        a = e2e.parse(["--kv", "fp8", "--profile", "full3", "--out", tempfile.gettempdir(), "--engine-bin",
                       "/nonexistent", "--model", "m", "--seed", "7"])
        rs = runner.resolve(a)
        self.assertEqual(rs["max_context"], 256 * K + 13312)
        self.assertEqual(rs["max_context"], 275456)
        self.assertEqual(rs["contexts"], [32 * K, 64 * K, 128 * K, 256 * K])
        self.assertEqual(sum(rs["plan"]["toolcall"].values()), 150)
    def test_dryrun_text_estimate_lines(self):
        for prof, tc in (("full2", 311), ("full3", None)):
            plan = profiles.plan_items(prof)
            sec = sum(n * (c / profiles.PREFILL_TOK_S + profiles.answer_tokens(prof, "toolcall") / profiles.DECODE_TOK_S
                           + profiles.OVERHEAD_S) for c, n in plan["toolcall"].items())
            if tc:
                self.assertEqual(round(sec), tc)
class ToolcallPowerTests(unittest.TestCase):
    def test_deterministic_and_monotone_in_n(self):
        recs = {"needle": [(3, 0, 0, False, False)] * 19, "crossfile": [(1, 0, 0, False, False)] * 120}
        a = power.toolcall_power_cell(recs, 0.12, 60, 0.0, 300, power.SIM_SEED)
        b = power.toolcall_power_cell(recs, 0.12, 60, 0.0, 300, power.SIM_SEED)
        self.assertEqual(a, b)
        big = power.toolcall_power_cell(recs, 0.12, 250, 0.0, 300, power.SIM_SEED)
        self.assertGreaterEqual(big["G2_pass"], a["G2_pass"])
        loss = power.toolcall_power_cell(recs, 0.12, 250, 10.0, 300, power.SIM_SEED)
        self.assertLess(loss["G2_pass"], 0.3)
    def test_bound_is_deterministic(self):
        rows = [(1, 0.0)] * 50 + [(1, -1.0)] * 5 + [(1, 1.0)] * 5
        self.assertEqual(power.bound(rows), power.bound(rows))
        self.assertAlmostEqual(power.bound(rows)[0], 0.0)
    def test_observed_rescored_d(self):
        d = power.toolcall_d(power.toolcall_observed())
        self.assertEqual((d["fp8 vs k8v4"]["worse"], d["fp8 vs k8v4"]["better"]), (6, 1))
        self.assertEqual((d["prefill f16 vs fp8"]["worse"], d["prefill f16 vs fp8"]["better"]), (7, 4))
        self.assertEqual(d["fp8 vs fp8-rerun"]["d"], 0.0)
CLASSES = [FixtureTests, PowerTests, NeedleKTests, ToolcallV2Tests, CodeeditV2Tests, Full2ProfileTests,
           TruncationReportTests, ToolcallV2HashTests, ToolcallV3Tests, Full3ProfileTests, ToolcallPowerTests]
