# Authored for inkling2-quality (MIT, same license as this repository). Tests for the function copied into target.py.
import unittest
from target import url_host


class T(unittest.TestCase):
    def test_wildcards_map_to_loopback(self):
        for h in ("0.0.0.0", "", "::"):
            self.assertEqual(url_host(h), "127.0.0.1")

    def test_plain_hosts(self):
        self.assertEqual(url_host("localhost"), "localhost")
        self.assertEqual(url_host("10.0.0.5"), "10.0.0.5")
        self.assertEqual(url_host("example.com"), "example.com")
        self.assertEqual(url_host("127.0.0.1"), "127.0.0.1")

    def test_ipv6_is_bracketed_once(self):
        self.assertEqual(url_host("::1"), "[::1]")
        self.assertEqual(url_host("fe80::1"), "[fe80::1]")
        self.assertEqual(url_host("[::1]"), "[::1]")
        self.assertEqual(url_host("[fe80::1]"), "[fe80::1]")

    def test_half_bracketed_is_wrapped(self):
        self.assertEqual(url_host("[::1"), "[[::1]")
        self.assertEqual(url_host("::1]"), "[::1]]")


if __name__ == "__main__":
    unittest.main()
