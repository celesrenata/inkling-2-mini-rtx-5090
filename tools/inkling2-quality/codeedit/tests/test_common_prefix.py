# Authored for inkling2-quality (MIT, same license as this repository). Tests for the function copied into target.py.
import unittest
from target import _common_prefix


class T(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(_common_prefix(["flower", "flow", "flight"]), "fl")
        self.assertEqual(_common_prefix(["abc", "abd"]), "ab")

    def test_single_and_same(self):
        self.assertEqual(_common_prefix(["abc"]), "abc")
        self.assertEqual(_common_prefix(["same", "same", "same"]), "same")

    def test_none_common(self):
        self.assertEqual(_common_prefix(["a", "b"]), "")
        self.assertEqual(_common_prefix(["", "abc"]), "")
        self.assertEqual(_common_prefix(["abc", "", "abc"]), "")

    def test_shorter_word_wins(self):
        self.assertEqual(_common_prefix(["prefix", "pre", "prefixes"]), "pre")
        self.assertEqual(_common_prefix(["ab", "abc"]), "ab")
        self.assertEqual(_common_prefix(["abc", "ab"]), "ab")

    def test_later_words_count(self):
        self.assertEqual(_common_prefix(["abcd", "abcx", "abyy", "abzz"]), "ab")
        self.assertEqual(_common_prefix(["abc", "abc", "xbc"]), "")


if __name__ == "__main__":
    unittest.main()
