# Authored for inkling2-quality (MIT, same license as this repository). Tests for the function copied into target.py.
import unittest
from target import _checked_max_tokens as f


class T(unittest.TestCase):
    def test_absent(self):
        self.assertEqual(f({}), 0)
        self.assertEqual(f({"max_tokens": 5}), 0)  # no keys asked for
        self.assertEqual(f({}, "max_tokens"), 0)
        self.assertEqual(f({"max_tokens": None}, "max_tokens"), 0)

    def test_values(self):
        self.assertEqual(f({"max_tokens": 5}, "max_tokens"), 5)
        self.assertEqual(f({"max_tokens": 0}, "max_tokens"), 0)
        self.assertEqual(f({"max_tokens": -1}, "max_tokens"), -1)
        self.assertEqual(f({"max_tokens": 1}, "max_tokens"), 1)

    def test_invalid(self):
        for v in (-2, -100, True, False, "5", 5.0, [], {}):
            with self.assertRaises(ValueError, msg=repr(v)):
                f({"max_tokens": v}, "max_tokens")

    def test_error_names_key(self):
        with self.assertRaises(ValueError) as cm:
            f({"max_tokens": "x"}, "max_tokens")
        self.assertIn("max_tokens", str(cm.exception))

    def test_first_nonzero_key_wins(self):
        keys = ("max_completion_tokens", "max_tokens")
        self.assertEqual(f({"max_completion_tokens": 7, "max_tokens": 9}, *keys), 7)
        self.assertEqual(f({"max_completion_tokens": None, "max_tokens": 9}, *keys), 9)
        self.assertEqual(f({"max_completion_tokens": 0, "max_tokens": 9}, *keys), 9)
        self.assertEqual(f({"max_completion_tokens": 7, "max_tokens": 9}, *reversed(keys)), 9)
        self.assertEqual(f({"max_tokens": 9}, *keys), 9)

    def test_all_keys_validated(self):
        keys = ("max_completion_tokens", "max_tokens")
        with self.assertRaises(ValueError):
            f({"max_completion_tokens": 7, "max_tokens": -9}, *keys)


if __name__ == "__main__":
    unittest.main()
