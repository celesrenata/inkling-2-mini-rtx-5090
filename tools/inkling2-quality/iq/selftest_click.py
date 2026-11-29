"""Selftest of the click code-edit variant (CPU, no model): cases build at 32K and 128K, the oracle reply passes, the
unfixed function fails, an extra edit is flagged as unintended, and the default filler never contains click.
Run: python3 -m unittest iq.selftest_click"""
import random
import unittest

from . import codeedit_click as cc
from .tests import codeedit as ce
from .tests.common import corpus
from .tokens import TokenCounter

K = 1024


class ClickVariant(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.counter = TokenCounter.approximate()
        cls.cases = {ctx: ce.build(ctx, 1234, 3, cls.counter, variant="click") for ctx in (32 * K, 128 * K)}

    def test_tasks_load_and_cover_families(self):
        t = cc.load_tasks()
        self.assertGreaterEqual(len(t), 15)
        self.assertTrue({"parsing", "cross_file", "types", "errors", "config", "composition", "help"}
                        <= {x["family"] for x in t})

    def test_case_shape(self):
        for ctx, cases in self.cases.items():
            for c in cases:
                text = c.messages[0]["content"]
                if not c.truth["locate"]:
                    self.assertIn("(contains a bug)", text)
                self.assertIn("# file: src/click/", text)
                self.assertEqual(c.truth["variant"], "click")

    def test_oracle_passes_and_unfixed_fails(self):
        c = self.cases[32 * K][0]
        good = cc.score_answer(c, "```python\n" + c.truth["original"] + "```")
        self.assertEqual(good["score"], 1.0)
        self.assertEqual(good["metrics"]["unintended"], 0)
        task = cc.load_tasks([c.truth["task"]])[0]
        mutated = cc.mutate(task["file_src"], c.truth["qualname"], c.truth["kind"], c.truth["site"])
        bad = cc.score_answer(c, "```python\n" + cc.function_source(mutated, c.truth["qualname"]) + "```")
        self.assertEqual(bad["score"], 0.0)

    def test_extra_change_is_unintended(self):
        import ast
        c = self.cases[32 * K][2]
        lines = c.truth["original"].splitlines()
        fn = ast.parse(c.truth["original"]).body[0]
        at = fn.body[0].lineno - 1          # first body line (0-based)
        if isinstance(fn.body[0], ast.Expr) and isinstance(getattr(fn.body[0], "value", None), ast.Constant):
            at = fn.body[0].end_lineno       # after a docstring
        ref = lines[fn.body[0].lineno - 1]
        indent = ref[: len(ref) - len(ref.lstrip())]
        extra = "\n".join(lines[:at] + [indent + "_unused = 0"] + lines[at:]) + "\n"
        r = cc.score_answer(c, "```python\n" + extra + "```")
        self.assertEqual(r["metrics"]["unintended"], 1)

    def test_locate_cases_hide_the_bug(self):
        c = self.cases[128 * K][1]
        self.assertTrue(c.truth["locate"])
        text = c.messages[0]["content"]
        self.assertNotIn("(contains a bug)", text)
        self.assertIn(f"# file: src/click/{c.truth['file']}", text)
        self.assertNotIn(c.truth["qualname"] + "`", text.split("fails:")[-1])
        good = cc.score_answer(c, "```python\n" + c.truth["original"] + "```")
        self.assertEqual(good["score"], 1.0)

    def test_default_filler_has_no_click(self):
        text, used = corpus().filler(self.counter, 200_000, random.Random(1))
        self.assertFalse(any("click" in u for u in used))
        self.assertNotIn("Copyright 2014 Pallets", text)
        self.assertNotIn("class _OptionParser", text)


CLASSES = [ClickVariant]


if __name__ == "__main__":
    unittest.main()
