"""Self tests for the exact full-vocabulary KLD (iq.kldfull), the matrix runner and the binary score path.
Group `kldfull`. Needs numpy (skipped without it; the Basalt python env has it). Synthetic rows only, no GPU."""
from __future__ import annotations
import argparse
import json
import math
import os
import stat
import sys
import tempfile
import tracemalloc
import unittest
from pathlib import Path
from .. import engine
try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None
from .. import kldfull, kldmatrix
from . import kld
HERE = Path(__file__).resolve().parent
need_np = unittest.skipUnless(np is not None, "numpy not installed")
def norm_rows(x):
    """float32 log-softmax rows as the engine writes them (lg - lse in float32)."""
    x = np.asarray(x, dtype=np.float64)
    return (x - (x.max() + math.log(np.exp(x - x.max()).sum()))).astype(np.float32)
def py_kl(pa, pb):
    """Independent reference: plain Python floats, fsum, from probabilities."""
    return math.fsum(p * math.log(p / q) for p, q in zip(pa, pb) if p > 0)
@need_np
class ExactMathTests(unittest.TestCase):
    def test_hand_values(self):
        pa, pb = [0.5, 0.25, 0.25], [0.25, 0.5, 0.25]
        want = 0.5 * math.log(2) + 0.25 * math.log(0.5)
        got = kldfull.row_exact(kldfull.log_softmax64(np.log(pa)), kldfull.log_softmax64(np.log(pb)))
        self.assertAlmostEqual(got, want, places=14)
        # KL(p || uniform) = log V - H(p)
        p = [0.7, 0.1, 0.1, 0.05, 0.05]
        h = -sum(x * math.log(x) for x in p)
        got = kldfull.row_exact(kldfull.log_softmax64(np.log(p)), kldfull.log_softmax64(np.zeros(5)))
        self.assertAlmostEqual(got, math.log(5) - h, places=14)
        # two outcomes, closed form
        a, b = 0.9, 0.6
        want = a * math.log(a / b) + (1 - a) * math.log((1 - a) / (1 - b))
        got = kldfull.row_exact(kldfull.log_softmax64(np.log([a, 1 - a])), kldfull.log_softmax64(np.log([b, 1 - b])))
        self.assertAlmostEqual(got, want, places=14)
    def test_matches_independent_python_on_random_rows(self):
        r = np.random.default_rng(1)
        for _ in range(30):
            a, b = r.normal(0, 2, 400), r.normal(0, 2, 400)
            la, lb = norm_rows(a), norm_rows(b)
            # the reference works from the same float32 values, normalised in plain Python
            za = [float(x) for x in la]
            zb = [float(x) for x in lb]
            sa, sb = math.fsum(math.exp(x) for x in za), math.fsum(math.exp(x) for x in zb)
            want = py_kl([math.exp(x) / sa for x in za], [math.exp(x) / sb for x in zb])
            got = kldfull.row_metrics(0, 1, la, lb, ("exact",))["exact"]
            self.assertAlmostEqual(got, want, places=12)
    def test_identical_rows_are_exactly_zero(self):
        x = norm_rows(np.random.default_rng(2).normal(0, 3, 5000))
        m = kldfull.row_metrics(0, 3, x, x.copy())
        self.assertEqual((m["exact"], m["coarse"], m["legacy"], m["top1"], m["dnll"]), (0.0, 0.0, 0.0, 1.0, 0.0))
    def test_zero_mass_in_test_gives_infinity_and_zero_in_ref_is_skipped(self):
        with np.errstate(divide="ignore"):
            la, lb = np.log([0.5, 0.5, 0.0]), np.log([0.5, 0.0, 0.5])
        self.assertEqual(kldfull.row_exact(la, lb), math.inf)
        self.assertAlmostEqual(kldfull.row_exact(lb, lb), 0.0, places=15)
        self.assertEqual(kldfull.row_exact(np.array([0.0, -np.inf]), np.array([-1.0, -0.3])), 1.0 * (0.0 - -1.0))
        with self.assertRaises(ValueError):
            kldfull.log_softmax64(np.array([0.0, np.nan]))
    def test_top1_and_dnll(self):
        la = norm_rows([3.0, 1.0, 0.0])
        lb = norm_rows([1.0, 3.0, 0.0])
        m = kldfull.row_metrics(0, 2, la, lb, ("exact",))
        self.assertEqual(m["top1"], 0.0)
        self.assertAlmostEqual(m["dnll"], float(la[2]) - float(lb[2]), places=6)  # nll_b - nll_a
    def test_float64_reduction_on_the_real_vocab_size(self):
        r = np.random.default_rng(3)
        x = r.normal(0, 3, engine.N_VOCAB)
        la, lb = norm_rows(x), norm_rows(x + r.normal(0, 0.05, engine.N_VOCAB))
        got = kldfull.row_exact(kldfull.log_softmax64(la), kldfull.log_softmax64(lb))
        pa = np.exp(la.astype(np.float64)); pa /= pa.sum()
        pb = np.exp(lb.astype(np.float64)); pb /= pb.sum()
        self.assertAlmostEqual(got, float((pa * (np.log(pa) - np.log(pb))).sum()), places=12)
        self.assertGreater(got, 0)
