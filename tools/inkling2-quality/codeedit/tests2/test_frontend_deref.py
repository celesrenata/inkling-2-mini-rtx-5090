# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/frontend.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import _deref

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(_deref({"a": {"b": {"type": "string"}}}, {"$ref": "#/a/b"}), {'type': 'string'})
    def test_02(self):
        self.assertEqual(_deref({}, {"type": "x"}), {'type': 'x'})
    def test_03(self):
        self.assertEqual(_deref({"a": 1}, {"$ref": "http://x"}), None)
    def test_04(self):
        self.assertEqual(_deref({"a": 1}, {"$ref": "#/zz"}), None)
    def test_05(self):
        self.assertEqual(_deref({"x": [{"t": 1}, {"t": 2}]}, {"$ref": "#/x/1"}), {'t': 2})
    def test_06(self):
        self.assertEqual(_deref({"x": [{"t": 1}]}, {"$ref": "#/x/5"}), None)
    def test_07(self):
        self.assertEqual(_deref({"x": [{"t": 1}]}, {"$ref": "#/x/q"}), None)
    def test_08(self):
        self.assertEqual(_deref({"a": {"$ref": "#/b"}, "b": {"v": 1}}, {"$ref": "#/a"}), {'v': 1})
    def test_09(self):
        self.assertEqual(_deref({"a": {"$ref": "#/a"}}, {"$ref": "#/a"}), {'$ref': '#/a'})
    def test_10(self):
        self.assertEqual(_deref({}, "str"), 'str')
    def test_11(self):
        self.assertEqual(_deref({}, {"$ref": 5}), {'$ref': 5})
    def test_12(self):
        self.assertEqual(_deref({"": 1}, {"$ref": "#/"}), 1)
    def test_13(self):
        self.assertEqual(_deref({"a": 3}, {"$ref": "#/a/b"}), None)
    def test_14(self):
        self.assertEqual(_deref({"x": [{"t": 1}, {"t": 2}]}, {"$ref": "#/x/0"}), {'t': 1})
    def test_15(self):
        self.assertEqual(_deref({"x": [1, 2]}, {"$ref": "#/x/2"}), None)
    def test_16(self):
        self.assertEqual(_deref({"a": {"b": {"c": 5}}}, {"$ref": "#/a/b/c"}), 5)
    def test_17(self):
        self.assertEqual(_deref({"x": [{"t": 1}, {"t": 2}]}, {"$ref": "#/x/-1"}), None)
    def test_18(self):
        self.assertEqual(_deref({"a": {"$ref": "#/b"}, "b": {"$ref": "#/c"}, "c": {"v": 3}}, {"$ref": "#/a"}), {'v': 3})
    def test_19(self):
        self.assertEqual(_deref({"a": 1}, {"$ref": "#a"}), None)

if __name__ == "__main__":
    unittest.main()
