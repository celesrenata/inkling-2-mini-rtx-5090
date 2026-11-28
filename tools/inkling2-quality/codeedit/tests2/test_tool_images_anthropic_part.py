# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/tests/test_tool_result_images.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import anthropic_part

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(anthropic_part({"t": "hi"}), {'type': 'text', 'text': 'hi'})
    def test_02(self):
        self.assertEqual(anthropic_part({"i": "data:image/png;base64,QUJD"}), {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/png', 'data': 'QUJD'}})
    def test_03(self):
        self.assertEqual(anthropic_part({"i": "data:image/jpeg,xyz"}), {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/jpeg', 'data': 'xyz'}})
    def test_04(self):
        self.assertEqual(anthropic_part({"i": "http://x/y"}), {'type': 'image', 'source': {'type': 'url', 'url': 'http://x/y'}})
    def test_05(self):
        self.assertEqual(anthropic_part({"i": "https://x"}), {'type': 'image', 'source': {'type': 'url', 'url': 'https://x'}})
    def test_06(self):
        self.assertEqual(anthropic_part({"i": "/tmp/a.png"}), {'type': 'image', 'source': {'type': 'path', 'path': '/tmp/a.png'}})
    def test_07(self):
        self.assertEqual(anthropic_part({"i": "data:;base64,Q"}), {'type': 'image', 'source': {'type': 'base64', 'media_type': '', 'data': 'Q'}})
    def test_08(self):
        self.assertEqual(anthropic_part({"t": "a", "i": "b"}), {'type': 'text', 'text': 'a'})
    def test_09(self):
        self.assertEqual(anthropic_part({"i": "data:text/x,a,b"}), {'type': 'image', 'source': {'type': 'base64', 'media_type': 'text/x', 'data': 'a,b'}})
    def test_10(self):
        self.assertEqual(anthropic_part({"t": ""}), {'type': 'text', 'text': ''})
    def test_11(self):
        self.assertEqual(anthropic_part({"i": "httpx"}), {'type': 'image', 'source': {'type': 'url', 'url': 'httpx'}})

if __name__ == "__main__":
    unittest.main()