@need_np
class BoundTests(unittest.TestCase):
    def rows(self, seed, v=300):
        r = np.random.default_rng(seed)
        g = r.normal(0, 1, v)
        a = g * r.uniform(1, 4)
        b = g * r.uniform(0.2, 1.5) + r.normal(0, r.uniform(0, 1), v)
        return norm_rows(a), norm_rows(b)
    def test_coarse_is_a_lower_bound_and_nested_sets_are_monotone(self):
        for seed in range(150):
            la, lb = self.rows(seed)
            a, b = kldfull.log_softmax64(la), kldfull.log_softmax64(lb)
            full = kldfull.row_exact(a, b)
            prev = 0.0
            for k in (1, 4, 16, 64, 256):
                c = kldfull.row_coarse(a, b, k)
                self.assertLessEqual(c, full + 1e-12, (seed, k))
                self.assertGreaterEqual(c, -1e-12)
                self.assertGreaterEqual(c, prev - 1e-12, (seed, k))  # finer partition, larger KL
                prev = c
            self.assertAlmostEqual(kldfull.row_coarse(a, b, 300), full, places=12)  # k = V: nothing coarsened
    def test_coarse_bound_holds_for_peaked_reference_with_k256_on_a_big_vocab(self):
        r = np.random.default_rng(4)
        x = r.normal(0, 2.5, 20000)
        la, lb = kldfull.log_softmax64(norm_rows(x)), kldfull.log_softmax64(norm_rows(x + r.normal(0, 0.3, 20000)))
        c, f = kldfull.row_coarse(la, lb, 256), kldfull.row_exact(la, lb)
        self.assertLess(c, f)
        self.assertGreater(c, 0)
    def test_coarse_bound_holds_with_exact_ties_at_the_boundary(self):
        la = kldfull.log_softmax64(np.zeros(1000))
        lb = kldfull.log_softmax64(np.random.default_rng(5).normal(0, 1, 1000))
        self.assertLessEqual(kldfull.row_coarse(la, lb, 256), kldfull.row_exact(la, lb) + 1e-12)
    def test_old_estimator_is_not_a_bound_in_either_direction(self):
        under = over = 0
        worst_under = worst_over = 0.0
        for seed in range(600):
            la, lb = self.rows(seed)
            m = kldfull.row_metrics(0, 1, la, lb, k=8)
            d = m["legacy"] - m["exact"]
            if d > 1e-6:
                over += 1
                worst_over = max(worst_over, d)
            if d < -1e-6:
                under += 1
                worst_under = min(worst_under, d)
            self.assertLessEqual(m["coarse"], m["exact"] + 1e-12)
        self.assertGreater(under, 0)
        self.assertGreater(over, 0)  # legacy above the exact value: not a lower bound
        self.assertLess(worst_under, -0.01)  # legacy below the exact value: not an upper bound
        self.assertGreater(worst_over, 0.01)
    def test_old_estimator_misses_mass_the_test_row_lost(self):
        v = 100
        a = np.full(v, 1e-3); a[7] = 0.5; a /= a.sum()
        b = np.full(v, 0.02); b[7] = 1e-6; b /= b.sum()  # test row all but drops id 7
        m = kldfull.row_metrics(0, 7, np.log(a).astype(np.float32), np.log(b).astype(np.float32), k=4)
        self.assertGreater(m["exact"], 2.0)
        self.assertLess(m["legacy"], 0.5 * m["exact"])
