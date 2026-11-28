# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/tools/serve_soak.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import is_bad

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(is_bad(NS(done=False, cancelled=False, status=200, expect=200, err=None)), True)
    def test_02(self):
        self.assertEqual(is_bad(NS(done=True, cancelled=True, status=0, expect=200, err=None)), False)
    def test_03(self):
        self.assertEqual(is_bad(NS(done=True, cancelled=True, status=0, expect=200, err="reset")), True)
    def test_04(self):
        self.assertEqual(is_bad(NS(done=True, cancelled=False, status=500, expect=200, err=None)), True)
    def test_05(self):
        self.assertEqual(is_bad(NS(done=True, cancelled=False, status=200, expect=200, err="boom")), True)
    def test_06(self):
        self.assertEqual(is_bad(NS(done=True, cancelled=False, status=400, expect=400, err="bad request")), False)
    def test_07(self):
        self.assertEqual(is_bad(NS(done=True, cancelled=False, status=200, expect=200, err="")), False)
    def test_08(self):
        self.assertEqual(is_bad(NS(done=True, cancelled=False, status=400, expect=200, err=None)), True)
    def test_09(self):
        self.assertEqual(is_bad(NS(done=False, cancelled=True, status=200, expect=200, err=None)), True)
    def test_10(self):
        self.assertEqual(is_bad(NS(done=True, cancelled=False, status=200, expect=400, err=None)), True)

if __name__ == "__main__":
    unittest.main()
