# Authored for inkling2-quality (MIT, same license as this repository). Tests for the function copied into target.py.
import unittest
from target import lcs


class T(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(lcs("", ""), 0)
        self.assertEqual(lcs("abc", ""), 0)
        self.assertEqual(lcs("", "abc"), 0)

    def test_equal_and_disjoint(self):
        self.assertEqual(lcs("abc", "abc"), 3)
        self.assertEqual(lcs("abc", "def"), 0)
        self.assertEqual(lcs("a", "a"), 1)

    def test_subsequence(self):
        self.assertEqual(lcs("abcde", "ace"), 3)
        self.assertEqual(lcs("ace", "abcde"), 3)
        self.assertEqual(lcs("AGGTAB", "GXTXAYB"), 4)
        self.assertEqual(lcs("abcbdab", "bdcaba"), 4)

    def test_order_matters(self):
        self.assertEqual(lcs("ab", "ba"), 1)
        self.assertEqual(lcs("abc", "cba"), 1)

    def test_unicode_and_repeats(self):
        self.assertEqual(lcs("日本語", "日語"), 2)
        self.assertEqual(lcs("aaaa", "aa"), 2)
        self.assertEqual(lcs("aab", "azb"), 2)


if __name__ == "__main__":
    unittest.main()
