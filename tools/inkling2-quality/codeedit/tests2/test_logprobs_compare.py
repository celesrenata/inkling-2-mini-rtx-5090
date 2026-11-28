# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from qwen/scripts/logprobs_test.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import compare

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(compare([], [], 0.001), 0.0)
    def test_02(self):
        self.assertEqual(compare([(-1.0, [(1, -1.0), (2, -2.0)])], [(-1.5, [(1, -1.25), (2, -2.0)])], 0.001), 0.5)
    def test_03(self):
        self.assertEqual(compare([(-1.0, [(1, -1.0), (2, -1.0005)])], [(-1.0, [(1, -1.0), (3, -1.0004)])], 0.001), 0.0)
    def test_04(self):
        self.assertEqual(repr(compare([(-1.0, [(1, -1.0), (2, -3.0)])], [(-1.0, [(1, -1.0), (3, -1.5)])], 0.001)), 'inf')
    def test_05(self):
        self.assertEqual(compare([(-1.0, [(1, -1.0)]), (-2.0, [(1, -0.5)])], [(-1.25, [(1, -1.0)]), (-2.75, [(1, -0.25)])], 0.001), 0.75)
    def test_06(self):
        self.assertEqual(compare([(-1.0, [(1, -1.0), (2, -3.0)])], [(-1.0, [(1, -1.0), (3, -1.5)])], 2.0), 0.0)
    def test_07(self):
        self.assertEqual(compare([(-3.0, [(1, -1.0), (2, -2.0)])], [(-1.0, [(1, -1.5), (2, -2.0)])], 0.001), 2.0)
    def test_08(self):
        self.assertEqual(compare([(-1.0, [(1, -1.0)])] * 3, [(-1.0, [(1, -1.0)])] * 2, 0.001), 0.0)
    def test_09(self):
        self.assertEqual(compare([(-1.0, [(1, -1.0), (2, -1.0)])], [(-1.0, [(1, -1.0), (3, -1.0)])], 0.001), 0.0)
    def test_10(self):
        self.assertEqual(repr(compare([(-1.0, [(1, -1.0), (2, -1.002)])], [(-1.0, [(1, -1.0), (3, -1.0)])], 0.001)), 'inf')
    def test_11(self):
        self.assertEqual(compare([(-1.0, [(1, -1.0), (2, -1.0)])], [(-1.0, [(1, -1.0), (2, -1.5)])], 0.001), 0.5)

if __name__ == "__main__":
    unittest.main()
