# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from qwen/scripts/plot_decode.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import bar

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(bar(0, 100, 10, 50), 'M0.0,100.0 V54.0 Q0.0,50.0 4.0,50.0 H6.0 Q10.0,50.0 10.0,54.0 V100.0 Z')
    def test_02(self):
        self.assertEqual(bar(5.5, 200, 20, 3), 'M5.5,200.0 V200.0 Q5.5,197.0 8.5,197.0 H22.5 Q25.5,197.0 25.5,200.0 V200.0 Z')
    def test_03(self):
        self.assertEqual(bar(1, 2, 3, 4, 1), 'M1.0,2.0 V-1.0 Q1.0,-2.0 2.0,-2.0 H3.0 Q4.0,-2.0 4.0,-1.0 V2.0 Z')
    def test_04(self):
        self.assertEqual(bar(0, 10, 2, 50), 'M0.0,10.0 V-39.0 Q0.0,-40.0 1.0,-40.0 H1.0 Q2.0,-40.0 2.0,-39.0 V10.0 Z')
    def test_05(self):
        self.assertEqual(bar(10, 100, 10, 0), 'M10.0,100.0 V100.0 Q10.0,100.0 10.0,100.0 H20.0 Q20.0,100.0 20.0,100.0 V100.0 Z')
    def test_06(self):
        self.assertEqual(bar(2, 50, 8, 5, 2), 'M2.0,50.0 V47.0 Q2.0,45.0 4.0,45.0 H8.0 Q10.0,45.0 10.0,47.0 V50.0 Z')
    def test_07(self):
        self.assertEqual(bar(0.25, 99.5, 7.75, 12.5, 6), 'M0.2,99.5 V90.9 Q0.2,87.0 4.1,87.0 H4.1 Q8.0,87.0 8.0,90.9 V99.5 Z')
    def test_08(self):
        self.assertEqual(bar(3, 40, 40, 1), 'M3.0,40.0 V40.0 Q3.0,39.0 4.0,39.0 H42.0 Q43.0,39.0 43.0,40.0 V40.0 Z')

if __name__ == "__main__":
    unittest.main()
