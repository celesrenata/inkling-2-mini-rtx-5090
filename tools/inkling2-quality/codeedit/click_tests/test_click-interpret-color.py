# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for _interpret_color in click/termui.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(click.style("x", fg="red")), "'\\x1b[31mx\\x1b[0m'")
    def test_02(self):
        self.assertEqual(repr(click.style("x", fg="bright_blue")), "'\\x1b[94mx\\x1b[0m'")
    def test_03(self):
        self.assertEqual(repr(click.style("x", bg="green")), "'\\x1b[42mx\\x1b[0m'")
    def test_04(self):
        self.assertEqual(repr(click.style("x", fg=196)), "'\\x1b[38;5;196mx\\x1b[0m'")
    def test_05(self):
        self.assertEqual(repr(click.style("x", fg=(255, 0, 10))), "'\\x1b[38;2;255;0;10mx\\x1b[0m'")
    def test_06(self):
        self.assertEqual(repr(click.style("x", bg=(1, 2, 3))), "'\\x1b[48;2;1;2;3mx\\x1b[0m'")
    def test_07(self):
        with self.assertRaises(ValueError) as cm:
            click.style("x", fg="nosuch")
        self.assertEqual(str(cm.exception), "Unknown color 'nosuch'")
    def test_08(self):
        self.assertEqual(repr(click.style("x", bg=17, fg="reset")), "'\\x1b[39m\\x1b[48;5;17mx\\x1b[0m'")

if __name__ == "__main__":
    unittest.main()
