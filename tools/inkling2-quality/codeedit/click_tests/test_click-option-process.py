# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for _Option.process in click/parser.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output

@click.command()
@click.option("-v", "--verbose", count=True)
@click.option("--x", multiple=True, type=int)
@click.option("--mode", flag_value="fast")
def counting(verbose, x, mode):
    click.echo(f"v={verbose} x={x} mode={mode}")

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(run(counting, "-vvv")), "(0, 'v=3 x=() mode=None\\n')")
    def test_02(self):
        self.assertEqual(repr(run(counting, "-v", "--verbose")), "(0, 'v=2 x=() mode=None\\n')")
    def test_03(self):
        self.assertEqual(repr(run(counting, "--x", "1", "--x", "2")), "(0, 'v=0 x=(1, 2) mode=None\\n')")
    def test_04(self):
        self.assertEqual(repr(run(counting, "--mode")), "(0, 'v=0 x=() mode=fast\\n')")
    def test_05(self):
        self.assertEqual(repr(run(counting)), "(0, 'v=0 x=() mode=None\\n')")
    def test_06(self):
        self.assertEqual(repr(run(counting, "-vv", "--x", "5", "--mode")), "(0, 'v=2 x=(5,) mode=fast\\n')")

if __name__ == "__main__":
    unittest.main()