@need_np
class StreamingTests(unittest.TestCase):
    V = 2000
    def make(self, d, name, n, seed, noise=0.0):
        r = np.random.default_rng(seed)
        base = np.random.default_rng(99)
        rows = []
        for i in range(n):
            x = base.normal(0, 2, self.V) + (r.normal(0, noise, self.V) if noise else 0.0)
            rows.append((10 + i, 3 + i, norm_rows(x)))
        p = os.path.join(d, name)
        kldfull.write_rows(p, rows, self.V)
        return p, rows
    def test_roundtrip_offsets_and_row_size(self):
        with tempfile.TemporaryDirectory() as d:
            p, rows = self.make(d, "a.bin", 7, 0)
            self.assertEqual(os.path.getsize(p), 7 * kldfull.row_bytes(self.V))
            self.assertEqual(kldfull.row_bytes(engine.N_VOCAB), 800_244)
            got = [(a, b, c.copy()) for a, b, c in kldfull.read_rows(p, self.V, chunk=3)]
            self.assertEqual([(a, b) for a, b, _ in got], [(a, b) for a, b, _ in rows])
            for (_, _, x), (_, _, y) in zip(got, rows):
                np.testing.assert_array_equal(x, y)
            tail = [(a, b) for a, b, _ in kldfull.read_rows(p, self.V, offset=4 * kldfull.row_bytes(self.V), n_rows=2)]
            self.assertEqual(tail, [(14, 7), (15, 8)])
            with self.assertRaises(ValueError):
                list(kldfull.read_rows(p, self.V + 1))  # wrong n_vocab: not a whole number of rows
            with self.assertRaises(ValueError):
                list(kldfull.read_rows(p, self.V, n_rows=8))
    def test_memory_stays_near_the_chunk_not_the_file(self):
        with tempfile.TemporaryDirectory() as d:
            v = 20000
            r = np.random.default_rng(0)
            for name, seed in (("a.bin", 1), ("b.bin", 2)):
                kldfull.write_rows(os.path.join(d, name), ((i, i, norm_rows(np.random.default_rng(seed + i).normal(0, 2, v))) for i in range(150)), v)
            size = os.path.getsize(os.path.join(d, "a.bin"))  # 12 MB per file
            tracemalloc.start()
            c = kldfull.compare_rows_files(os.path.join(d, "a.bin"), os.path.join(d, "b.bin"), v, n_rows=150, chunk=4)
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            self.assertEqual(len(c["exact"]), 150)
            self.assertLess(peak, size / 5)
    def test_stream_alignment(self):
        with tempfile.TemporaryDirectory() as d:
            ids = [5, 6, 7, 8, 9, 10, 11, 12]
            rows = [(p, ids[p + 1], norm_rows(np.random.default_rng(p).normal(0, 1, 50))) for p in range(3, 7)]
            pa, pb = os.path.join(d, "a"), os.path.join(d, "b")
            kldfull.write_rows(pa, rows, 50)
            kldfull.write_rows(pb, rows, 50)
            c = kldfull.compare_rows_files(pa, pb, 50, ids=ids, first=3)
            self.assertEqual(c["pos"], [3, 4, 5, 6])
            self.assertEqual(set(c["exact"]), {0.0})
            with self.assertRaises(ValueError):
                kldfull.compare_rows_files(pa, pb, 50, ids=ids, first=4)
            bad = list(rows)
            bad[2] = (5, 99, bad[2][2])
            kldfull.write_rows(pb, bad, 50)
            with self.assertRaises(ValueError):
                kldfull.compare_rows_files(pa, pb, 50)  # pos/target differ between the files
            with self.assertRaises(ValueError):
                kldfull.compare_rows_files(pb, pb, 50, ids=ids, first=3)  # target differs from the stream
