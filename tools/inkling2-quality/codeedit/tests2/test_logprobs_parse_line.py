# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/api/logprobs.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import parse_line

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(parse_line(["5", "-0.5"]), (5, -0.5, []))
    def test_02(self):
        self.assertEqual(parse_line(["5", "-0.5", "7:-1.5", "9:-2.25"]), (5, -0.5, [(7, -1.5), (9, -2.25)]))
    def test_03(self):
        self.assertEqual(parse_line(["x", "1"]), None)
    def test_04(self):
        self.assertEqual(parse_line([]), None)
    def test_05(self):
        self.assertEqual(parse_line(["1"]), None)
    def test_06(self):
        self.assertEqual(parse_line(["1", "2", "3"]), None)
    def test_07(self):
        self.assertEqual(parse_line(["1", "2", "3:4", "bad:1"]), None)
    def test_08(self):
        self.assertEqual(parse_line(["0", "0.0", "10:-3"]), (0, 0.0, [(10, -3.0)]))
    def test_09(self):
        self.assertEqual(parse_line(["1", "2", "3:4", "5:"]), None)
    def test_10(self):
        self.assertEqual(parse_line(["12", "-7.5", "1:2", "2:3", "3:4"]), (12, -7.5, [(1, 2.0), (2, 3.0), (3, 4.0)]))

if __name__ == "__main__":
    unittest.main()
