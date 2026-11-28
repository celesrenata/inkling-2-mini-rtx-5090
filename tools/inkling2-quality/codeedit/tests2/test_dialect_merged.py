# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/tests/test_inkling2_dialect.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import merged

def E(kind, text=None, call=None):
    return NS(kind=kind, text=text, call=call)

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(merged([E("content", "a"), E("content", "b")]), [('content', 'ab')])
    def test_02(self):
        self.assertEqual(merged([E("reasoning", "r"), E("content", "c"), E("reasoning", "s")]), [('reasoning', 'r'), ('content', 'c'), ('reasoning', 's')])
    def test_03(self):
        self.assertEqual(merged([E("tool_call", call=NS(name="f", arguments="{}"))]), [('call', 'f', '{}')])
    def test_04(self):
        self.assertEqual(merged([E("tool_args", "{\"a\""), E("tool_args", ": 1}")]), [('args', '{"a": 1}')])
    def test_05(self):
        self.assertEqual(merged([E("content", "a"), E("tool_args", "x"), E("tool_args", "y"), E("content", "b")]), [('content', 'a'), ('args', 'xy'), ('content', 'b')])
    def test_06(self):
        self.assertEqual(merged([E("other", "zzz"), E("content", "a")]), [('content', 'a')])
    def test_07(self):
        self.assertEqual(merged([]), [])
    def test_08(self):
        self.assertEqual(merged([E("reasoning", "1"), E("reasoning", "2"), E("reasoning", "3")]), [('reasoning', '123')])
    def test_09(self):
        self.assertEqual(merged([E("tool_call", call=NS(name="f", arguments="1")), E("tool_args", "p"), E("tool_call", call=NS(name="g", arguments="2"))]), [('call', 'f', '1'), ('args', 'p'), ('call', 'g', '2')])
    def test_10(self):
        self.assertEqual(merged([E("content", "a"), E("reasoning", "b"), E("content", "c")]), [('content', 'a'), ('reasoning', 'b'), ('content', 'c')])
    def test_11(self):
        self.assertEqual(merged([E("tool_args", "x"), E("content", "y"), E("tool_args", "z")]), [('args', 'x'), ('content', 'y'), ('args', 'z')])

if __name__ == "__main__":
    unittest.main()
