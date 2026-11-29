# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for Parameter.type_cast_value in click/core.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output

@click.command()
@click.option("--p", nargs=2, type=int)
@click.option("--m", multiple=True, type=int)
@click.option("--mp", multiple=True, nargs=2, type=(str, int))
@click.option("--d", nargs=2, type=float, default=(1.5, 2.5))
def typed(p, m, mp, d):
    click.echo(f"p={p} m={m} mp={mp} d={d}")

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(run(typed, "--p", "1", "2")), "(0, 'p=(1, 2) m=() mp=() d=(1.5, 2.5)\\n')")
    def test_02(self):
        self.assertEqual(repr(run(typed, "--p", "1", "x")), '(2, "Usage: typed [OPTIONS]\\nTry \'typed --help\' for help.\\n\\nError: Invalid value for \'--p\': \'x\' is not a valid integer.\\n")')
    def test_03(self):
        self.assertEqual(repr(run(typed, "--m", "1", "--m", "2")), "(0, 'p=None m=(1, 2) mp=() d=(1.5, 2.5)\\n')")
    def test_04(self):
        self.assertEqual(repr(run(typed, "--m", "1", "--m", "x")), '(2, "Usage: typed [OPTIONS]\\nTry \'typed --help\' for help.\\n\\nError: Invalid value for \'--m\': \'x\' is not a valid integer.\\n")')
    def test_05(self):
        self.assertEqual(repr(run(typed, "--mp", "a", "1", "--mp", "b", "2")), '(0, "p=None m=() mp=((\'a\', 1), (\'b\', 2)) d=(1.5, 2.5)\\n")')
    def test_06(self):
        self.assertEqual(repr(run(typed)), "(0, 'p=None m=() mp=() d=(1.5, 2.5)\\n')")
    def test_07(self):
        self.assertEqual(repr(run(typed, "--d", "0.5", "1")), "(0, 'p=None m=() mp=() d=(0.5, 1.0)\\n')")

if __name__ == "__main__":
    unittest.main()
