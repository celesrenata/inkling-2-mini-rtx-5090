# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for MissingParameter.format_message in click/exceptions.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output

@click.command()
@click.option("--level", type=click.Choice(["low", "high"]), required=True)
def need_opt(level):
    click.echo(level)
@click.command()
@click.argument("path")
def need_arg(path):
    click.echo(path)
@click.command()
@click.option("--item", multiple=True, required=True)
@click.option("--size", nargs=2, type=int, required=True)
def need_multi(item, size):
    click.echo(f"{item} {size}")
@click.command()
@click.argument("files", nargs=-1, required=True)
def need_files(files):
    click.echo(f"{files}")

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(run(need_opt)), '(2, "Usage: need-opt [OPTIONS]\\nTry \'need-opt --help\' for help.\\n\\nError: Missing option \'--level\'. Choose from:\\n\\tlow,\\n\\thigh\\n")')
    def test_02(self):
        self.assertEqual(repr(run(need_arg)), '(2, "Usage: need-arg [OPTIONS] PATH\\nTry \'need-arg --help\' for help.\\n\\nError: Missing argument \'PATH\'.\\n")')
    def test_03(self):
        self.assertEqual(repr(run(need_multi, "--size", "1", "2")), '(2, "Usage: need-multi [OPTIONS]\\nTry \'need-multi --help\' for help.\\n\\nError: Missing option \'--item\'.\\n")')
    def test_04(self):
        self.assertEqual(repr(run(need_files)), '(2, "Usage: need-files [OPTIONS] FILES...\\nTry \'need-files --help\' for help.\\n\\nError: Missing argument \'FILES...\'.\\n")')
    def test_05(self):
        self.assertEqual(repr(click.MissingParameter(param_type="parameter").format_message()), "'Missing parameter.'")
    def test_06(self):
        self.assertEqual(repr(click.MissingParameter(message="custom", param_hint="--x").format_message()), "'Missing None --x. custom'")

if __name__ == "__main__":
    unittest.main()
