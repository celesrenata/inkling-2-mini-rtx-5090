# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/config.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import shared_line

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(shared_line(["a", "b"], [0, 0]), ('a b', False))
    def test_02(self):
        self.assertEqual(shared_line(["a"], [300, 300]), ('a sleep=300s', True))
    def test_03(self):
        self.assertEqual(shared_line(["a"], [None, 60]), ('a', False))
    def test_04(self):
        self.assertEqual(shared_line(["a"], [30]), ('a', False))
    def test_05(self):
        self.assertEqual(shared_line([], [1.5, 1.5]), ('sleep=1.5s', True))
    def test_06(self):
        self.assertEqual(shared_line(["x"], [0, None]), ('x', False))
    def test_07(self):
        self.assertEqual(shared_line(["x"], [60, 60, 60]), ('x sleep=60s', True))
    def test_08(self):
        self.assertEqual(shared_line(["x"], []), ('x', False))
    def test_09(self):
        self.assertEqual(shared_line(["x"], [60, 120]), ('x', False))
    def test_10(self):
        self.assertEqual(shared_line(["x", "y"], [10, 10]), ('x y sleep=10s', True))
    def test_11(self):
        self.assertEqual(shared_line(["x"], [None, None]), ('x', False))

if __name__ == "__main__":
    unittest.main()
