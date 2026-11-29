# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for _split_opt in click/parser.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output
import click.parser

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(click.parser._split_opt("--foo")), "('--', 'foo')")
    def test_02(self):
        self.assertEqual(repr(click.parser._split_opt("-f")), "('-', 'f')")
    def test_03(self):
        self.assertEqual(repr(click.parser._split_opt("foo")), "('', 'foo')")
    def test_04(self):
        self.assertEqual(repr(click.parser._split_opt("++x")), "('++', 'x')")
    def test_05(self):
        self.assertEqual(repr(click.parser._split_opt("/w")), "('/', 'w')")
    def test_06(self):
        self.assertEqual(repr(click.parser._split_opt("-")), "('-', '')")
    def test_07(self):
        self.assertEqual(repr(click.parser._split_opt("--")), "('--', '')")

if __name__ == "__main__":
    unittest.main()
