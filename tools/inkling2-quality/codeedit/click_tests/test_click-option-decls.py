# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for Option._parse_decls in click/core.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output
def vars_of(o):
    return (o.name, o.opts, o.secondary_opts)

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(vars_of(click.Option(["-f", "--foo-bar"]))), "('foo_bar', ['-f', '--foo-bar'], [])")
    def test_02(self):
        self.assertEqual(repr(vars_of(click.Option(["--shout/--no-shout"]))), "('shout', ['--shout'], ['--no-shout'])")
    def test_03(self):
        self.assertEqual(repr(vars_of(click.Option(["--x", "dest"]))), "('dest', ['--x'], [])")
    def test_04(self):
        self.assertEqual(repr(vars_of(click.Option(["-v"]))), "('v', ['-v'], [])")
    def test_05(self):
        self.assertEqual(repr(vars_of(click.Option(["--debug/-D"]))), "('debug', ['--debug'], ['-D'])")
    def test_06(self):
        self.assertEqual(repr(vars_of(click.Option(["--a", "-b", "--long-name"]))), "('a', ['--a', '-b', '--long-name'], [])")
    def test_07(self):
        with self.assertRaises(TypeError) as cm:
            click.Option(["dest", "other"])
        self.assertEqual(str(cm.exception), "Name 'dest' defined twice")
    def test_08(self):
        self.assertEqual(repr(click.Option(["--on/--off", "-o"]).secondary_opts), "['--off']")

if __name__ == "__main__":
    unittest.main()
