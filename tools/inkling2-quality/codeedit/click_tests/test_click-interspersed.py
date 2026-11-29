# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for _OptionParser._process_args_for_options in click/parser.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output

@click.command(context_settings={"allow_interspersed_args": True})
@click.option("--flag", is_flag=True)
@click.argument("items", nargs=-1)
def inter(flag, items):
    click.echo(f"flag={flag} items={items}")
@click.command(context_settings={"allow_interspersed_args": False})
@click.option("--flag", is_flag=True)
@click.argument("items", nargs=-1)
def strict(flag, items):
    click.echo(f"flag={flag} items={items}")

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(run(inter, "a", "--flag", "b")), '(0, "flag=True items=(\'a\', \'b\')\\n")')
    def test_02(self):
        self.assertEqual(repr(run(inter, "--", "--flag")), '(0, "flag=False items=(\'--flag\',)\\n")')
    def test_03(self):
        self.assertEqual(repr(run(strict, "a", "--flag")), '(0, "flag=False items=(\'a\', \'--flag\')\\n")')
    def test_04(self):
        self.assertEqual(repr(run(strict, "--flag", "a", "b")), '(0, "flag=True items=(\'a\', \'b\')\\n")')
    def test_05(self):
        self.assertEqual(repr(run(inter, "--flag", "--", "-x")), '(0, "flag=True items=(\'-x\',)\\n")')
    def test_06(self):
        self.assertEqual(repr(run(strict, "--", "a")), '(0, "flag=False items=(\'a\',)\\n")')

if __name__ == "__main__":
    unittest.main()
