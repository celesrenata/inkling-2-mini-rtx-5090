# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/tools/greedy_identity.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import set_args

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(set_args(["--a", "1", "--b"], ["--a", "2"]), ['--a', '2', '--b'])
    def test_02(self):
        self.assertEqual(set_args(["--a", "1"], ["--c", "3"]), ['--a', '1', '--c', '3'])
    def test_03(self):
        self.assertEqual(set_args(["--a", "1"], ["--a"]), ['--a'])
    def test_04(self):
        self.assertEqual(set_args(["--a"], ["--a", "5"]), ['--a', '5'])
    def test_05(self):
        self.assertEqual(set_args(["--a", "1", "--b", "2"], ["--b", "9", "--c"]), ['--a', '1', '--b', '9', '--c'])
    def test_06(self):
        self.assertEqual(set_args([], ["--x"]), ['--x'])
    def test_07(self):
        self.assertEqual(set_args(["--a", "1"], []), ['--a', '1'])
    def test_08(self):
        self.assertEqual(set_args(["--x", "--y", "v"], ["--x", "w"]), ['--x', 'w', '--y', 'v'])
    def test_09(self):
        self.assertEqual(set_args(["--a", "1", "--b"], ["--b", "--a", "7"]), ['--a', '7', '--b'])
    def test_10(self):
        self.assertEqual(set_args(["--a", "1", "--b", "2"], ["--a", "3", "--b", "4"]), ['--a', '3', '--b', '4'])
    def test_11(self):
        self.assertEqual(set_args(["p", "--a", "1", "q"], ["--a", "2"]), ['p', '--a', '2', 'q'])
    def test_12(self):
        self.assertEqual(set_args(["--a", "1"], ["--b", "--c", "x", "--d"]), ['--a', '1', '--b', '--c', 'x', '--d'])
    def test_13(self):
        self.assertEqual(set_args(["--a", "--b"], ["--a", "--b", "2"]), ['--a', '--b', '2'])

if __name__ == "__main__":
    unittest.main()
