# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from qwen/scripts/ab_decode.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import parse

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(parse("-"), {})
    def test_02(self):
        self.assertEqual(parse("A=1"), {'A': '1'})
    def test_03(self):
        self.assertEqual(parse("A=1,B=2"), {'A': '1', 'B': '2'})
    def test_04(self):
        self.assertEqual(parse("Q=norm,silu"), {'Q': 'norm,silu'})
    def test_05(self):
        self.assertEqual(parse("X"), {})
    def test_06(self):
        self.assertEqual(parse("A=b=c"), {'A': 'b=c'})
    def test_07(self):
        self.assertEqual(parse("A=1,B=x,y,z"), {'A': '1', 'B': 'x,y,z'})
    def test_08(self):
        self.assertEqual(parse(""), {})
    def test_09(self):
        self.assertEqual(parse("A=1,,B=2"), {'A': '1,', 'B': '2'})
    def test_10(self):
        self.assertEqual(parse("x,A=1"), {'A': '1'})
    def test_11(self):
        self.assertEqual(parse("A=,B="), {'A': '', 'B': ''})
    def test_12(self):
        self.assertEqual(parse("K=v1,v2,L=w"), {'K': 'v1,v2', 'L': 'w'})

if __name__ == "__main__":
    unittest.main()
