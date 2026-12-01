#!/usr/bin/env python3
"""Applies the reconcile_pool edit (patch 0048) to a patched Basalt tree: python3 edit-0048.py <src root>."""
import sys

root = sys.argv[1] + "/src/models/inkling2/"
h = open(root + "model.hpp").read()
h = h.replace("    bool resize_reserve(uint64_t free_bytes);", """    bool resize_reserve(uint64_t free_bytes);
    /// After the load (the sessions prepared, the sampler list made) the KV pool is sized again from the card's real free memory
    /// instead of the plan's constants: budget = what the pool has mapped + what is free - what the card must keep (its spare, the
    /// batch windows' graphs when they all exist, the deferred-checkpoint buffer). BASALT_POOL_RECONCILE=0 keeps the plan's budget.
    void reconcile_pool();""", 1)
open(root + "model.hpp", "w").write(h)

c = open(root + "model.cpp").read()
c = c.replace("model::Result InklingModel::attach(const model::LoadRequest&, std::vector",
              "model::Result InklingModel::attach(const model::LoadRequest& req, std::vector", 1)
c = c.replace("    if (copies()) {   // the sessions' buffers are in place",
              "    if (req.kv_pool) reconcile_pool();\n    if (copies()) {   // the sessions' buffers are in place", 1)
c = c.replace("constexpr uint64_t kBatchGraphBytes = 3 * kMiB;", """constexpr uint64_t kBatchGraphBytes = 3 * kMiB;
// measured (BASALT_MEM_TRACE, 97 windows of a 6-slot mixed run): 2-10 MiB a graph, 4.8 MiB on average; reconcile_pool keeps the room
// for every graph the LRU can hold at 5 MiB, and for what is made after the load (the checkpoint copy 113 MiB, first-launch modules)
constexpr uint64_t kBatchGraphWorst = 5 * kMiB;
constexpr uint64_t kLateAllocs = 192 * kMiB;""", 1)
c = c.replace("bool InklingModel::copy_range() {", r'''void InklingModel::reconcile_pool() {
    // the one-card pool with every expert resident: the plan's `kept` (kSharedFixed and the rest) was an estimate and is replaced by
    // the card's free memory now; a layer split or an expert spill sizes its pool by its own rules
    const char* env = std::getenv("BASALT_POOL_RECONCILE");
    if (cards() != 1 || has_spill_ || (env && env[0] == '0')) return;
    size_t free_b = 0, total_b = 0;
    basalt::core::gpu_mem_info(&free_b, &total_b);
    // what the card keeps after the pool is full: its spare, the window graphs when all kGraphs exist (a graph takes 2-10 MiB,
    // 4.8 MiB mean at 737-830 nodes), the checkpoint copy buffer made after the load (113 MiB) and the kernels' modules at their
    // first launch
    const int n_sess = std::max(sessions(), 1);
    const uint64_t graphs = n_sess > 1 ? kBatchGraphWorst * model::BatchShared::kGraphs : 0;
    const uint64_t spare = spare_ ? spare_ : kCardSpare;
    const uint64_t keep = spare + graphs + kLateAllocs;
    const uint64_t was = kv_pool_[0].budget(), taken = kv_pool_[0].taken();
    const uint64_t now = taken + (free_b > keep ? free_b - keep : 0);
    if (now == was) return;
    kv_pool_[0].set_budget(now);
    const uint64_t gran = core::vmm::granularity();
    const auto one = [&](int64_t positions, uint64_t round) {
        return pool_bytes(pack_.geo, positions, fp8_, int8_, nvfp4_, round, cut_, 0, k8v4_, kivi_, i4v_, k5v4_) +
               (dspark_ ? dspark_pool_bytes(pack_, positions, round, dspark_cache_mode()) : 0);
    };
    // the most positions `slots` slots can back at once while the rest hold one granule each
    const auto reach = [&](int slots) {
        const uint64_t rest = (uint64_t) (n_sess - slots) * one(1, gran);
        int64_t lo = 0, hi = ctx_;
        while (lo < hi) {
            const int64_t mid = lo + (hi - lo + 1) / 2;
            if (rest + (uint64_t) slots * one(mid, gran) <= now) lo = mid;
            else hi = mid - 1;
        }
        return (long long) lo;
    };
    int full = 0;
    for (int k = 1; k <= n_sess; ++k)
        if (reach(k) >= ctx_) full = k;
    basalt::log::info("basalt inkling2",
                      "KV pool re-sized after the load: %.0f MiB (the plan had %.0f MiB): %.0f MiB free and %.0f MiB mapped, keeping %.0f MiB "
                      "(spare %.0f, window graphs %.0f, late buffers %.0f)",
                      (double) now / (double) kMiB, (double) was / (double) kMiB, (double) free_b / (double) kMiB, (double) taken / (double) kMiB,
                      (double) keep / (double) kMiB, (double) spare / (double) kMiB, (double) graphs / (double) kMiB,
                      (double) kLateAllocs / (double) kMiB);
    basalt::log::info("basalt inkling2",
                      "KV pool: %.0f MiB, %lld positions across the %d slot%s (%lld a slot when all are full; one slot can reach %lld; %d slot%s "
                      "can hold the whole %lld at once)",
                      (double) now / (double) kMiB, reach(n_sess) * n_sess, n_sess, n_sess == 1 ? "" : "s", reach(n_sess), reach(1), full,
                      full == 1 ? "" : "s", (long long) ctx_);
}
bool InklingModel::copy_range() {''', 1)
open(root + "model.cpp", "w").write(c)
