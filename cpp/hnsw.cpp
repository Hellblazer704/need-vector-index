#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdlib>
#include <exception>
#include <mutex>
#include <new>
#include <random>
#include <stdexcept>
#include <thread>

#include "hnswlib/hnswlib.h"
#include "search.h"

#if defined(__SSE__) || defined(_M_X64)
#include <xmmintrin.h>
#endif

namespace nvi {

namespace {
// Distances computed by this thread. Searching the same graph always computes the same number, so
// unlike a timing it does not depend on the machine.
thread_local uint64_t distance_count = 0;

void prefetch(const void* p) {
#if defined(__SSE__) || defined(_M_X64)
    _mm_prefetch(static_cast<const char*>(p), _MM_HINT_T0);
#else
    (void)p;
#endif
}
}  // namespace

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
                ++distance_count;
                s->k->l2_f32(static_cast<const float*>(a), static_cast<const float*>(b), 1, s->d,
                             &out);
                return out;
            };
        return [](const void* a, const void* b, const void* p) {
            const auto* s = static_cast<const Param*>(p);
            float out;
            ++distance_count;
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

uint64_t HnswIndex::count_distances(const float* q, size_t k, size_t ef,
                                    const RowFilter* filter) const {
    const uint64_t before = distance_count;
    search(q, k, ef, filter);
    return distance_count - before;
}

size_t HnswIndex::memory_bytes() const {
    size_t upper = 0;
    for (size_t i = 0; i < n_; ++i)
        upper += size_t(graph_->element_levels_[i]) * graph_->size_links_per_element_;
    // Per row: level (4), upper-link pointer (8), label map entry (about 40, an estimate).
    return n_ * graph_->size_data_per_element_ + upper + n_ * (4 + 8 + 40);
}

// A graph search jumps between rows, so what a distance costs depends on whether the rows are in
// the CPU cache, and so on the size of the whole index. This visits random rows the way hnswlib
// does, one distance at a time with the next row prefetched, in memory allocated the way it does
// (malloc, because NumPy asks for huge pages and those are faster to jump around in).
double random_read_ns(size_t rows, size_t row_bytes, size_t d, size_t visits, uint64_t seed) {
    if (d == 0 || row_bytes < d * sizeof(float) || rows == 0 || visits == 0)
        throw std::invalid_argument("rows must hold a whole vector");
    row_bytes = (row_bytes + 3) / 4 * 4;
    std::unique_ptr<char, decltype(&std::free)> data(
        static_cast<char*>(std::malloc(rows * row_bytes)), &std::free);
    if (!data) throw std::bad_alloc();
    std::fill_n(reinterpret_cast<float*>(data.get()), rows * row_bytes / 4, 1.0f);
    const std::vector<float> query(d, 1.0f);
    const auto row = [&](size_t i) { return reinterpret_cast<const float*>(data.get() + i * row_bytes); };
    const auto dot = kernels(best_isa()).dot_f32;
    std::mt19937_64 rng(seed);
    std::uniform_int_distribution<size_t> pick(0, rows - 1);
    std::vector<size_t> order(visits + 1);
    std::vector<double> laps;
    float sink = 0;
    for (int lap = 0; lap < 9; ++lap) {
        for (auto& i : order) i = pick(rng);
        const auto start = std::chrono::steady_clock::now();
        for (size_t i = 0; i < visits; ++i) {
            prefetch(row(order[i + 1]));
            float out;
            dot(query.data(), row(order[i]), 1, d, &out);
            sink += out;
        }
        const std::chrono::duration<double, std::nano> took = std::chrono::steady_clock::now() - start;
        laps.push_back(took.count() / double(visits));
    }
    volatile float keep = sink;  // the distances must not be optimised away
    (void)keep;
    std::nth_element(laps.begin(), laps.begin() + 4, laps.end());
    return laps[4];
}

}  // namespace nvi
