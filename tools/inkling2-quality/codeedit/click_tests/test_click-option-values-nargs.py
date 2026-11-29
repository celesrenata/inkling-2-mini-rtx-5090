# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for _OptionParser._get_value_from_state in click/parser.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output

@click.command()
@click.option("--pt", nargs=2, type=int)
@click.option("--name")
@click.option("--tag", multiple=True)
def nargs(pt, name, tag):
    click.echo(f"pt={pt} name={name} tag={tag}")

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(run(nargs, "--pt", "1", "2")), "(0, 'pt=(1, 2) name=None tag=()\\n')")
    def test_02(self):
        self.assertEqual(repr(run(nargs, "--pt", "1")), '(2, "Error: Option \'--pt\' requires 2 arguments.\\n")')
    def test_03(self):
        self.assertEqual(repr(run(nargs, "--name=val")), "(0, 'pt=None name=val tag=()\\n')")
    def test_04(self):
        self.assertEqual(repr(run(nargs, "--name")), '(2, "Error: Option \'--name\' requires an argument.\\n")')
    def test_05(self):
        self.assertEqual(repr(run(nargs, "--tag", "a", "--tag", "b")), '(0, "pt=None name=None tag=(\'a\', \'b\')\\n")')
    def test_06(self):
        self.assertEqual(repr(run(nargs, "--pt", "3", "4", "--name", "n")), "(0, 'pt=(3, 4) name=n tag=()\\n')")
    def test_07(self):
        self.assertEqual(repr(run(nargs, "--name", "--tag")), "(0, 'pt=None name=--tag tag=()\\n')")

if __name__ == "__main__":
    unittest.main()
