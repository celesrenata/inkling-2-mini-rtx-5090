# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for HelpFormatter.write_dl in click/formatting.py (pallets/click 8.5.1, BSD-3-Clause), recorded from the unmodified package.
import unittest

import click
from click.testing import CliRunner
def run(cmd, *args, env=None, input=None):
    r = CliRunner().invoke(cmd, list(args), env=env, input=input)
    return r.exit_code, r.output

def dl(width, rows, **kw):
    f = click.HelpFormatter(width=width)
    f.write_dl(rows, **kw)
    return f.getvalue()

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(repr(dl(40, [("a", "short"), ("longer-term", "a long help text that wraps around the column")])), "'a            short\\nlonger-term  a long help text that\\n             wraps around the column\\n'")
    def test_02(self):
        self.assertEqual(repr(dl(60, [("-f, --force", "Overwrite."), ("--very-long-option-name-here", "Description that follows")])), "'-f, --force                   Overwrite.\\n--very-long-option-name-here  Description that follows\\n'")
    def test_03(self):
        self.assertEqual(repr(dl(30, [("x", ""), ("yy", "two words")])), "'x\\nyy  two words\\n'")
    def test_04(self):
        self.assertEqual(repr(dl(50, [("a", "one"), ("b", "two")], col_max=4)), "'a  one\\nb  two\\n'")
    def test_05(self):
        self.assertEqual(repr(dl(50, [("a", "one"), ("bbb", "two")], col_spacing=5)), "'a       one\\nbbb     two\\n'")
    def test_06(self):
        with self.assertRaises(TypeError) as cm:
            dl(50, [("one", "two", "three")])
        self.assertEqual(str(cm.exception), 'Expected two columns for definition list')

if __name__ == "__main__":
    unittest.main()
