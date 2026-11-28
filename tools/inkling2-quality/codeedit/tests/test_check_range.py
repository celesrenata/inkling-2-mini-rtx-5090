# Authored for inkling2-quality (MIT, same license as this repository). Tests for the function copied into target.py.
import unittest
from target import check_range


class T(unittest.TestCase):
    def test_ok(self):
        self.assertIsNone(check_range(206, "bytes 0-99/1000", 0, 99))
        self.assertIsNone(check_range(206, "  bytes 5-9/10 ", 5, 9))
        self.assertIsNone(check_range(206, "bytes 100-199/*", 100, 199))

    def test_status(self):
        for st in (200, 416, 404, 205, 207):
            with self.assertRaises(IOError):
                check_range(st, "bytes 0-99/1000", 0, 99)

    def test_content_range(self):
        for cr in (None, "", "bytes 0-98/1000", "bytes 1-99/1000", "bytes 0-99", "items 0-99/1000", "0-99/1000"):
            with self.assertRaises(IOError, msg=repr(cr)):
                check_range(206, cr, 0, 99)

    def test_start_end_are_used(self):
        with self.assertRaises(IOError):
            check_range(206, "bytes 0-99/1000", 99, 0)
        with self.assertRaises(IOError):
            check_range(206, "bytes 10-99/1000", 1, 99)
        with self.assertRaises(IOError):
            check_range(206, "bytes 0-99/1000", 0, 9)

    def test_message_mentions_status(self):
        with self.assertRaises(IOError) as cm:
            check_range(200, "bytes 0-1/2", 0, 1)
        self.assertIn("200", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
