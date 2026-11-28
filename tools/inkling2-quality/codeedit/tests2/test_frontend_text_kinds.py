# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/frontend.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import _text_kinds

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(_text_kinds(None), (False, False))
    def test_02(self):
        self.assertEqual(_text_kinds({"type": "string"}), (True, False))
    def test_03(self):
        self.assertEqual(_text_kinds({"type": "null"}), (False, True))
    def test_04(self):
        self.assertEqual(_text_kinds({"type": ["string", "null"]}), (True, True))
    def test_05(self):
        self.assertEqual(_text_kinds({"type": ["integer"]}), (False, False))
    def test_06(self):
        self.assertEqual(_text_kinds({"type": "integer"}), (False, False))
    def test_07(self):
        self.assertEqual(_text_kinds({"enum": [1]}), (False, False))
    def test_08(self):
        self.assertEqual(_text_kinds({"const": 1}), (False, False))
    def test_09(self):
        self.assertEqual(_text_kinds({"properties": {}}), (False, False))
    def test_10(self):
        self.assertEqual(_text_kinds({"items": {}}), (False, False))
    def test_11(self):
        self.assertEqual(_text_kinds({"anyOf": [{"type": "string"}, {"type": "null"}]}), (True, True))
    def test_12(self):
        self.assertEqual(_text_kinds({"oneOf": [{"type": "string"}]}), (True, False))
    def test_13(self):
        self.assertEqual(_text_kinds({"allOf": [{"type": "string"}]}), (True, False))
    def test_14(self):
        self.assertEqual(_text_kinds({"allOf": [{"type": "string"}, {"type": "null"}]}), (False, False))
    def test_15(self):
        self.assertEqual(_text_kinds({"anyOf": []}), (False, False))
    def test_16(self):
        self.assertEqual(_text_kinds({"anyOf": [{"type": "integer"}]}), (False, False))
    def test_17(self):
        self.assertEqual(_text_kinds({"anyOf": [{"type": ["string", "null"]}]}), (True, True))
    def test_18(self):
        self.assertEqual(_text_kinds({"anyOf": [{"type": "string", "enum": ["a"]}]}), (False, False))
    def test_19(self):
        self.assertEqual(_text_kinds({"anyOf": [{}]}), (False, False))
    def test_20(self):
        self.assertEqual(_text_kinds({"anyOf": [{"type": "string"}], "oneOf": [{"type": "null"}]}), (False, False))
    def test_21(self):
        self.assertEqual(_text_kinds({"anyOf": ["x"]}), (False, False))
    def test_22(self):
        self.assertEqual(_text_kinds({}), (False, False))
    def test_23(self):
        self.assertEqual(_text_kinds({"anyOf": [{"type": "null"}]}), (False, True))
    def test_24(self):
        self.assertEqual(_text_kinds({"type": "string", "enum": ["a"]}), (True, False))
    def test_25(self):
        self.assertEqual(_text_kinds({"anyOf": [{"type": "string"}, {"$ref": "#/x"}]}), (False, False))
    def test_26(self):
        self.assertEqual(_text_kinds({"anyOf": [{"type": "string"}], "enum": [1]}), (False, False))
    def test_27(self):
        self.assertEqual(_text_kinds({"type": ["null"]}), (False, True))
    def test_28(self):
        self.assertEqual(_text_kinds("string"), (False, False))

if __name__ == "__main__":
    unittest.main()
