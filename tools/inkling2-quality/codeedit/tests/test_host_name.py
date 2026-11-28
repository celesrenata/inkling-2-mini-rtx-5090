# Authored for inkling2-quality (MIT, same license as this repository). Tests for the function copied into target.py.
import unittest
from target import host_name


class T(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(host_name("Example.COM"), "example.com")
        self.assertEqual(host_name("  Host.NAME  "), "host.name")
        self.assertEqual(host_name("a_b-c.d"), "a_b-c.d")
        self.assertEqual(host_name("example.com."), "example.com")

    def test_port(self):
        self.assertEqual(host_name("example.com:8080"), "example.com")
        self.assertEqual(host_name("example.com:abc"), "")
        self.assertEqual(host_name("example.com:"), "")

    def test_bracketed_ipv6(self):
        self.assertEqual(host_name("[::1]:8095"), "::1")
        self.assertEqual(host_name("[::1]"), "::1")
        self.assertEqual(host_name("[FE80::1]"), "fe80::1")
        self.assertEqual(host_name("[::1"), "")
        self.assertEqual(host_name("[::1]x"), "")
        self.assertEqual(host_name("[::1]:80x"), "")
        self.assertEqual(host_name("[::1]:"), "")

    def test_bare_ipv6(self):
        self.assertEqual(host_name("::1"), "::1")
        self.assertEqual(host_name("a:b:c"), "a:b:c")

    def test_empty_and_bad(self):
        self.assertEqual(host_name(None), "")
        self.assertEqual(host_name(""), "")
        self.assertEqual(host_name("   "), "")
        self.assertEqual(host_name("bad host"), "")
        self.assertEqual(host_name("a/b"), "")
        self.assertEqual(host_name("."), "")


if __name__ == "__main__":
    unittest.main()
