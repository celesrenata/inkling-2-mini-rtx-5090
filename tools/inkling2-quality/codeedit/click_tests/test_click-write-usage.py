# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for HelpFormatter.write_usage in click/formatting.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output

def usage(width, prog, args, **kw):
    f = click.HelpFormatter(width=width)
    f.write_usage(prog, args, **kw)
    return f.getvalue()

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(usage(80, "prog", "[OPTIONS] FILE")), "'Usage: prog [OPTIONS] FILE\\n'")
    def test_02(self):
        self.assertEqual(repr(usage(30, "a-very-long-program-name", "[OPTIONS] SRC... DST")), "'Usage: a-very-long-program-name \\n           [OPTIONS] SRC...\\n           DST\\n'")
    def test_03(self):
        self.assertEqual(repr(usage(40, "prog", "")), "'Usage: prog\\n'")
    def test_04(self):
        self.assertEqual(repr(usage(80, "prog", "ARGS", prefix="Run: ")), "'Run: prog ARGS\\n'")
    def test_05(self):
        self.assertEqual(repr(usage(20, "p", "[OPTIONS] ONE TWO THREE FOUR FIVE SIX")), "'Usage: p \\n           [OPTIONS]\\n           ONE TWO\\n           THREE\\n           FOUR FIVE\\n           SIX\\n'")

if __name__ == "__main__":
    unittest.main()
