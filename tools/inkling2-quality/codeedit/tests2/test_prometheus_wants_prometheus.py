# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/prometheus.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import wants_prometheus

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(wants_prometheus(None, "prometheus"), True)
    def test_02(self):
        self.assertEqual(wants_prometheus(None, "PROM"), True)
    def test_03(self):
        self.assertEqual(wants_prometheus(None, "openmetrics"), True)
    def test_04(self):
        self.assertEqual(wants_prometheus(None, "json"), False)
    def test_05(self):
        self.assertEqual(wants_prometheus(None, None), False)
    def test_06(self):
        self.assertEqual(wants_prometheus("text/plain", None), True)
    def test_07(self):
        self.assertEqual(wants_prometheus("application/json", None), False)
    def test_08(self):
        self.assertEqual(wants_prometheus("text/plain;q=0.5, application/json", None), False)
    def test_09(self):
        self.assertEqual(wants_prometheus("application/json;q=0.5, text/plain;q=0.9", None), True)
    def test_10(self):
        self.assertEqual(wants_prometheus("text/plain;q=0", None), False)
    def test_11(self):
        self.assertEqual(wants_prometheus("application/openmetrics-text", None), True)
    def test_12(self):
        self.assertEqual(wants_prometheus("*/*", None), False)
    def test_13(self):
        self.assertEqual(wants_prometheus("", None), False)
    def test_14(self):
        self.assertEqual(wants_prometheus("text/plain;q=abc", None), False)
    def test_15(self):
        self.assertEqual(wants_prometheus("  ,text/plain", None), True)
    def test_16(self):
        self.assertEqual(wants_prometheus("text/plain, application/json", None), True)
    def test_17(self):
        self.assertEqual(wants_prometheus("application/json, text/plain;q=0.5", None), False)
    def test_18(self):
        self.assertEqual(wants_prometheus("TEXT/PLAIN", None), True)
    def test_19(self):
        self.assertEqual(wants_prometheus("text/html", None), False)
    def test_20(self):
        self.assertEqual(wants_prometheus("text/plain;charset=utf-8;q=0.8, application/json;q=0.7", None), True)
    def test_21(self):
        self.assertEqual(wants_prometheus("application/json;q=0, text/plain;q=0.1", None), True)
    def test_22(self):
        self.assertEqual(wants_prometheus("text/plain;q=-1", None), False)
    def test_23(self):
        self.assertEqual(wants_prometheus("application/json", "prometheus"), True)
    def test_24(self):
        self.assertEqual(wants_prometheus("text/plain;Q=0.4", None), True)
    def test_25(self):
        self.assertEqual(wants_prometheus("application/json;q=0.3, text/plain;q=0.3", ""), True)

if __name__ == "__main__":
    unittest.main()
