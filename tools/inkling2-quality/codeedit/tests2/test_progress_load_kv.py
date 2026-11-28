# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/engine/progress.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import load_kv

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(load_kv("basalt load: kv slot m1 100 200 300"), ('m1', 100, 200, 'slot', 300))
    def test_02(self):
        self.assertEqual(load_kv("basalt load: kv draft m 1 2"), ('m', 1, 2, 'draft', 1))
    def test_03(self):
        self.assertEqual(load_kv("basalt load: kv m 1 2"), ('m', 1, 2, '', 1))
    def test_04(self):
        self.assertEqual(load_kv("basalt load: kv m 1 2 3"), ('m', 1, 2, '', 3))
    def test_05(self):
        self.assertEqual(load_kv("basalt load: kv m 1"), None)
    def test_06(self):
        self.assertEqual(load_kv("basalt load: kv m a 2"), None)
    def test_07(self):
        self.assertEqual(load_kv("basalt load: total 5"), None)
    def test_08(self):
        self.assertEqual(load_kv(""), None)
    def test_09(self):
        self.assertEqual(load_kv("basalt load: kv slot"), None)
    def test_10(self):
        self.assertEqual(load_kv("basalt load: kv m 1 2 3 4"), None)
    def test_11(self):
        self.assertEqual(load_kv("basalt load: kv slot draft m 1 2"), None)
    def test_12(self):
        self.assertEqual(load_kv("basalt load: kv m 1 2 x"), None)
    def test_13(self):
        self.assertEqual(load_kv("  basalt   load:  kv   draft   t 10 20  "), ('t', 10, 20, 'draft', 10))
    def test_14(self):
        self.assertEqual(load_kv("basalt load: kv m 0 0 0"), ('m', 0, 0, '', 0))
    def test_15(self):
        self.assertEqual(load_kv("basalt kv m 1 2"), None)

if __name__ == "__main__":
    unittest.main()
