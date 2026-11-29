# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for Option.value_from_envvar in click/core.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output

@click.command()
@click.option("--n", envvar="APP_N", type=int, default=1, show_default=True)
@click.option("--word", envvar="APP_WORD", multiple=True)
@click.option("--pair", envvar="APP_PAIR", nargs=2, type=int)
def env_cmd(n, word, pair):
    click.echo(f"n={n} word={word} pair={pair}")
@click.command(context_settings={"auto_envvar_prefix": "TOOL"})
@click.option("--depth", type=int, default=3)
def auto_env(depth):
    click.echo(f"depth={depth}")
@click.command(context_settings={"default_map": {"n": 7}})
@click.option("--n", envvar="APP_N", type=int, default=1)
def mapped(n):
    click.echo(f"n={n}")

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(run(env_cmd)), "(0, 'n=1 word=() pair=None\\n')")
    def test_02(self):
        self.assertEqual(repr(run(env_cmd, env={"APP_N": "3"})), "(0, 'n=3 word=() pair=None\\n')")
    def test_03(self):
        self.assertEqual(repr(run(env_cmd, env={"APP_WORD": "a b  c"})), '(0, "n=1 word=(\'a\', \'b\', \'c\') pair=None\\n")')
    def test_04(self):
        self.assertEqual(repr(run(env_cmd, env={"APP_PAIR": "4 5"})), "(0, 'n=1 word=() pair=(4, 5)\\n')")
    def test_05(self):
        self.assertEqual(repr(run(env_cmd, env={"APP_PAIR": "4"})), '(2, "Usage: env [OPTIONS]\\nTry \'env --help\' for help.\\n\\nError: Invalid value for \'--pair\': Takes 2 values but 1 was given.\\n")')
    def test_06(self):
        self.assertEqual(repr(run(auto_env, env={"TOOL_DEPTH": "9"})), "(0, 'depth=9\\n')")
    def test_07(self):
        self.assertEqual(repr(run(env_cmd, "--n", "2", env={"APP_N": "3"})), "(0, 'n=2 word=() pair=None\\n')")

if __name__ == "__main__":
    unittest.main()
