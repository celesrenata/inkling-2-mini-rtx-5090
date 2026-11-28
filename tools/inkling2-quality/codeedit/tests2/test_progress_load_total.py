# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/engine/progress.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import load_total

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(load_total("basalt load: total 123"), 123)
    def test_02(self):
        self.assertEqual(load_total("basalt load: total x"), None)
    def test_03(self):
        self.assertEqual(load_total("basalt load: total 1 2"), None)
    def test_04(self):
        self.assertEqual(load_total("basalt load: kv 1"), None)
    def test_05(self):
        self.assertEqual(load_total("total 5"), None)
    def test_06(self):
        self.assertEqual(load_total(""), None)
    def test_07(self):
        self.assertEqual(load_total("basalt load: total 0"), 0)
    def test_08(self):
        self.assertEqual(load_total("basalt load: total"), None)
    def test_09(self):
        self.assertEqual(load_total("x load: total 5"), None)
    def test_10(self):
        self.assertEqual(load_total("basalt save: total 5"), None)

if __name__ == "__main__":
    unittest.main()
