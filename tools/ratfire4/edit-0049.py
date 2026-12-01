#!/usr/bin/env python3
"""Patch 0049: the batch windows' graph cache holds a byte budget (measured from the card's free memory around each
instantiate), so the KV pool plan can reserve exactly that. python3 edit-0049.py <src root>."""
import sys

root = sys.argv[1]


def edit(path, old, new, count=1):
    s = open(root + "/" + path).read()
    assert old in s, (path, old[:60])
    open(root + "/" + path, "w").write(s.replace(old, new, count))


# 1. GraphLru: bytes per entry, an optional byte budget
edit("include/basalt/model/batch_window.hpp", """    explicit GraphLru(size_t cap) : cap_(cap) {}""", """    explicit GraphLru(size_t cap) : cap_(cap) {}
    /// Cap the graphs' device bytes (each `insert` says what its graph took): the least recently used go until a new one fits.
    /// 0 (the default): only the count cap.
    void set_byte_budget(uint64_t bytes) { budget_ = bytes; }
    uint64_t bytes() const { return bytes_; }""")
edit("include/basalt/model/batch_window.hpp", """    Graph& insert(Key key, Graph&& graph) {
        if (entries_.size() >= cap_ && !entries_.empty()) {
            auto old = std::min_element(entries_.begin(), entries_.end(), [](const Entry& a, const Entry& b) { return a.used < b.used; });
            entries_.erase(old);
        }
        entries_.push_back({std::move(key), std::move(graph), ++clock_});
        return entries_.back().graph;
    }""", """    Graph& insert(Key key, Graph&& graph, uint64_t bytes = 0) {
        const auto evict = [&] {
            auto old = std::min_element(entries_.begin(), entries_.end(), [](const Entry& a, const Entry& b) { return a.used < b.used; });
            bytes_ -= old->bytes;
            entries_.erase(old);
        };
        if (entries_.size() >= cap_ && !entries_.empty()) evict();
        while (budget_ && !entries_.empty() && bytes_ + bytes > budget_) evict();
        bytes_ += bytes;
        entries_.push_back({std::move(key), std::move(graph), ++clock_, bytes});
        return entries_.back().graph;
    }""")
edit("include/basalt/model/batch_window.hpp", """        uint64_t used = 0;
    };""", """        uint64_t used = 0;
        uint64_t bytes = 0;
    };""")
edit("include/basalt/model/batch_window.hpp", """    uint64_t clock_ = 0;
};""", """    uint64_t clock_ = 0;
    uint64_t budget_ = 0, bytes_ = 0;
};""")

# 2. the driver measures what a graph took
edit("include/basalt/model/batch_driver.hpp", """            if (!fresh.end(st, err)) {""", """            size_t free0 = 0, free1 = 0, total_b = 0;
            cudaMemGetInfo(&free0, &total_b);
            const bool ended = fresh.end(st, err);
            cudaMemGetInfo(&free1, &total_b);
            // the card's free memory around the instantiate, in the driver's 2 MiB steps; a graph that took nothing
            // new (inside memory the driver already held) still counts 1 MiB
            const uint64_t took = std::max<uint64_t>(free0 > free1 ? free0 - free1 : 0, 1ull << 20);
            if (!ended) {""")
edit("include/basalt/model/batch_driver.hpp", """                sh.graphs.insert(std::move(key), std::move(fresh));""", """                sh.graphs.insert(std::move(key), std::move(fresh), took);""")

# 3. the model: one constant for the plan, the reconcile and the cache
edit("src/models/inkling2/model.hpp", """class InklingModel""", """// The device bytes the batch windows' graphs may hold together (the cache evicts past it): the KV pool plan keeps exactly this
// beside the pool. Measured at 2-10 MiB a graph, 4.8 MiB on average; 384 MiB is about 80 graphs.
inline constexpr uint64_t kBatchGraphBudgetBytes = 384ull << 20;
class InklingModel""")
edit("src/models/inkling2/session.cpp", """        sh_ = std::make_shared<Shared>();""", """        sh_ = std::make_shared<Shared>();
        sh_->batch.graphs.set_byte_budget(kBatchGraphBudgetBytes);""")
edit("src/models/inkling2/model.cpp", "constexpr uint64_t kBatchGraphWorst = 5 * kMiB;\n", "")
edit("src/models/inkling2/model.cpp", "const uint64_t graphs = n_sess > 1 ? kBatchGraphWorst * model::BatchShared::kGraphs : 0;",
     "const uint64_t graphs = n_sess > 1 ? kBatchGraphBudgetBytes : 0;")
edit("src/models/inkling2/model.cpp", "uint64_t batch_graphs_bytes(int n_sess) { return n_sess > 1 ? kBatchGraphBytes * model::BatchShared::kGraphs : 0; }",
     "uint64_t batch_graphs_bytes(int n_sess) { return n_sess > 1 ? kBatchGraphBudgetBytes : 0; }")