@need_np
class BootstrapTests(unittest.TestCase):
    def test_constant_and_ratio(self):
        b = kldfull.cluster_bootstrap([[2.0] * 128, [2.0] * 128], reps=200)
        self.assertEqual((b["point"], b["lo"], b["hi"]), (2.0, 2.0, 2.0))
        r = kldfull.cluster_bootstrap([[3.0] * 128, [6.0] * 128], [[2.0] * 128, [4.0] * 128], reps=200)
        self.assertEqual((r["point"], r["lo"], r["hi"]), (1.5, 1.5, 1.5))
        self.assertEqual(r["per_stream"], [1.5, 1.5])
    def test_clustering_widens_the_interval_over_row_resampling(self):
        streams = [[0.0] * 256, [1.0] * 256, [0.5] * 256]
        b = kldfull.cluster_bootstrap(streams, reps=2000)
        self.assertAlmostEqual(b["point"], 0.5)
        self.assertLess(b["lo"], 0.35)
        self.assertGreater(b["hi"], 0.65)
        self.assertEqual(b["per_stream"], [0.0, 1.0, 0.5])
        self.assertLessEqual(b["lo"], b["upper95"])
        with self.assertRaises(ValueError):
            kldfull.cluster_bootstrap([[1.0, 2.0]], [[1.0]])
    def test_deterministic(self):
        s = [[float(i % 7) for i in range(200)], [float(i % 5) for i in range(200)]]
        self.assertEqual(kldfull.cluster_bootstrap(s, reps=300), kldfull.cluster_bootstrap(s, reps=300))
