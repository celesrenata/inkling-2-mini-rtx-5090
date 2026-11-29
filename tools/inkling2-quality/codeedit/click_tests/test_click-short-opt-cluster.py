# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for _OptionParser._match_short_opt in click/parser.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output

@click.command()
@click.option("-a", is_flag=True)
@click.option("-b", is_flag=True)
@click.option("-c", "cval")
def flags(a, b, cval):
    click.echo(f"a={a} b={b} c={cval}")

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(run(flags, "-ab")), "(0, 'a=True b=True c=None\\n')")
    def test_02(self):
        self.assertEqual(repr(run(flags, "-abc", "v")), "(0, 'a=True b=True c=v\\n')")
    def test_03(self):
        self.assertEqual(repr(run(flags, "-cv")), "(0, 'a=False b=False c=v\\n')")
    def test_04(self):
        self.assertEqual(repr(run(flags, "-ba", "-c", "w")), "(0, 'a=True b=True c=w\\n')")
    def test_05(self):
        self.assertEqual(repr(run(flags, "-ax")), '(2, "Usage: flags [OPTIONS]\\nTry \'flags --help\' for help.\\n\\nError: No such option \'-x\'.\\n")')
    def test_06(self):
        self.assertEqual(repr(run(flags, "-c")), '(2, "Error: Option \'-c\' requires an argument.\\n")')
    def test_07(self):
        self.assertEqual(repr(run(flags, "-abcxyz")), "(0, 'a=True b=True c=xyz\\n')")

if __name__ == "__main__":
    unittest.main()
