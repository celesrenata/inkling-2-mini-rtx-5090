"""Self tests for the power simulator and the full-builder regression fixture (group power). CPU only."""
from __future__ import annotations
import json
import math
import os
import random
import unittest
from .. import power, profiles
from ..tokens import TokenCounter
from . import REGISTRY

HERE = os.path.dirname(os.path.abspath(__file__))


def _design(n: int, test: str = "crossfile") -> dict:
    return {"k": 8, "scales": {}, "items": {test: {32768: n}}}


def _pool(d: float, test: str = "crossfile", size: int = 1000) -> dict:
    """Records of one item each; a fraction d is a worse event (the sign is randomised by the simulator)."""
    k = int(round(d * size))
    recs = [(1, 1, 0, False, False)] * k + [(1, 0, 0, False, False)] * (size - k)
    return {(test, 32768): recs}


class FixtureTests(unittest.TestCase):
    def test_full_builders_unchanged(self):
        with open(os.path.join(HERE, "fixtures_full_hashes.json")) as f:
            want = json.load(f)
        counter = TokenCounter.approximate("selftest")
        self.assertEqual(sorted(want), ["codeedit", "contradiction", "crossfile", "needle", "toolcall"])
        for t, hashes in want.items():
            got = {c.case_id: c.prompt_hash for c in REGISTRY[t].build(32 * 1024, 1234, 2, counter)}
            self.assertEqual(got, hashes, t)


class PowerTests(unittest.TestCase):
    def test_matches_analytic_value(self):
        # 400 prompts, 10% discordant, true effect 0: SE = sqrt(0.1/400); pass when delta >= -5pp + 1.645 SE
        d, n = 0.10, 400
        se = (d / n) ** 0.5
        z = (-0.05 + power.Z95 * se) / se
        want = 0.5 * (1.0 + math.erf(-z / 2 ** 0.5))
        got = power.power_analytic(_design(n), _pool(d), "A", sims=1500)["G1"]
        self.assertLess(abs(got - want), 0.07, (got, want))

    def test_power_rises_with_clusters(self):
        lo = power.power_analytic(_design(60), _pool(0.2), "A", sims=600)["G1"]
        hi = power.power_analytic(_design(500), _pool(0.2), "A", sims=600)["G1"]
        self.assertLess(lo, hi)

    def test_true_effect_zero_is_symmetric(self):
        rnd = random.Random(5)
        net = tot = 0
        for _ in range(4000):
            m, w, b, ta, tb = power.draw((1, 3, 0, False, False), "crossfile", 8, "A", rnd, None)
            self.assertEqual(w + b, 3)
            net += b - w
            tot += w + b
        self.assertLess(abs(net) / tot, 0.04)
        ta_count = sum(power.draw((1, 0, 1, True, False), "crossfile", 8, "A", rnd, None)[3] for _ in range(4000))
        self.assertTrue(1700 < ta_count < 2300)

    def test_scenario_b_removes_truncation_events(self):
        rnd = random.Random(6)
        for _ in range(50):
            self.assertEqual(power.draw((8, 8, 0, True, False), "needle", 3, "B", rnd, None), (3, 0, 0, False, False))
        w = [power.draw((8, 8, 0, True, False), "needle", 3, "A", rnd, None) for _ in range(50)]
        self.assertTrue(all(x[0] == 3 and x[1] + x[2] == 3 for x in w))

    def test_bound_and_cost(self):
        delta, lo, hi = power.bound([(1, 0.0)] * 50 + [(1, 1.0)] * 50)
        self.assertAlmostEqual(delta, 50.0)
        self.assertLess(lo, delta)
        self.assertGreater(hi, delta)
        d = power.make_design({t: 1.0 for t in power.TESTS}, 3)
        c = power.cost_seconds(d, {"x": {"needle": 1000.0}}, {"needle": 0.1}, True)["x"]
        self.assertGreater(c["worst_case_truncation_addon"], 0)

    def test_real_table_needle_legacy_row(self):
        if not os.path.isdir(os.path.join(power.RESULTS, "2026-11-27-quality-full", "fp8")):
            self.skipTest("results not present")
        data = power.load_records()
        rows = [r for r in data["recs"]["legacy"] if r[0] == "needle"]
        self.assertEqual((sum(r[3] for r in rows), sum(r[4] for r in rows)), (17, 16))


CLASSES = [FixtureTests, PowerTests]
