# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/tools/tokenizer.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import bytes_to_unicode

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(len(bytes_to_unicode()), 256)
    def test_02(self):
        self.assertEqual([bytes_to_unicode()[i] for i in (0, 1, 31, 32, 33, 126, 127, 160, 161, 172, 173, 174, 255)], ['Ā', 'ā', 'ğ', 'Ġ', '!', '~', 'ġ', 'ł', '¡', '¬', 'Ń', '®', 'ÿ'])
    def test_03(self):
        self.assertEqual(''.join(bytes_to_unicode()[i] for i in range(0, 40)), 'ĀāĂăĄąĆćĈĉĊċČčĎďĐđĒēĔĕĖėĘęĚěĜĝĞğĠ!"#$%&\'')
    def test_04(self):
        self.assertEqual(ord(bytes_to_unicode()[127]), 289)
    def test_05(self):
        self.assertEqual(ord(bytes_to_unicode()[173]), 323)
    def test_06(self):
        self.assertEqual(ord(bytes_to_unicode()[32]), 288)
    def test_07(self):
        self.assertEqual(ord(bytes_to_unicode()[160]), 322)
    def test_08(self):
        self.assertEqual(ord(bytes_to_unicode()[0]), 256)
    def test_09(self):
        self.assertEqual(ord(bytes_to_unicode()[255]), 255)
    def test_10(self):
        self.assertEqual(sorted(ord(c) for c in bytes_to_unicode().values())[-1], 323)
    def test_11(self):
        self.assertEqual(len(set(bytes_to_unicode().values())), 256)

if __name__ == "__main__":
    unittest.main()
