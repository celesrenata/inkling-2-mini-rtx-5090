# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/tools/convert/test_checkpoint.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import e4m3

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(e4m3(0), 0.0)
    def test_02(self):
        self.assertEqual(e4m3(1), 0.001953125)
    def test_03(self):
        self.assertEqual(e4m3(8), 0.015625)
    def test_04(self):
        self.assertEqual(e4m3(56), 1.0)
    def test_05(self):
        self.assertEqual(e4m3(126), 448.0)
    def test_06(self):
        self.assertEqual(repr(e4m3(127)), 'nan')
    def test_07(self):
        self.assertEqual(repr(e4m3(255)), 'nan')
    def test_08(self):
        self.assertEqual(e4m3(128), -0.0)
    def test_09(self):
        self.assertEqual(e4m3(129), -0.001953125)
    def test_10(self):
        self.assertEqual(e4m3(57), 1.125)
    def test_11(self):
        self.assertEqual(e4m3(64), 2.0)
    def test_12(self):
        self.assertEqual(e4m3(184), -1.0)
    def test_13(self):
        self.assertEqual(e4m3(7), 0.013671875)
    def test_14(self):
        self.assertEqual(e4m3(120), 256.0)
    def test_15(self):
        self.assertEqual(e4m3(119), 240.0)
    def test_16(self):
        self.assertEqual(e4m3(254), -448.0)
    def test_17(self):
        self.assertEqual(e4m3(15), 0.029296875)
    def test_18(self):
        self.assertEqual(e4m3(100), 48.0)

if __name__ == "__main__":
    unittest.main()
