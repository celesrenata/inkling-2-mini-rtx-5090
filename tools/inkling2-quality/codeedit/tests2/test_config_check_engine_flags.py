# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/config.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import check_engine_flags

class T(unittest.TestCase):
    def test_01(self):
        with self.assertRaises(ValueError) as cm:
            check_engine_flags(["--gpu"], None, "w")
        self.assertEqual(str(cm.exception), 'w: gpu is a server setting (--gpu, or "gpu" in a model entry)')
    def test_02(self):
        self.assertEqual(check_engine_flags(["--foo", "1"], {"--foo"}, "w"), None)
    def test_03(self):
        with self.assertRaises(ValueError) as cm:
            check_engine_flags(["--bar"], {"--foo"}, "w")
        self.assertEqual(str(cm.exception), 'w: --bar is not an engine flag')
    def test_04(self):
        self.assertEqual(check_engine_flags(["x"], {"--foo"}, "w"), None)
    def test_05(self):
        with self.assertRaises(ValueError) as cm:
            check_engine_flags(["--gpu-mode"], {"--gpu-mode"}, "w")
        self.assertEqual(str(cm.exception), 'w: gpu-mode is a server setting (--gpu-mode, or "gpu-mode" in a model entry)')
    def test_06(self):
        with self.assertRaises(ValueError) as cm:
            check_engine_flags(["--gpu-share"], None, "where")
        self.assertEqual(str(cm.exception), 'where: gpu-share is a server setting (--gpu-share, or "gpu-share" in a model entry)')
    def test_07(self):
        self.assertEqual(check_engine_flags(["-x"], set(), "w"), None)
    def test_08(self):
        with self.assertRaises(ValueError) as cm:
            check_engine_flags(["--a", "--b"], {"--a"}, "w")
        self.assertEqual(str(cm.exception), 'w: --b is not an engine flag')
    def test_09(self):
        self.assertEqual(check_engine_flags([], set(), "w"), None)
    def test_10(self):
        self.assertEqual(check_engine_flags(["--a", "--b"], None, "w"), None)
    def test_11(self):
        self.assertEqual(check_engine_flags(["--gpu-extra"], None, "w"), None)
    def test_12(self):
        with self.assertRaises(ValueError) as cm:
            check_engine_flags(["--b"], set(), "model m")
        self.assertEqual(str(cm.exception), 'model m: --b is not an engine flag')

if __name__ == "__main__":
    unittest.main()
