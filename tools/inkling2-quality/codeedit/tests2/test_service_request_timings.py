# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/service.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import request_timings

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual(request_timings(10, 5, {}), None)
    def test_02(self):
        self.assertEqual(request_timings(10, 5, {"prompt_ms": None}), None)
    def test_03(self):
        self.assertEqual(request_timings(110, 40, {"prompt_ms": 100.0, "decode_ms": 500.0, "generated": 50, "reused": 10}), {'cache_n': 10, 'prompt_n': 100, 'prompt_ms': 100.0, 'prompt_per_token_ms': 1.0, 'prompt_per_second': 1000.0, 'predicted_n': 40, 'predicted_ms': 500.0, 'predicted_per_token_ms': 10.0, 'predicted_per_second': 100.0})
    def test_04(self):
        self.assertEqual(request_timings(10, 5, {"prompt_ms": 20.0, "decode_ms": 100.0, "reused": 10}), {'cache_n': 10, 'prompt_n': 0, 'prompt_ms': 20.0, 'prompt_per_token_ms': None, 'prompt_per_second': None, 'predicted_n': 5, 'predicted_ms': 100.0, 'predicted_per_token_ms': 20.0, 'predicted_per_second': 50.0})
    def test_05(self):
        self.assertEqual(request_timings(10, 5, {"prompt_ms": 0, "decode_ms": 100.0}), {'cache_n': 0, 'prompt_n': 10, 'prompt_ms': 0.0, 'prompt_per_token_ms': 0.0, 'prompt_per_second': None, 'predicted_n': 5, 'predicted_ms': 100.0, 'predicted_per_token_ms': 20.0, 'predicted_per_second': 50.0})
    def test_06(self):
        self.assertEqual(request_timings(10, 5, {"prompt_ms": 20.0}), {'cache_n': 0, 'prompt_n': 10, 'prompt_ms': 20.0, 'prompt_per_token_ms': 2.0, 'prompt_per_second': 500.0, 'predicted_n': 5, 'predicted_ms': 0.0, 'predicted_per_token_ms': 0.0, 'predicted_per_second': None})
    def test_07(self):
        self.assertEqual(request_timings(10, 5, {"prompt_ms": 20.0, "decode_ms": 100.0, "generated": 0}), {'cache_n': 0, 'prompt_n': 10, 'prompt_ms': 20.0, 'prompt_per_token_ms': 2.0, 'prompt_per_second': 500.0, 'predicted_n': 5, 'predicted_ms': 100.0, 'predicted_per_token_ms': 20.0, 'predicted_per_second': 50.0})
    def test_08(self):
        self.assertEqual(request_timings(10, 5, {"prompt_ms": 20.0, "decode_ms": 100.0, "drafts_offered": 8, "drafts_accepted": 5}), {'cache_n': 0, 'prompt_n': 10, 'prompt_ms': 20.0, 'prompt_per_token_ms': 2.0, 'prompt_per_second': 500.0, 'predicted_n': 5, 'predicted_ms': 100.0, 'predicted_per_token_ms': 20.0, 'predicted_per_second': 50.0, 'draft_n': 8, 'draft_n_accepted': 5})
    def test_09(self):
        self.assertEqual(request_timings(10, 5, {"prompt_ms": 20.0, "decode_ms": 100.0, "drafts_offered": 0, "drafts_accepted": 0}), {'cache_n': 0, 'prompt_n': 10, 'prompt_ms': 20.0, 'prompt_per_token_ms': 2.0, 'prompt_per_second': 500.0, 'predicted_n': 5, 'predicted_ms': 100.0, 'predicted_per_token_ms': 20.0, 'predicted_per_second': 50.0, 'draft_n': 0, 'draft_n_accepted': 0})
    def test_10(self):
        self.assertEqual(request_timings(3, 5, {"prompt_ms": 33.333, "decode_ms": 77.77, "reused": 9}), {'cache_n': 9, 'prompt_n': 0, 'prompt_ms': 33.3, 'prompt_per_token_ms': None, 'prompt_per_second': None, 'predicted_n': 5, 'predicted_ms': 77.8, 'predicted_per_token_ms': 15.554, 'predicted_per_second': 64.3})
    def test_11(self):
        self.assertEqual(request_timings(1000, 200, {"prompt_ms": 1234.56, "decode_ms": 2345.67, "generated": 190, "reused": 100}), {'cache_n': 100, 'prompt_n': 900, 'prompt_ms': 1234.6, 'prompt_per_token_ms': 1.372, 'prompt_per_second': 729.0, 'predicted_n': 200, 'predicted_ms': 2345.7, 'predicted_per_token_ms': 12.346, 'predicted_per_second': 81.0})
    def test_12(self):
        self.assertEqual(request_timings(10, 0, {"prompt_ms": 5.0, "decode_ms": 0.0}), {'cache_n': 0, 'prompt_n': 10, 'prompt_ms': 5.0, 'prompt_per_token_ms': 0.5, 'prompt_per_second': 2000.0, 'predicted_n': 0, 'predicted_ms': 0.0, 'predicted_per_token_ms': None, 'predicted_per_second': None})
    def test_13(self):
        self.assertEqual(request_timings(10, 5, {"prompt_ms": 1.0, "decode_ms": None, "generated": None}), {'cache_n': 0, 'prompt_n': 10, 'prompt_ms': 1.0, 'prompt_per_token_ms': 0.1, 'prompt_per_second': 10000.0, 'predicted_n': 5, 'predicted_ms': 0.0, 'predicted_per_token_ms': 0.0, 'predicted_per_second': None})

if __name__ == "__main__":
    unittest.main()
