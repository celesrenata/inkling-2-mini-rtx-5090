# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for _Argument.process in click/parser.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output

@click.command()
@click.argument("src", nargs=-1)
@click.argument("dst", nargs=1)
def copy(src, dst):
    click.echo(f"src={src} dst={dst}")
@click.command()
@click.argument("pair", nargs=2)
@click.argument("rest", nargs=-1)
def pairs(pair, rest):
    click.echo(f"pair={pair} rest={rest}")

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(run(copy, "a", "b", "c")), '(0, "src=(\'a\', \'b\') dst=c\\n")')
    def test_02(self):
        self.assertEqual(repr(run(copy, "only")), "(0, 'src=() dst=only\\n')")
    def test_03(self):
        self.assertEqual(repr(run(copy)), '(2, "Usage: copy [OPTIONS] [SRC]... DST\\nTry \'copy --help\' for help.\\n\\nError: Missing argument \'DST\'.\\n")')
    def test_04(self):
        self.assertEqual(repr(run(pairs, "x", "y")), '(0, "pair=(\'x\', \'y\') rest=()\\n")')
    def test_05(self):
        self.assertEqual(repr(run(pairs, "x", "y", "z", "w")), '(0, "pair=(\'x\', \'y\') rest=(\'z\', \'w\')\\n")')
    def test_06(self):
        self.assertEqual(repr(run(pairs, "x")), '(2, "Error: Argument \'pair\' takes 2 values.\\n")')

if __name__ == "__main__":
    unittest.main()
