# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/totals.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import totals_cost

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(totals_cost({}), 0.0)
    def test_02(self):
        self.assertEqual(totals_cost({"prompt": 1000000}, 3, 0), 3.0)
    def test_03(self):
        self.assertEqual(totals_cost({"prompt": 1000000, "reused": 400000}, 3, 15, 4, 0.5), 2.6)
    def test_04(self):
        self.assertEqual(totals_cost({"prompt": 1000000, "written": 500000}, 2, 10), 7.0)
    def test_05(self):
        self.assertEqual(totals_cost({"prompt": 100, "reused": 500}, 1000000, 0, 2000000, 500000), 50.0)
    def test_06(self):
        self.assertEqual(totals_cost({"prompt": None, "reused": None, "written": None}, 1, 1), 0.0)
    def test_07(self):
        self.assertEqual(totals_cost({"prompt": 1000000, "reused": 250000}, 8, 0, None, 1), 6.25)
    def test_08(self):
        self.assertEqual(totals_cost({"prompt": 1000000, "reused": 250000}, 8, 0, 2, None), 3.5)
    def test_09(self):
        self.assertEqual(totals_cost({"written": 2000000}, 0, 5), 10.0)
    def test_10(self):
        self.assertEqual(totals_cost({"prompt": 1000000, "reused": 250000, "written": 1000000}, 4, 8, 0, 0), 8.0)
    def test_11(self):
        self.assertEqual(totals_cost({"prompt": 2000000}, None, None), 0.0)
    def test_12(self):
        self.assertEqual(totals_cost({"prompt": 1000000, "reused": 1000000}, 5, 1, 7, 2), 2.0)

if __name__ == "__main__":
    unittest.main()
