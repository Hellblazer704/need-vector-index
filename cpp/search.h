// Index-free scans (float32, int8, binary, with optional rerank) and an hnswlib adapter.
#pragma once
#include <cstddef>
#include <cstdint>
#include <memory>
#include <utility>
#include <vector>

#include "kernels.h"

namespace hnswlib {
template <typename T>
class HierarchicalNSW;
}

namespace nvi {

enum class Metric { ip, l2 };
enum class Repr { none, f32, i8, bin };

// Rows a query may return. Scans walk `ids`; graph search tests `allowed`.
struct RowFilter {
    std::vector<uint32_t> ids;
    std::vector<uint8_t> allowed;
    RowFilter(const uint8_t* mask, size_t n);
};

// (distance, row): lower is better, ties go to the lower row number, so results are deterministic.
using Hit = std::pair<float, uint32_t>;

class ScanIndex {
   public:
    // `base` is borrowed: the caller keeps it alive.
    ScanIndex(const float* base, size_t n, size_t d, Metric metric, Repr scan, Repr rerank,
              Isa isa);
    // Best k rows, best first. With rerank, the scan keeps k * factor candidates.
    std::vector<Hit> search(const float* q, size_t k, size_t factor, const RowFilter* filter) const;
    size_t memory_bytes() const;
    size_t rows() const { return n_; }
    size_t dim() const { return d_; }

   private:
    struct Query;
    Query prepare(const float* q) const;
    void distances(Repr repr, const Query& q, size_t first, size_t rows, float* out) const;
    bool uses(Repr r) const { return scan_ == r || rerank_ == r; }

    const float* base_;
    size_t n_, d_, words_;
    Metric metric_;
    Repr scan_, rerank_;
    const Kernels& k_;
    std::vector<int8_t> codes_;    // int8 rows, one scale per row
    std::vector<float> scales_;    // value = code * scale
    std::vector<float> norms_;     // squared norm of each original row (l2 only)
    std::vector<uint64_t> bits_;   // sign(x - mean)
    std::vector<float> mean_;
};

class HnswIndex {
   public:
    HnswIndex(const float* base, size_t n, size_t d, Metric metric, size_t m, size_t ef_construction,
              size_t threads, uint64_t seed, Isa isa);
    ~HnswIndex();
    std::vector<Hit> search(const float* q, size_t k, size_t ef, const RowFilter* filter) const;
    // Distance computations one search needs.
    uint64_t count_distances(const float* q, size_t k, size_t ef, const RowFilter* filter) const;
    size_t memory_bytes() const;
    size_t rows() const { return n_; }
    size_t dim() const { return d_; }

   private:
    struct Space;
    size_t n_, d_;
    std::unique_ptr<Space> space_;
    std::unique_ptr<hnswlib::HierarchicalNSW<float>> graph_;
};

// Nanoseconds per distance when rows are visited at random. See hnsw.cpp.
double random_read_ns(size_t rows, size_t row_bytes, size_t d, size_t visits, uint64_t seed);

}  // namespace nvi
