# Authored for inkling2-quality (MIT, same license as this repository). Tests for the function copied into target.py.
import unittest
from target import parse_xmap


class T(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(parse_xmap("XMAP 8 012 1,2,3"), (8, [0, 1, 2], [1, 2, 3]))
        self.assertEqual(parse_xmap("XMAP 3 7 5"), (3, [7], [5]))
        self.assertEqual(parse_xmap("XMAP 4 01 10,20 extra words"), (4, [0, 1], [10, 20]))

    def test_not_an_xmap_line(self):
        self.assertIsNone(parse_xmap(""))
        self.assertIsNone(parse_xmap("FOO 8 01 1,2"))
        self.assertIsNone(parse_xmap("xmap 8 01 1,2"))
        self.assertIsNone(parse_xmap("XMAP 8 01"))
        self.assertIsNone(parse_xmap("XMAP 8"))

    def test_bad_numbers(self):
        self.assertIsNone(parse_xmap("XMAP 8 0a 1,2"))
        self.assertIsNone(parse_xmap("XMAP 4 00 1,x"))
        self.assertIsNone(parse_xmap("XMAP 4 00 1,,2"))

    def test_length_mismatch(self):
        self.assertIsNone(parse_xmap("XMAP 8 01 1,2,3"))
        self.assertIsNone(parse_xmap("XMAP 8 012 1,2"))

    def test_types(self):
        total, homes, routed = parse_xmap("XMAP 12 90 4,5")
        self.assertEqual((total, homes, routed), (12, [9, 0], [4, 5]))


if __name__ == "__main__":
    unittest.main()
