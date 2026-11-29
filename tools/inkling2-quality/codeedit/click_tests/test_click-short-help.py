# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for _make_default_short_help in click/utils.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output
import click.utils
def short(h, n):
    return click.utils._make_default_short_help(h, n)

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(short("This is a long sentence. And another.", 20)), "'This is a long...'")
    def test_02(self):
        self.assertEqual(repr(short("Short.", 45)), "'Short.'")
    def test_03(self):
        self.assertEqual(repr(short("First sentence. Second sentence that is long.", 45)), "'First sentence.'")
    def test_04(self):
        self.assertEqual(repr(short("word " * 20, 30)), "'word word word word word...'")
    def test_05(self):
        self.assertEqual(repr(short("\x08Keep this exactly as is.", 10)), "'\\x08Keep...'")
    def test_06(self):
        self.assertEqual(repr(short("a.b.c d", 3)), "'...'")
    def test_07(self):
        self.assertEqual(repr(short("", 10)), "''")
    def test_08(self):
        self.assertEqual(repr(short("Multi\nline\n\nparagraph two", 45)), "'Multi line'")

if __name__ == "__main__":
    unittest.main()
