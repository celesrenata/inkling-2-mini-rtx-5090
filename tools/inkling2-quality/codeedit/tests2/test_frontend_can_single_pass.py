# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/frontend.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import _can_single_pass

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(_can_single_pass((("<a>", "[A]"), ("<b>", "[B]"))), True)
    def test_02(self):
        self.assertEqual(_can_single_pass((("", "x"),)), False)
    def test_03(self):
        self.assertEqual(_can_single_pass((("a", ""),)), False)
    def test_04(self):
        self.assertEqual(_can_single_pass((("<a>", "<"),)), False)
    def test_05(self):
        self.assertEqual(_can_single_pass((("ab", "1"), ("abc", "2"))), False)
    def test_06(self):
        self.assertEqual(_can_single_pass((("ab", "1"), ("bc", "2"))), False)
    def test_07(self):
        self.assertEqual(_can_single_pass((("ab", "1"), ("cd", "2"))), True)
    def test_08(self):
        self.assertEqual(_can_single_pass((("x", "y"),)), True)
    def test_09(self):
        self.assertEqual(_can_single_pass((("aa", "1"),)), True)
    def test_10(self):
        self.assertEqual(_can_single_pass((("abc", "x"), ("cab", "y"))), False)
    def test_11(self):
        self.assertEqual(_can_single_pass(()), True)
    def test_12(self):
        self.assertEqual(_can_single_pass((("abcd", "1"), ("xbcy", "2"))), True)
    def test_13(self):
        self.assertEqual(_can_single_pass((("abc", "1"), ("xaby", "2"))), True)
    def test_14(self):
        self.assertEqual(_can_single_pass((("<t1>", "A"), ("<t2>", "B"), ("<t3>", "C"))), True)
    def test_15(self):
        self.assertEqual(_can_single_pass((("a", "1"), ("xay", "2"))), False)
    def test_16(self):
        self.assertEqual(_can_single_pass((("pq", "1"), ("qr", "2"), ("zz", "3"))), False)
    def test_17(self):
        self.assertEqual(_can_single_pass((("abcde", "1"), ("cd", "2"))), False)
    def test_18(self):
        self.assertEqual(_can_single_pass((("<a>", "Z"), ("<b>", "<"))), False)
    def test_19(self):
        self.assertEqual(_can_single_pass((("ab", "b"),)), False)

if __name__ == "__main__":
    unittest.main()
