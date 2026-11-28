# Authored for inkling2-quality (MIT, same license as this repository). Tests for the function copied into target.py.
import unittest
import random

from target import looping


def noise(n, seed):
    r = random.Random(seed)
    return "".join(r.choice("abcdefghijklmnopqrstuvwxyz0123456789 ") for _ in range(n))


class T(unittest.TestCase):
    def test_short_text_is_not_a_loop(self):
        self.assertFalse(looping("abcdefgh" * 100))  # 800 chars < 1000
        self.assertFalse(looping("x" * 999))

    def test_length_boundary(self):
        self.assertTrue(looping("x" * 1000))

    def test_loop_detected(self):
        self.assertTrue(looping("abcdefgh" * 200))
        self.assertTrue(looping(noise(300, 1) + noise(120, 2) * 12))

    def test_noise_is_not_a_loop(self):
        self.assertFalse(looping(noise(3000, 3)))
        self.assertFalse(looping(noise(1200, 4)))

    def test_needs_three_repeats(self):
        self.assertFalse(looping(noise(500, 5) * 2))
        self.assertTrue(looping(noise(300, 5) * 4))

    def test_fraction_of_tail(self):
        half = noise(500, 6) + noise(100, 7) * 5  # loop covers 500 of 1000 chars
        self.assertFalse(looping(half))
        mostly = noise(300, 6) + noise(100, 7) * 7  # 700 of 1000 chars
        self.assertTrue(looping(mostly))

    def test_tail_argument_and_default(self):
        text = noise(2000, 8) + noise(100, 9) * 20  # 2000 loop chars at the end
        self.assertTrue(looping(text, tail=2000))
        self.assertTrue(looping(text, tail=1000))
        wide = noise(2000, 8) + noise(100, 9) * 20 + ""  # 4000 chars: loop is half of the default tail
        self.assertFalse(looping(wide))
        self.assertFalse(looping(wide, tail=4000))


if __name__ == "__main__":
    unittest.main()
