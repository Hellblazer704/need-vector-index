#include <algorithm>
#include <atomic>
#include <exception>
#include <mutex>
#include <stdexcept>
#include <thread>

#include "hnswlib/hnswlib.h"
#include "search.h"

namespace nvi {

// hnswlib picks its own SIMD at compile time. Giving it our dispatched kernels means the graph and
// the scans compute distances the same way, so a comparison measures the algorithms.
struct HnswIndex::Space : hnswlib::SpaceInterface<float> {
    struct Param {
        size_t d;
        const Kernels* k;
    } param;
    Metric metric;
    Space(size_t d, Metric m, const Kernels& k) : param{d, &k}, metric(m) {}
    size_t get_data_size() override { return param.d * sizeof(float); }
    void* get_dist_func_param() override { return &param; }
    hnswlib::DISTFUNC<float> get_dist_func() override {
        if (metric == Metric::l2)
            return [](const void* a, const void* b, const void* p) {
                const auto* s = static_cast<const Param*>(p);
                float out;
                s->k->l2_f32(static_cast<const float*>(a), static_cast<const float*>(b), 1, s->d,
                             &out);
                return out;
            };
        return [](const void* a, const void* b, const void* p) {
            const auto* s = static_cast<const Param*>(p);
            float out;
            s->k->dot_f32(static_cast<const float*>(a), static_cast<const float*>(b), 1, s->d, &out);
            return -out;
        };
    }
};

namespace {
struct Allow : hnswlib::BaseFilterFunctor {
    const RowFilter* f;
    explicit Allow(const RowFilter* filter) : f(filter) {}
    bool operator()(hnswlib::labeltype id) override { return f->allowed[id] != 0; }
};
}  // namespace

HnswIndex::HnswIndex(const float* base, size_t n, size_t d, Metric metric, size_t m,
                     size_t ef_construction, size_t threads, uint64_t seed, Isa isa)
    : n_(n), d_(d), space_(new Space(d, metric, kernels(isa))) {
    if (n == 0 || d == 0) throw std::invalid_argument("base must not be empty");
    if (n > UINT32_MAX) throw std::invalid_argument("at most 2^32 - 1 rows are supported");
    if (m < 2) throw std::invalid_argument("M must be at least 2");
    graph_.reset(new hnswlib::HierarchicalNSW<float>(space_.get(), n, m, ef_construction, seed));
    graph_->addPoint(base, 0);
    std::atomic<size_t> next{1};
    std::exception_ptr error;
    std::mutex error_lock;
    const auto work = [&] {
        try {
            for (size_t i; (i = next.fetch_add(1)) < n;) graph_->addPoint(base + i * d, i);
        } catch (...) {
            std::lock_guard<std::mutex> g(error_lock);
            if (!error) error = std::current_exception();
            next = n;
        }
    };
    std::vector<std::thread> pool;
    for (size_t t = 1; t < threads; ++t) pool.emplace_back(work);
    work();
    for (auto& t : pool) t.join();
    if (error) std::rethrow_exception(error);
}

HnswIndex::~HnswIndex() = default;

std::vector<Hit> HnswIndex::search(const float* q, size_t k, size_t ef,
                                   const RowFilter* filter) const {
    const size_t available = filter ? filter->ids.size() : n_;
    k = std::min(k, available);
    if (k == 0) return {};
    // searchKnn uses max(ef_, k). ef_ is a plain member, so batch callers set one value up front.
    if (graph_->ef_ != ef) graph_->ef_ = ef;
    Allow allow(filter);
    auto queue = graph_->searchKnn(q, k, filter ? &allow : nullptr);
    std::vector<Hit> hits(queue.size());
    for (size_t i = hits.size(); i-- > 0; queue.pop())
        hits[i] = {queue.top().first, uint32_t(queue.top().second)};
    return hits;
}

size_t HnswIndex::memory_bytes() const {
    size_t upper = 0;
    for (size_t i = 0; i < n_; ++i)
        upper += size_t(graph_->element_levels_[i]) * graph_->size_links_per_element_;
    // Per row: level (4), upper-link pointer (8), label map entry (about 40, an estimate).
    return n_ * graph_->size_data_per_element_ + upper + n_ * (4 + 8 + 40);
}

}  // namespace nvi
