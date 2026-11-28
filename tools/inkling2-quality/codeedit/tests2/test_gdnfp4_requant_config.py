# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from qwen/scripts/export_gdnfp4.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import requant_config

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual((lambda q: (requant_config(q, ["a"]), q)[1])({"quantized_layers": {"a": {"quant_algo": "FP8"}, "b": {"quant_algo": "FP8"}}}), {'quantized_layers': {'a': {'quant_algo': 'NVFP4', 'group_size': 16}, 'b': {'quant_algo': 'FP8'}}})
    def test_02(self):
        self.assertEqual((lambda q: (requant_config(q, ["b", "a"]), q)[1])({"quantized_layers": {"a": {"quant_algo": "FP8"}, "b": {"quant_algo": "FP8"}}, "config_groups": {"g8": {"weights": {"num_bits": 8}, "targets": ["a", "b", "c"]}, "g4": {"weights": {"num_bits": 4}, "targets": ["z"]}}}), {'quantized_layers': {'a': {'quant_algo': 'NVFP4', 'group_size': 16}, 'b': {'quant_algo': 'NVFP4', 'group_size': 16}}, 'config_groups': {'g8': {'weights': {'num_bits': 8}, 'targets': ['c']}, 'g4': {'weights': {'num_bits': 4}, 'targets': ['a', 'b', 'z']}}})
    def test_03(self):
        with self.assertRaises(AssertionError) as cm:
            (lambda q: (requant_config(q, ["a"]), q)[1])({"quantized_layers": {"a": {"quant_algo": "NVFP4"}}})
        self.assertEqual(str(cm.exception), 'a')
    def test_04(self):
        self.assertEqual((lambda q: (requant_config(q, []), q)[1])({"quantized_layers": {"a": {"quant_algo": "FP8"}}}), {'quantized_layers': {'a': {'quant_algo': 'FP8'}}})
    def test_05(self):
        self.assertEqual((lambda q: (requant_config(q, ["c"]), q)[1])({"quantized_layers": {"c": {"quant_algo": "FP8"}}, "config_groups": {"x": {"weights": {"num_bits": 4}, "targets": ["m"]}, "y": {"weights": {"num_bits": 8}, "targets": ["c"]}}}), {'quantized_layers': {'c': {'quant_algo': 'NVFP4', 'group_size': 16}}, 'config_groups': {'x': {'weights': {'num_bits': 4}, 'targets': ['c', 'm']}, 'y': {'weights': {'num_bits': 8}, 'targets': []}}})
    def test_06(self):
        self.assertEqual((lambda q: (requant_config(q, ["q2", "q1"]), q)[1])({"quantized_layers": {"q1": {"quant_algo": "FP8"}, "q2": {"quant_algo": "FP8"}}, "config_groups": {"x": {"weights": {"num_bits": 8}, "targets": ["q1", "q2", "q3"]}, "y": {"weights": {"num_bits": 4}, "targets": ["q0", "q9"]}}}), {'quantized_layers': {'q1': {'quant_algo': 'NVFP4', 'group_size': 16}, 'q2': {'quant_algo': 'NVFP4', 'group_size': 16}}, 'config_groups': {'x': {'weights': {'num_bits': 8}, 'targets': ['q3']}, 'y': {'weights': {'num_bits': 4}, 'targets': ['q0', 'q1', 'q2', 'q9']}}})
    def test_07(self):
        with self.assertRaises(KeyError) as cm:
            (lambda q: (requant_config(q, ["a", "zz"]), q)[1])({"quantized_layers": {"a": {"quant_algo": "FP8"}}})
        self.assertEqual(str(cm.exception), "'zz'")
    def test_08(self):
        self.assertEqual((lambda q: (requant_config(q, ["a"]), q)[1])({"quantized_layers": {"a": {"quant_algo": "FP8", "extra": 1}}}), {'quantized_layers': {'a': {'quant_algo': 'NVFP4', 'group_size': 16}}})

if __name__ == "__main__":
    unittest.main()
