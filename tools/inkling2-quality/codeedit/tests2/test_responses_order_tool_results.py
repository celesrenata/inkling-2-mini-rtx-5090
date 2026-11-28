# Authored for inkling2-quality (MIT, same license as this repository). Golden-output tests for the function copied into target.py:
# the expected values were recorded by running the unmodified function from basalt/serve/api/responses.py.
import math
import re
import unittest
from types import SimpleNamespace as NS
from target import _order_tool_results

class T(unittest.TestCase):
    def test_01(self):
        self.assertEqual((lambda m: (_order_tool_results(m), m)[1])([{"role": "user"}, {"role": "assistant", "tool_calls": [{"_call_id": "a"}, {"_call_id": "b"}]}, {"role": "tool", "_call_id": "b"}, {"role": "tool", "_call_id": "a"}]), [{'role': 'user'}, {'role': 'assistant', 'tool_calls': [{}, {}]}, {'role': 'tool'}, {'role': 'tool'}])
    def test_02(self):
        self.assertEqual((lambda m: (_order_tool_results(m), m)[1])([{"role": "user", "content": "x"}]), [{'role': 'user', 'content': 'x'}])
    def test_03(self):
        self.assertEqual((lambda m: (_order_tool_results(m), m)[1])([{"role": "tool", "_call_id": "x", "n": 1}, {"role": "tool", "_call_id": "y", "n": 2}]), [{'role': 'tool', 'n': 1}, {'role': 'tool', 'n': 2}])
    def test_04(self):
        self.assertEqual((lambda m: (_order_tool_results(m), m)[1])([{"role": "assistant", "tool_calls": [{"_call_id": "a"}, {"_call_id": "b"}, {"_call_id": "c"}]}, {"role": "tool", "_call_id": "c", "n": 1}, {"role": "tool", "_call_id": "zzz", "n": 2}, {"role": "tool", "_call_id": "a", "n": 3}, {"role": "tool", "n": 4}, {"role": "tool", "_call_id": 7, "n": 5}]), [{'role': 'assistant', 'tool_calls': [{}, {}, {}]}, {'role': 'tool', 'n': 3}, {'role': 'tool', 'n': 1}, {'role': 'tool', 'n': 2}, {'role': 'tool', 'n': 4}, {'role': 'tool', 'n': 5}])
    def test_05(self):
        self.assertEqual((lambda m: (_order_tool_results(m), m)[1])([{"role": "assistant", "tool_calls": [{"_call_id": "a"}, {"_call_id": "b"}]}, {"role": "tool", "_call_id": "b", "n": 1}, {"role": "tool", "_call_id": "a", "n": 2}, {"role": "user"}, {"role": "assistant", "tool_calls": [{"_call_id": "p"}, {"_call_id": "q"}]}, {"role": "tool", "_call_id": "q", "n": 3}, {"role": "tool", "_call_id": "p", "n": 4}]), [{'role': 'assistant', 'tool_calls': [{}, {}]}, {'role': 'tool', 'n': 2}, {'role': 'tool', 'n': 1}, {'role': 'user'}, {'role': 'assistant', 'tool_calls': [{}, {}]}, {'role': 'tool', 'n': 4}, {'role': 'tool', 'n': 3}])
    def test_06(self):
        self.assertEqual((lambda m: (_order_tool_results(m), m)[1])([]), [])
    def test_07(self):
        self.assertEqual((lambda m: (_order_tool_results(m), m)[1])([{"role": "assistant", "tool_calls": [{"_call_id": ""}, {"_call_id": "b"}]}, {"role": "tool", "_call_id": "b", "n": 1}, {"role": "tool", "_call_id": "", "n": 2}]), [{'role': 'assistant', 'tool_calls': [{}, {}]}, {'role': 'tool', 'n': 1}, {'role': 'tool', 'n': 2}])

if __name__ == "__main__":
    unittest.main()