FAKE = '''import os, sys, hashlib
import numpy as np
args = sys.argv[1:]
kv = args[args.index("--kv") + 1]
out = args[args.index("--ppl-out") + 1]
V = int(os.environ["FAKE_V"])
writer = os.environ.get("BASALT_NVFP4_WRITER", "")
scale = {"fp16": 0.0, "fp8": 0.02, "nvfp4": {"legacy": 0.10, "f6": 0.07, "f6+r0": 0.06}.get(writer, 0.1), "k8v4": 0.03, "kivi5": 0.035}[kv]
sys.stderr.write("basalt inkling2: KV pool: 100 MiB, %s positions across the 1 slot (x a slot when all are full; one slot can reach %s)\\n" % (os.environ["FAKE_POOL"], os.environ["FAKE_POOL"]))
print("READY", flush=True)
f = open(out, "ab")
for line in sys.stdin:
    w = line.split()
    if w[0] == "QUIT":
        break
    first = int(w[2].split("=")[1]); ids = [int(x) for x in w[4].split(",")]
    if len(ids) > int(os.environ["FAKE_POOL"]):
        print("ERR score: stream longer than the KV pool", flush=True)
        continue
    for pos in range(first, len(ids) - 1):
        seed = int.from_bytes(hashlib.sha256(("%d|%d" % (pos, ids[pos])).encode()).digest()[:8], "big")
        base = np.random.default_rng(seed).normal(0, 2.5, V)
        noise = np.random.default_rng(seed + 1).normal(0, 1, V) * scale if scale else 0.0
        x = base + noise
        lp = (x - (x.max() + np.log(np.exp(x - x.max()).sum()))).astype("<f4")
        f.write(pos.to_bytes(8, "little", signed=True) + (ids[pos + 1]).to_bytes(4, "little", signed=True) + lp.tobytes())
    f.flush()
    print("DONE", flush=True)
'''
@need_np
class EngineAndMatrixTests(unittest.TestCase):
    V = 128
    def setUp(self):
        self._v = engine.N_VOCAB
        engine.N_VOCAB = self.V
        os.environ["FAKE_V"] = str(self.V)
        os.environ["FAKE_POOL"] = "400"
    def tearDown(self):
        engine.N_VOCAB = self._v
        os.environ.pop("FAKE_V", None)
        os.environ.pop("FAKE_POOL", None)
    def fake_bin(self, d):
        py = os.path.join(d, "fake.py")
        with open(py, "w") as f:
            f.write(FAKE)
        p = os.path.join(d, "fake-basalt")
        with open(p, "w") as f:
            f.write(f"#!/bin/sh\nexec {sys.executable} {py} \"$@\"\n")
        os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
        return p
    def test_score_full_returns_byte_ranges_and_refusals(self):
        with tempfile.TemporaryDirectory() as d:
            sc = engine.EngineScorer(engine_bin=self.fake_bin(d), model="m", max_context=100, kv="fp8",
                                     rows_path=os.path.join(d, "rows.bin"), log_path=os.path.join(d, "log"))
            sc.start(timeout=60)
            try:
                ids = [i % 100 for i in range(60)]
                st1, i1 = sc.score_full(ids, 40, n_vocab=self.V)
                st2, i2 = sc.score_full(ids, 50, n_vocab=self.V)
                st3, i3 = sc.score_full(list(range(100)) * 5, 10, n_vocab=self.V)
            finally:
                sc.stop()
            rb = kldfull.row_bytes(self.V)
            self.assertEqual((st1, i1["offset"], i1["n_rows"], i1["nbytes"]), ("ok", 0, 19, 19 * rb))
            self.assertEqual((st2, i2["offset"], i2["n_rows"]), ("ok", 19 * rb, 9))
            self.assertEqual(st3, "capacity_refused")
            self.assertEqual(sc.kv_pool()["positions"], 400)
            rows = list(kldfull.read_rows(os.path.join(d, "rows.bin"), self.V, offset=i2["offset"], n_rows=i2["n_rows"]))
            self.assertEqual([(p, t) for p, t, _ in rows], [(p, ids[p + 1]) for p in range(50, 59)])
    def test_matrix_end_to_end_with_cleanup_and_report(self):
        ids = [(i * 7) % self.V for i in range(120)]
        streams = {s: {"ids": ids[s:] + ids[:s], "first": 60, "ids_sha256": f"h{s}"} for s in (1, 2, 3)}
        with tempfile.TemporaryDirectory() as d:
            a = argparse.Namespace(engine_bin=self.fake_bin(d), model="m", gpu="0", engine_arg=[], determinism_streams=1,
                                   estimators=["exact", "coarse", "legacy"], reps=300, out=d)
            idxs = {}
            for label in ("fp16", "fp16b", "fp8", "nvfp4-legacy", "nvfp4-f6", "nvfp4-f6r0", "k8v4", "kivi5"):
                idxs[label] = kldmatrix.run_label(a, d, 200, label, streams)
            self.assertEqual(len(idxs["fp16"]["streams"]), 3)
            self.assertEqual(len(idxs["fp16b"]["streams"]), 1)
            self.assertEqual(idxs["fp16"]["pool"]["positions"], 400)
            for r, t in kldmatrix.DEFAULT_PAIRS:
                kldmatrix.compare_pair(a, d, 200, r, t, idxs[r], idxs[t])
            def mean(r, t, key="exact"):
                pr = json.load(open(kldmatrix.pair_path(d, 200, r, t)))
                v = [x for c in pr["streams"].values() for x in c[key]]
                return sum(v) / len(v), len(pr["streams"])
            self.assertEqual(mean("fp16", "fp16b"), (0.0, 1))  # determinism: same bytes, KL exactly 0
            k8, k4, kf6, kf6r0, kk = (mean("fp16", t)[0] for t in ("fp8", "nvfp4-legacy", "nvfp4-f6", "nvfp4-f6r0", "k8v4"))
            self.assertLess(k8, kk)
            self.assertLess(kk, k4)
            self.assertLess(kf6r0, kf6)  # BASALT_NVFP4_WRITER reached the engine process
            self.assertLess(kf6, k4)
            self.assertLessEqual(mean("fp16", "fp8", "coarse")[0], k8 + 1e-12)
            self.assertEqual(mean("fp8", "nvfp4-legacy")[1], 3)
            kldmatrix.report(argparse.Namespace(out=d, reps=300))
            md = open(os.path.join(d, "report.md")).read()
            self.assertIn("ratio", md.lower())
            self.assertIn("nvfp4-legacy", md)
            js = json.load(open(os.path.join(d, "report.json")))
            self.assertTrue(any(x["candidate"] == "nvfp4-legacy" and x["point"] > 1.10 for x in js["ratios"]))
            # the old estimator works on the same binary entries through the compare callback
            seen = []
            fn = kld.kld_fn_for("exact", seen)
            ea, eb = idxs["fp16"]["streams"]["1"], idxs["nvfp4-legacy"]["streams"]["1"]
            r = fn(200, ea, eb)
            self.assertEqual(set(r["estimators"]), {"exact", "coarse", "legacy"})
            self.assertEqual(r["mean_kld"], r["estimators"]["exact"])
            self.assertEqual(seen[0][0], 200)
            with self.assertRaises(ValueError):
                kld.kld_fn_for("exact")(200, {"rows_path": "x", "ids_path": "y", "first": 0}, {"rows_path": "x", "ids_path": "y", "first": 0})
            # cleanup option removes the rows
            rows = kldmatrix.paths(d, 200, "nvfp4-legacy")["rows"]
            self.assertGreater(kldfull.remove_rows(rows), 0)
            self.assertFalse(os.path.exists(rows))
            self.assertEqual(kldfull.remove_rows(rows), 0)
    def test_capacity_refusal_is_recorded(self):
        ids = [(i * 7) % self.V for i in range(500)]  # longer than the fake pool of 400
        streams = {1: {"ids": ids, "first": 480, "ids_sha256": "h"}}
        with tempfile.TemporaryDirectory() as d:
            a = argparse.Namespace(engine_bin=self.fake_bin(d), model="m", gpu="0", engine_arg=[], determinism_streams=1,
                                   estimators=["exact"], reps=100, out=d)
            ix = kldmatrix.run_label(a, d, 500, "fp16", streams)
            self.assertEqual(ix["status"], "refused")
            self.assertEqual(ix["streams"]["1"]["status"], "capacity_refused")
            ix2 = kldmatrix.run_label(a, d, 500, "fp8", streams)
            kldmatrix.compare_pair(a, d, 500, "fp16", "fp8", ix, ix2)
            pr = json.load(open(kldmatrix.pair_path(d, 500, "fp16", "fp8")))
            self.assertEqual(pr["streams"], {})
            self.assertIn("1", pr["skipped"])
