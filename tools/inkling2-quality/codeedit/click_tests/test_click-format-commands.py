# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for Group.format_commands in click/core.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output

@click.group(context_settings={"token_normalize_func": str.lower})
def grp():
    pass
@grp.command()
def sub():
    click.echo("sub ran")
@grp.command(name="build-all")
@click.option("--jobs", type=int, default=1)
def build_all(jobs):
    click.echo(f"build jobs={jobs}")
@click.group(chain=True)
def pipe():
    pass
@pipe.command()
def one():
    click.echo("one")
@pipe.command()
def two():
    click.echo("two")

@click.group()
def big():
    """A group with several commands."""
@big.command(help="Create a new project from the given template, copying files and resolving variables.")
def create():
    pass
@big.command(short_help="Remove it.")
def remove():
    pass
@big.command(name="list-all", help="List.")
def list_all():
    pass
@click.group()
def hidden():
    pass
@hidden.command(hidden=True)
def secret():
    pass
@hidden.command(help="Visible one.")
def shown():
    pass
@click.group()
def empty():
    pass

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(run(grp, "--help")), "(0, 'Usage: grp [OPTIONS] COMMAND [ARGS]...\\n\\nOptions:\\n  --help  Show this message and exit.\\n\\nCommands:\\n  build-all\\n  sub\\n')")
    def test_02(self):
        self.assertEqual(repr(run(pipe, "--help")), "(0, 'Usage: pipe [OPTIONS] COMMAND1 [ARGS]... [COMMAND2 [ARGS]...]...\\n\\nOptions:\\n  --help  Show this message and exit.\\n\\nCommands:\\n  one\\n  two\\n')")
    def test_03(self):
        self.assertEqual(repr(run(big, "--help")), "(0, 'Usage: big [OPTIONS] COMMAND [ARGS]...\\n\\n  A group with several commands.\\n\\nOptions:\\n  --help  Show this message and exit.\\n\\nCommands:\\n  create    Create a new project from the given template, copying files and...\\n  list-all  List.\\n  remove    Remove it.\\n')")
    def test_04(self):
        self.assertEqual(repr(run(hidden, "--help")), "(0, 'Usage: hidden [OPTIONS] COMMAND [ARGS]...\\n\\nOptions:\\n  --help  Show this message and exit.\\n\\nCommands:\\n  shown  Visible one.\\n')")
    def test_05(self):
        self.assertEqual(repr(run(big, "--help", env={"COLUMNS": "40"})), "(0, 'Usage: big [OPTIONS] COMMAND [ARGS]...\\n\\n  A group with several commands.\\n\\nOptions:\\n  --help  Show this message and exit.\\n\\nCommands:\\n  create    Create a new project from the given template, copying files and...\\n  list-all  List.\\n  remove    Remove it.\\n')")

if __name__ == "__main__":
    unittest.main()
