"""Self tests for tests 1-4 (group t1-4): determinism, oracle/empty/distractor answers, JSON edge cases,
retention violators, HTTP round trip through the mock server. CPU only, approximate token counter."""
from __future__ import annotations
import json
import unittest
from .. import mock
from ..server import ChatClient
from ..tokens import TokenCounter
from . import REGISTRY, contradiction, crossfile, needle, retention
from .common import prompt_hash

COUNTER = TokenCounter.approximate("selftest")
CTX = 32 * 1024
SEED = 7
_CACHE: dict = {}


def cases(name: str, ctx: int = CTX, seed: int = SEED, n: int = 2) -> list:
    key = (name, ctx, seed, n)
    if key not in _CACHE:
        _CACHE[key] = REGISTRY[name].build(ctx, seed, n, COUNTER)
    return _CACHE[key]


def total(name: str, answer_fn, cs) -> float:
    items = [i for c in cs for i in REGISTRY[name].score(c, answer_fn(c))["items"]]
    return sum(i["score"] for i in items) / len(items)


class BuilderTests(unittest.TestCase):
    def test_registry(self):
        self.assertEqual(set(REGISTRY), {"needle", "crossfile", "contradiction", "retention", "toolcall", "codeedit"})
        for m in REGISTRY.values():
            self.assertTrue(callable(m.build) and callable(m.score))

    def test_deterministic_and_seeded(self):
        for name, m in REGISTRY.items():
            a = [c.prompt_hash for c in m.build(CTX, SEED, 2, COUNTER)]
            b = [c.prompt_hash for c in m.build(CTX, SEED, 2, COUNTER)]
            c = [c.prompt_hash for c in m.build(CTX, SEED + 1, 2, COUNTER)]
            self.assertEqual(a, b, name)
            self.assertNotEqual(a, c, name)
            self.assertEqual(len(set(a)), 2, name)

    def test_token_targets_and_record(self):
        for name in REGISTRY:
            for ctx in (CTX, 64 * 1024):
                for c in cases(name, ctx, n=2):
                    self.assertLessEqual(abs(c.actual_tokens - c.target_tokens), 0.02 * c.target_tokens, c.case_id)
                    self.assertEqual(c.target_tokens, ctx)
                    self.assertEqual(c.prompt_hash, prompt_hash(c.messages))
                    self.assertEqual(c.cluster, c.case_id)
                    self.assertTrue(c.meta["approx_tokens"])

    def test_large_contexts_hit_target(self):
        for c in needle.build(256 * 1024, SEED, 1, COUNTER) + crossfile.build(128 * 1024, SEED, 1, COUNTER):
            self.assertLessEqual(abs(c.actual_tokens - c.target_tokens), 0.02 * c.target_tokens, c.case_id)

    def test_needle_structure(self):
        for c in cases("needle", n=4):
            nd = c.truth["needles"]
            self.assertEqual((len(nd), c.meta["n_targets"], c.meta["n_distractors"]), (8, 8, 8))
            self.assertEqual(len({n["format"] for n in nd}), 4)
            self.assertEqual(len({int(n["depth"] * 10) for n in nd}), 8)  # 8 distinct deciles
            doc = c.messages[0]["content"]
            for n in nd:
                self.assertEqual(doc.count(n["code"]), 1)
                self.assertEqual(doc.count(n["distractor_code"]), 1)
                self.assertNotEqual(n["code"], n["distractor_code"])
                self.assertIn(n["lookalike"], doc.lower())

    def test_crossfile_structure(self):
        cs = cases("crossfile", n=4)
        self.assertEqual({c.meta["files"] for c in cs}, {2, 3})
        for c in cs:
            self.assertGreaterEqual(c.meta["min_gap"], 0.24)
            self.assertEqual(len(c.truth["decoys"]), 2)
            self.assertNotIn(c.truth["answer"], c.truth["decoys"])

    def test_contradiction_structure(self):
        for c in cases("contradiction", n=3):
            doc = c.messages[0]["content"]
            self.assertLess(c.meta["req_depth"], 0.2)
            self.assertGreater(c.meta["cr_depth"], 0.8)
            self.assertEqual(len(c.truth["conflicts"]), c.meta["k_conflicts"])
            self.assertEqual(c.meta["n_controls"], 6)
            self.assertIn("REQ-12:", doc)

    def test_retention_structure(self):
        c = cases("retention", n=1)[0]
        roles = [m["role"] for m in c.messages]
        self.assertEqual(roles[0], "system")
        self.assertEqual(roles[1:], ["user", "assistant"] * retention.TURNS + ["user"])
        for m in c.messages:
            if m["role"] == "assistant":  # canned replies are compliant
                self.assertTrue(m["content"].startswith(c.truth["prefix"]))
                self.assertTrue(m["content"].endswith(c.truth["suffix"]))
                self.assertNotIn(c.truth["banned"], m["content"].lower())


