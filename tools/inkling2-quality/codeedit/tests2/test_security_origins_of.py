# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/security.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import origins_of

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(origins_of(None, "k", False), [])
    def test_02(self):
        self.assertEqual(origins_of("", "k", False), [])
    def test_03(self):
        self.assertEqual(origins_of([], "k", False), [])
    def test_04(self):
        self.assertEqual(origins_of("http://a.com", "k", False), ['http://a.com'])
    def test_05(self):
        self.assertEqual(origins_of(["http://a.com/", "https://b:8080"], "k", False), ['http://a.com', 'https://b:8080'])
    def test_06(self):
        self.assertEqual(origins_of(" http://a ", "k", False), ['http://a'])
    def test_07(self):
        self.assertEqual(origins_of("*", "k", True), ['*'])
    def test_08(self):
        with self.assertRaises(SystemExit) as cm:
            origins_of("*", "k", False)
        self.assertEqual(str(cm.exception), "[server] error: k: '*' is not an origin like https://chat.example.com (no wildcards)")
    def test_09(self):
        with self.assertRaises(SystemExit) as cm:
            origins_of("ftp://x", "k", True)
        self.assertEqual(str(cm.exception), "[server] error: k: 'ftp://x' is not an origin like https://chat.example.com")
    def test_10(self):
        with self.assertRaises(SystemExit) as cm:
            origins_of("http://", "k", False)
        self.assertEqual(str(cm.exception), "[server] error: k: 'http:' is not an origin like https://chat.example.com (no wildcards)")
    def test_11(self):
        with self.assertRaises(SystemExit) as cm:
            origins_of("http://a/b", "k", False)
        self.assertEqual(str(cm.exception), "[server] error: k: 'http://a/b' is not an origin like https://chat.example.com (no wildcards)")
    def test_12(self):
        with self.assertRaises(SystemExit) as cm:
            origins_of("http://*.a", "k", False)
        self.assertEqual(str(cm.exception), "[server] error: k: 'http://*.a' is not an origin like https://chat.example.com (no wildcards)")
    def test_13(self):
        with self.assertRaises(SystemExit) as cm:
            origins_of("a.com", "k", False)
        self.assertEqual(str(cm.exception), "[server] error: k: 'a.com' is not an origin like https://chat.example.com (no wildcards)")
    def test_14(self):
        with self.assertRaises(SystemExit) as cm:
            origins_of(5, "k", False)
        self.assertEqual(str(cm.exception), '[server] error: k: expected an origin or a list of origins')
    def test_15(self):
        with self.assertRaises(SystemExit) as cm:
            origins_of([1], "k", False)
        self.assertEqual(str(cm.exception), '[server] error: k: expected an origin or a list of origins')
    def test_16(self):
        with self.assertRaises(SystemExit) as cm:
            origins_of("http://a\x01b", "k", False)
        self.assertEqual(str(cm.exception), "[server] error: k: 'http://a\\x01b' is not an origin like https://chat.example.com (no wildcards)")
    def test_17(self):
        with self.assertRaises(SystemExit) as cm:
            origins_of("http://a\x7fb", "k", False)
        self.assertEqual(str(cm.exception), "[server] error: k: 'http://a\\x7fb' is not an origin like https://chat.example.com (no wildcards)")
    def test_18(self):
        self.assertEqual(origins_of("HTTP://A.COM", "k", False), ['HTTP://A.COM'])
    def test_19(self):
        self.assertEqual(origins_of("https://a.com", "k", True), ['https://a.com'])
    def test_20(self):
        self.assertEqual(origins_of(["*", "http://a"], "k", True), ['*', 'http://a'])
    def test_21(self):
        with self.assertRaises(SystemExit) as cm:
            origins_of(("http://a",), "k", False)
        self.assertEqual(str(cm.exception), '[server] error: k: expected an origin or a list of origins')
    def test_22(self):
        self.assertEqual(origins_of("http://a:99", "key", False), ['http://a:99'])
    def test_23(self):
        with self.assertRaises(SystemExit) as cm:
            origins_of("http:/a", "k", True)
        self.assertEqual(str(cm.exception), "[server] error: k: 'http:/a' is not an origin like https://chat.example.com")
    def test_24(self):
        with self.assertRaises(SystemExit) as cm:
            origins_of("https:///", "k", True)
        self.assertEqual(str(cm.exception), "[server] error: k: 'https:' is not an origin like https://chat.example.com")
    def test_25(self):
        with self.assertRaises(SystemExit) as cm:
            origins_of("http://a\x1fb", "k", False)
        self.assertEqual(str(cm.exception), "[server] error: k: 'http://a\\x1fb' is not an origin like https://chat.example.com (no wildcards)")
    def test_26(self):
        with self.assertRaises(SystemExit) as cm:
            origins_of(["http://a", "bad"], "k2", True)
        self.assertEqual(str(cm.exception), "[server] error: k2: 'bad' is not an origin like https://chat.example.com")

if __name__ == "__main__":
    unittest.main()
