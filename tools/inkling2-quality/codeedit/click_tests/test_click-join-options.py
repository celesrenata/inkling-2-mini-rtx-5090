# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for join_options in click/formatting.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output
import click.formatting

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(click.formatting.join_options(["--foo", "-f"])), "('-f, --foo', False)")
    def test_02(self):
        self.assertEqual(repr(click.formatting.join_options(["/debug"])), "('/debug', True)")
    def test_03(self):
        self.assertEqual(repr(click.formatting.join_options(["--a", "--b", "-c"])), "('-c, --a, --b', False)")
    def test_04(self):
        self.assertEqual(repr(click.formatting.join_options(["-x"])), "('-x', False)")
    def test_05(self):
        self.assertEqual(repr(click.formatting.join_options([])), "('', False)")
    def test_06(self):
        self.assertEqual(repr(click.formatting.join_options(["--long", "/s", "-q"])), "('/s, -q, --long', True)")

if __name__ == "__main__":
    unittest.main()
