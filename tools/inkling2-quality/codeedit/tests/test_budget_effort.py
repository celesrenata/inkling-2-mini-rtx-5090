# Authored for inkling2-quality (MIT, same license as this repository). Tests for the function copied into target.py.
import unittest
from target import budget_effort


def level(x):
    return budget_effort(x)["reasoning_effort"]


class T(unittest.TestCase):
    def test_low_boundary(self):
        self.assertEqual(level(0), "low")
        self.assertEqual(level(1), "low")
        self.assertEqual(level(2047), "low")
        self.assertEqual(level(2048), "low")
        self.assertEqual(level(-5), "low")

    def test_medium_boundary(self):
        self.assertEqual(level(2049), "medium")
        self.assertEqual(level(4096), "medium")
        self.assertEqual(level(8191), "medium")
        self.assertEqual(level(8192), "medium")

    def test_high(self):
        self.assertEqual(level(8193), "high")
        self.assertEqual(level(100000), "high")

    def test_strings_and_floats(self):
        self.assertEqual(level("4096"), "medium")
        self.assertEqual(level("9000"), "high")
        self.assertEqual(level(2048.9), "low")

    def test_invalid(self):
        self.assertEqual(budget_effort(None), {})
        self.assertEqual(budget_effort("x"), {})
        self.assertEqual(budget_effort("1e3"), {})
        self.assertEqual(budget_effort([]), {})

    def test_shape(self):
        self.assertEqual(budget_effort(10), {"reasoning_effort": "low"})


if __name__ == "__main__":
    unittest.main()
