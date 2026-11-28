# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/tools/serve_soak.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import series

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(series([], 0, 10, 1), [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    def test_02(self):
        self.assertEqual(series([NS(chunks=[0.5, 1.5, 1.6], tokens=9)], 0, 4, 1), [3.0, 6.0, 0.0, 0.0])
    def test_03(self):
        self.assertEqual(series([NS(chunks=[], tokens=9), NS(chunks=[1.0], tokens=0)], 0, 3, 1), [0.0, 0.0, 0.0])
    def test_04(self):
        self.assertEqual(series([NS(chunks=[1.0, 3.0], tokens=8)], 0, 10, 2), [2.0, 2.0, 0.0, 0.0, 0.0])
    def test_05(self):
        self.assertEqual(series([NS(chunks=[-3.0, 2.0, 10.0, 11.0], tokens=8)], 0, 10, 1), [0.0, 0.0, 2.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    def test_06(self):
        self.assertEqual(series([NS(chunks=[5.0], tokens=4)], 0, 0.5, 1), [0.0])
    def test_07(self):
        self.assertEqual(series([NS(chunks=[11.0, 12.0], tokens=6)], 10, 14, 2), [1.5, 1.5])
    def test_08(self):
        self.assertEqual(series([NS(chunks=[0.1], tokens=2), NS(chunks=[0.2, 0.9], tokens=4)], 0, 2, 0.5), [8.0, 4.0, 0.0, 0.0])
    def test_09(self):
        self.assertEqual(series([NS(chunks=[3.9], tokens=5)], 0, 4, 1), [0.0, 0.0, 0.0, 5.0])
    def test_10(self):
        self.assertEqual(series([NS(chunks=[0.0, 4.0], tokens=6)], 0, 4, 1), [3.0, 0.0, 0.0, 0.0])
    def test_11(self):
        self.assertEqual(series([NS(chunks=[2.0], tokens=1)], 0, 7, 3), [0.3333333333333333, 0.0])

if __name__ == "__main__":
    unittest.main()
