# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/frontend.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import _mark_with

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(_mark_with("x <a> y <b>", {"<a>": "A", "<b>": "B"}, re.compile("<a>|<b>"), "<", True), 'x A y B')
    def test_02(self):
        self.assertEqual(_mark_with("x <a> y <b>", {"<a>": "A", "<b>": "B"}, re.compile("<a>|<b>"), "<", False), 'x A y B')
    def test_03(self):
        self.assertEqual(_mark_with("x <a>", {"<a>": "A"}, None, "<", True), 'x <a>')
    def test_04(self):
        self.assertEqual(_mark_with("x a", {"<a>": "A"}, re.compile("<a>"), "<", True), 'x a')
    def test_05(self):
        self.assertEqual(_mark_with("x a", {"a": "A"}, re.compile("a"), "", True), 'x A')
    def test_06(self):
        self.assertEqual(_mark_with("no tags here <", {"<a>": "A"}, re.compile("<a>"), "<", False), 'no tags here <')
    def test_07(self):
        self.assertEqual(_mark_with("<a>", {"<a>": "<b>", "<b>": "Z"}, re.compile("<a>|<b>"), "<", False), 'Z')
    def test_08(self):
        self.assertEqual(_mark_with("<a>", {"<a>": "<b>", "<b>": "Z"}, re.compile("<a>|<b>"), "<", True), '<b>')
    def test_09(self):
        self.assertEqual(_mark_with("<b> <a>", {"<a>": "1", "<b>": "2"}, re.compile("<a>|<b>"), "<", False), '2 1')
    def test_10(self):
        self.assertEqual(_mark_with("<a><a>", {"<a>": "1"}, re.compile("<a>"), "", False), '11')
    def test_11(self):
        self.assertEqual(_mark_with("", {"<a>": "1"}, re.compile("<a>"), "", True), '')

if __name__ == "__main__":
    unittest.main()