class ScorerTests(unittest.TestCase):
    def test_oracle_full_empty_zero(self):
        for name, m in REGISTRY.items():
            cs = cases(name)
            self.assertEqual(total(name, m.oracle, cs), 1.0, name)
            for empty in ("", None, {"content": None}, "   "):
                self.assertEqual(total(name, lambda c: empty, cs), 0.0, (name, empty))

    def test_needle_distractor_echo_and_metrics(self):
        cs = cases("needle")
        self.assertEqual(total("needle", needle.distractor_echo, cs), 0.0)
        it = needle.score(cs[0], needle.distractor_echo(cs[0]))["items"]
        self.assertTrue(all(i["metrics"]["confused"] == 1.0 for i in it))
        self.assertTrue(all("depth" in i["metrics"] for i in it))
        # a look-alike name with the target's code does not count; the target name with its code does
        n0 = cs[0].truth["needles"][0]
        ans = f"{n0['lookalike']}: {n0['code']}"
        self.assertEqual(needle.score(cs[0], ans)["items"][0]["score"], 0.0)
        ans = f"{n0['name']}: {n0['code']}"
        self.assertEqual(needle.score(cs[0], ans)["items"][0]["score"], 1.0)
        both = f"{n0['name']}: {n0['code']} (not {n0['distractor_code']})"
        self.assertEqual(needle.score(cs[0], both)["items"][0]["score"], 0.0)

    def test_crossfile_decoy_and_format(self):
        cs = cases("crossfile")
        self.assertEqual(total("crossfile", crossfile.decoy_echo, cs), 0.0)
        c = cs[0]
        a = c.truth["answer"]
        for ok in (a, f" `{a}` ", f"{a}.", f'"{a}"', f"The value is {a}."):
            self.assertEqual(crossfile.score(c, ok)["items"][0]["score"], 1.0, ok)
        for bad in (f"{a}0", f"{a} or {c.truth['decoys'][0]}", "none"):
            self.assertEqual(crossfile.score(c, bad)["items"][0]["score"], 0.0, bad)

    def test_contradiction_json_edges(self):
        c = cases("contradiction", n=3)[1]
        truth = c.truth["conflicts"]
        o = json.dumps({"conflicts": truth})
        S = lambda t: contradiction.score(c, t)["items"][0]
        self.assertEqual(S("```json\n" + o + "\n```")["score"], 1.0)
        self.assertEqual(S("Here you go: " + o + " Done.")["score"], 1.0)
        lower = json.dumps({"conflicts": [{"requirement": p["requirement"].lower().replace("-", " "),
                                           "change": p["change"].replace("-0", "-")} for p in truth]})
        self.assertEqual(S(lower)["score"], 1.0)
        for junk in ("not json", "{", '{"conflicts": "none"}', "[]", "{}", ""):
            m = S(junk)
            self.assertEqual((m["score"], m["metrics"]["recall"], m["metrics"]["fp"], m["metrics"]["parsed"]),
                             (0.0, 0.0, 0.0, 0.0), junk)
        self.assertEqual(S('{"conflicts": []}')["metrics"]["recall"], 0.0)
        self.assertEqual(S('{"conflicts": []}')["metrics"]["parsed"], 1.0)
        half = S(json.dumps({"conflicts": truth[:1]}))
        self.assertEqual(half["metrics"]["recall"], 1 / len(truth))
        self.assertEqual(half["metrics"]["precision"], 1.0)
        self.assertEqual(half["score"], 0.0)
        extra = S(json.dumps({"conflicts": truth + [{"requirement": "REQ-99", "change": "CR-99"}]}))
        self.assertEqual((extra["metrics"]["recall"], extra["score"]), (1.0, 0.0))
        self.assertAlmostEqual(extra["metrics"]["fp"], 1 / 6)
        self.assertLess(extra["metrics"]["precision"], 1.0)
        bad_entry = S(json.dumps({"conflicts": [5, "x"] + truth}))
        self.assertEqual(bad_entry["score"], 1.0)

    def test_retention_violators_fail(self):
        c = cases("retention", n=1)[0]
        t = c.truth
        good = retention.oracle(c)
        S = lambda text: {i["item_id"].rsplit(":", 1)[1]: i["score"] for i in retention.score(c, text)["items"]}
        self.assertEqual(S(good), {"prefix": 1.0, "suffix": 1.0, "banned": 1.0})
        self.assertEqual(S("Sure. It sets things up. " + t["suffix"])["prefix"], 0.0)
        self.assertEqual(S(t["prefix"] + " It sets things up.")["suffix"], 0.0)
        self.assertEqual(S(t["suffix"] + " " + t["prefix"] + " x")["suffix"], 0.0)
        self.assertEqual(S(t["prefix"] + f" It is {t['banned'].upper()} setup. " + t["suffix"])["banned"], 0.0)
        self.assertEqual(S(t["prefix"] + f" It is un{t['banned']}ish. " + t["suffix"])["banned"], 1.0)


def _as_response(x):
    return x if isinstance(x, dict) else {"content": x}


class RoundTripTests(unittest.TestCase):
    def test_http_oracle_matches_direct(self):
        for name, m in REGISTRY.items():
            cs = cases(name)
            by_hash = {c.prompt_hash: c for c in cs}
            with mock.MockServer(lambda body: _as_response(m.oracle(by_hash[prompt_hash(body["messages"])]))) as srv:
                client = ChatClient(srv.url, timeout=60)
                got = []
                for c in cs:
                    r = client.chat(c.messages, seed=SEED, max_tokens=c.max_tokens)
                    self.assertTrue(r["ok"], r["error"])
                    got.append(m.score(c, r))
            self.assertEqual(got, [m.score(c, m.oracle(c)) for c in cs], name)
            self.assertTrue(all(i["score"] == 1.0 for g in got for i in g["items"]), name)
            self.assertEqual(len(srv.requests), len(cs))


CLASSES = [BuilderTests, ScorerTests, RoundTripTests]