class PlanTests(unittest.TestCase):
    def test_sizes_and_fit(self):
        self.assertEqual(kldmatrix.stream_bytes(), 3072 * 800_244)
        self.assertAlmostEqual(kldmatrix.gib(kldmatrix.stream_bytes()), 2.29, places=2)
        pl = kldmatrix.plan(kldmatrix.parse_depths("32K,500K"), [1, 2, 3])
        by = {(r["depth"], l["label"]): l for r in pl["depths"] for l in r["launches"]}
        self.assertFalse(by[(500000, "fp16")]["fits"])
        self.assertTrue(by[(500000, "fp8")]["fits"])
        self.assertEqual(by[(32768, "fp16b")]["streams"], 1)
        self.assertLess(pl["peak_disk_bytes_with_cleanup"], pl["disk_bytes_without_cleanup"])
        self.assertIn("WILL BE REFUSED", kldmatrix.plan_md(pl))
        self.assertEqual(kldmatrix.FORMATS["nvfp4-f6r0"]["env"], {"BASALT_NVFP4_WRITER": "f6+r0"})
        self.assertNotIn("score_top=0", (HERE / "kld.py").read_text())  # the text-row module still never asks for whole rows
CLASSES = [ExactMathTests, BoundTests, StreamingTests, BootstrapTests, EngineAndMatrixTests, PlanTests]
