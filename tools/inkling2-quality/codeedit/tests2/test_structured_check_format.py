# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/api/structured.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import check_format

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(check_format(None), False)
    def test_02(self):
        with self.assertRaises(ValueError) as cm:
            check_format("x")
        self.assertEqual(str(cm.exception), 'response_format must be an object')
    def test_03(self):
        self.assertEqual(check_format({"type": "text"}), False)
    def test_04(self):
        self.assertEqual(check_format({"type": "json_object"}), True)
    def test_05(self):
        with self.assertRaises(ValueError) as cm:
            check_format({"type": "bogus"})
        self.assertEqual(str(cm.exception), 'response_format.type must be text, json_object or json_schema')
    def test_06(self):
        with self.assertRaises(ValueError) as cm:
            check_format({})
        self.assertEqual(str(cm.exception), 'response_format.type must be text, json_object or json_schema')
    def test_07(self):
        with self.assertRaises(ValueError) as cm:
            check_format({"type": "json_schema"})
        self.assertEqual(str(cm.exception), 'response_format.json_schema needs a schema object')
    def test_08(self):
        with self.assertRaises(ValueError) as cm:
            check_format({"type": "json_schema", "json_schema": {"schema": {"type": "object"}}})
        self.assertEqual(str(cm.exception), 'response_format.json_schema needs a name')
    def test_09(self):
        with self.assertRaises(ValueError) as cm:
            check_format({"type": "json_schema", "json_schema": {"name": "", "schema": {"type": "object"}}})
        self.assertEqual(str(cm.exception), 'response_format.json_schema needs a name')
    def test_10(self):
        with self.assertRaises(ValueError) as cm:
            check_format({"type": "json_schema", "json_schema": {"name": 5, "schema": {"type": "object"}}})
        self.assertEqual(str(cm.exception), 'response_format.json_schema needs a name')
    def test_11(self):
        with self.assertRaises(ValueError) as cm:
            check_format({"type": "json_schema", "json_schema": {"name": "n", "strict": "yes", "schema": {"type": "object"}}})
        self.assertEqual(str(cm.exception), 'response_format.json_schema.strict must be boolean')
    def test_12(self):
        with self.assertRaises(ValueError) as cm:
            check_format({"type": "json_schema", "json_schema": {"name": "n", "schema": {"type": "array"}}})
        self.assertEqual(str(cm.exception), 'response_format schema must have type object at its root')
    def test_13(self):
        with self.assertRaises(ValueError) as cm:
            check_format({"type": "json_schema", "json_schema": {"name": "n", "schema": "object"}})
        self.assertEqual(str(cm.exception), 'response_format.json_schema needs a schema object')
    def test_14(self):
        self.assertEqual(check_format({"type": "json_schema", "json_schema": {"name": "n", "schema": {"type": "object"}}}), True)
    def test_15(self):
        self.assertEqual(check_format({"type": "json_schema", "json_schema": {"name": "n", "strict": True, "schema": {"type": "object"}}}), True)
    def test_16(self):
        with self.assertRaises(ValueError) as cm:
            check_format({"type": "json_schema", "json_schema": {"name": "n", "schema": {"type": "object", "properties": {"a": {"$ref": "http://x/y"}}}}})
        self.assertEqual(str(cm.exception), 'response_format supports only local schema references (#...)')
    def test_17(self):
        self.assertEqual(check_format({"type": "json_schema", "json_schema": {"name": "n", "schema": {"type": "object", "properties": {"a": {"$ref": "#/$defs/b"}}}}}), True)
    def test_18(self):
        with self.assertRaises(ValueError) as cm:
            check_format({"type": "json_schema", "json_schema": {"name": "n", "schema": {"type": "object", "anyOf": [{"$dynamicRef": "other"}]}}})
        self.assertEqual(str(cm.exception), 'response_format supports only local schema references (#...)')
    def test_19(self):
        self.assertEqual(check_format({"type": "json_schema", "json_schema": {"name": "n", "schema": {"type": "object", "$ref": 5}}}), True)

if __name__ == "__main__":
    unittest.main()
