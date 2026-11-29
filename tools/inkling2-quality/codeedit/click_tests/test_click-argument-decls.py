# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for Argument._parse_decls in click/core.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(click.Argument(["filename"]).name), "'filename'")
    def test_02(self):
        self.assertEqual(repr(click.Argument(["file-name"]).name), "'file_name'")
    def test_03(self):
        self.assertEqual(repr(click.Argument(["Src"]).name), "'src'")
    def test_04(self):
        with self.assertRaises(TypeError) as cm:
            click.Argument(["a", "b"])
        self.assertEqual(str(cm.exception), "Arguments take exactly one parameter declaration, got 2: ['a', 'b'].")
    def test_05(self):
        with self.assertRaises(TypeError) as cm:
            click.Argument([])
        self.assertEqual(str(cm.exception), 'Argument is marked as exposed, but does not have a name.')
    def test_06(self):
        self.assertEqual(repr(click.Argument(["x"], nargs=2).nargs), '2')

if __name__ == "__main__":
    unittest.main()
