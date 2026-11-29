# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for _unpack_args in click/parser.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output
import click.parser

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(click.parser._unpack_args(["a", "b", "c", "d"], [1, -1, 1])), "(('a', ('b', 'c'), 'd'), [])")
    def test_02(self):
        self.assertEqual(repr(click.parser._unpack_args(["a", "b", "c"], [2, 1])), "((('a', 'b'), 'c'), [])")
    def test_03(self):
        self.assertEqual(repr(click.parser._unpack_args(["a", "b", "c", "d", "e"], [-1, 2])), "((('a', 'b', 'c'), ('d', 'e')), [])")
    def test_04(self):
        self.assertEqual(repr(click.parser._unpack_args(["a"], [1, 1])), "(('a', Sentinel.UNSET), [])")
    def test_05(self):
        self.assertEqual(repr(click.parser._unpack_args([], [-1])), '(((),), [])')
    def test_06(self):
        self.assertEqual(repr(click.parser._unpack_args(["x", "y", "z"], [1])), "(('x',), ['y', 'z'])")
    def test_07(self):
        self.assertEqual(repr(click.parser._unpack_args(["p", "q", "r", "s"], [2, -1])), "((('p', 'q'), ('r', 's')), [])")

if __name__ == "__main__":
    unittest.main()
