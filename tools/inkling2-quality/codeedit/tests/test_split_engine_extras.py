# Authored for inkling2-quality (MIT, same license as this repository). Tests for the function copied into target.py.
import unittest
from target import split_engine_extras


class T(unittest.TestCase):
    def test_empty_and_plain(self):
        self.assertEqual(split_engine_extras([]), [])
        self.assertEqual(split_engine_extras(["--a", "1"]), ["--a", "1"])
        self.assertEqual(split_engine_extras(["--a", "x=y"]), ["--a", "x=y"])

    def test_equals_form_is_split(self):
        self.assertEqual(split_engine_extras(["--k=v"]), ["--k", "v"])
        self.assertEqual(split_engine_extras(["--a", "--b=c", "d"]), ["--a", "--b", "c", "d"])
        self.assertEqual(split_engine_extras(["--k=v=w"]), ["--k", "v=w"])
        self.assertEqual(split_engine_extras(["--k="]), ["--k", ""])

    def test_short_flag_name_is_not_split(self):
        self.assertEqual(split_engine_extras(["--a", "--=b"]), ["--a", "--=b"])

    def test_leading_word_must_be_a_flag(self):
        for bad in (["x"], ["-x"], ["--"], ["x", "--a"], ["1", "2"]):
            with self.assertRaises(ValueError, msg=repr(bad)):
                split_engine_extras(bad)

    def test_error_names_word(self):
        with self.assertRaises(ValueError) as cm:
            split_engine_extras(["oops"])
        self.assertIn("oops", str(cm.exception))

    def test_input_not_modified(self):
        src = ["--k=v", "--z"]
        split_engine_extras(src)
        self.assertEqual(src, ["--k=v", "--z"])


if __name__ == "__main__":
    unittest.main()
