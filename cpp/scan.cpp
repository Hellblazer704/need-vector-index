#include <algorithm>
#include <cmath>
#include <stdexcept>

#include "search.h"

namespace nvi {
namespace {

constexpr size_t kBlock = 256;

// Keeps the `cap` smallest hits.
class TopK {
   public:
    explicit TopK(size_t cap) : cap_(cap) { heap_.reserve(cap); }
    void push(float dist, uint32_t row) {
        const Hit h{dist, row};
        if (heap_.size() < cap_) {
            heap_.push_back(h);
            std::push_heap(heap_.begin(), heap_.end());
        } else if (h < heap_.front()) {
            std::pop_heap(heap_.begin(), heap_.end());
            heap_.back() = h;
            std::push_heap(heap_.begin(), heap_.end());
        }
    }
    std::vector<Hit> sorted() {
        std::sort_heap(heap_.begin(), heap_.end());
        return std::move(heap_);
    }

   private:
    size_t cap_;
    std::vector<Hit> heap_;
};

// Symmetric quantisation to [-127, 127]; returns the scale.
float quantize(const float* x, size_t d, int8_t* out) {
    float peak = 0;
    for (size_t i = 0; i < d; ++i) peak = std::max(peak, std::fabs(x[i]));
    if (peak == 0) {
        std::fill(out, out + d, int8_t(0));
        return 0;
    }
    const float scale = peak / 127.0f;
    for (size_t i = 0; i < d; ++i)
        out[i] = int8_t(std::clamp(std::lround(x[i] / scale), -127L, 127L));
    return scale;
}

float squared_norm(const float* x, size_t d) {
    float s = 0;
    for (size_t i = 0; i < d; ++i) s += x[i] * x[i];
    return s;
}

void binarize(const float* x, const float* mean, size_t d, uint64_t* out) {
    for (size_t i = 0; i < d; ++i)
        if (x[i] > mean[i]) out[i / 64] |= uint64_t(1) << (i % 64);
}

}  // namespace

RowFilter::RowFilter(const uint8_t* mask, size_t n) : allowed(n) {
    for (size_t i = 0; i < n; ++i) {
        allowed[i] = mask[i] != 0;
        if (allowed[i]) ids.push_back(uint32_t(i));
    }
}

struct ScanIndex::Query {
    const float* raw;
    std::vector<int8_t> code;
    float scale = 0, norm = 0;
    std::vector<uint64_t> bits;
};

ScanIndex::ScanIndex(const float* base, size_t n, size_t d, Metric metric, Repr scan, Repr rerank,
                     Isa isa)
    : base_(base), n_(n), d_(d), words_((d + 63) / 64), metric_(metric), scan_(scan),
      rerank_(rerank), k_(kernels(isa)) {
    if (n == 0 || d == 0) throw std::invalid_argument("base must not be empty");
    if (n > UINT32_MAX) throw std::invalid_argument("at most 2^32 - 1 rows are supported");
    if (d > 65536) throw std::invalid_argument("at most 65536 dimensions are supported");
    if (scan == Repr::none) throw std::invalid_argument("a scan representation is required");
    if (rerank == Repr::bin) throw std::invalid_argument("binary codes cannot be used to rerank");
    if (uses(Repr::i8)) {
        codes_.resize(n * d);
        scales_.resize(n);
        if (metric == Metric::l2) norms_.resize(n);
        for (size_t i = 0; i < n; ++i) {
            scales_[i] = quantize(base + i * d, d, codes_.data() + i * d);
            if (metric == Metric::l2) norms_[i] = squared_norm(base + i * d, d);
        }
    }
    if (uses(Repr::bin)) {
        std::vector<double> sum(d, 0.0);
        for (size_t i = 0; i < n; ++i)
            for (size_t j = 0; j < d; ++j) sum[j] += base[i * d + j];
        mean_.resize(d);
        for (size_t j = 0; j < d; ++j) mean_[j] = float(sum[j] / double(n));
        bits_.assign(n * words_, 0);
        for (size_t i = 0; i < n; ++i)
            binarize(base + i * d, mean_.data(), d, bits_.data() + i * words_);
    }
}

ScanIndex::Query ScanIndex::prepare(const float* q) const {
    Query out;
    out.raw = q;
    if (uses(Repr::i8)) {
        out.code.resize(d_);
        out.scale = quantize(q, d_, out.code.data());
        out.norm = squared_norm(q, d_);
    }
    if (uses(Repr::bin)) {
        out.bits.assign(words_, 0);
        binarize(q, mean_.data(), d_, out.bits.data());
    }
    return out;
}

void ScanIndex::distances(Repr repr, const Query& q, size_t first, size_t rows, float* out) const {
    if (repr == Repr::f32) {
        const float* b = base_ + first * d_;
        if (metric_ == Metric::l2) {
            k_.l2_f32(q.raw, b, rows, d_, out);
        } else {
            k_.dot_f32(q.raw, b, rows, d_, out);
            for (size_t i = 0; i < rows; ++i) out[i] = -out[i];
        }
    } else if (repr == Repr::i8) {
        int32_t dots[kBlock];
        k_.dot_i8(q.code.data(), codes_.data() + first * d_, rows, d_, dots);
        for (size_t i = 0; i < rows; ++i) {
            const float dot = float(dots[i]) * q.scale * scales_[first + i];
            out[i] = metric_ == Metric::l2 ? norms_[first + i] + q.norm - 2 * dot : -dot;
        }
    } else {
        uint32_t ham[kBlock];
        k_.hamming(q.bits.data(), bits_.data() + first * words_, rows, words_, ham);
        for (size_t i = 0; i < rows; ++i) out[i] = float(ham[i]);
    }
}

std::vector<Hit> ScanIndex::search(const float* q, size_t k, size_t factor,
                                   const RowFilter* filter) const {
    const size_t available = filter ? filter->ids.size() : n_;
    k = std::min(k, available);
    if (k == 0) return {};
    const size_t keep =
        rerank_ == Repr::none ? k : std::min(available, k * std::max<size_t>(factor, 1));
    const Query query = prepare(q);
    TopK top(keep);
    float dist[kBlock];
    if (filter) {
        const auto& ids = filter->ids;
        // Runs of consecutive rows go through the block kernel in one call.
        for (size_t i = 0; i < ids.size();) {
            size_t run = 1;
            while (run < kBlock && i + run < ids.size() && ids[i + run] == ids[i] + run) ++run;
            distances(scan_, query, ids[i], run, dist);
            for (size_t j = 0; j < run; ++j) top.push(dist[j], ids[i] + uint32_t(j));
            i += run;
        }
    } else {
        for (size_t i = 0; i < n_; i += kBlock) {
            const size_t rows = std::min(kBlock, n_ - i);
            distances(scan_, query, i, rows, dist);
            for (size_t j = 0; j < rows; ++j) top.push(dist[j], uint32_t(i + j));
        }
    }
    std::vector<Hit> hits = top.sorted();
    if (rerank_ == Repr::none) return hits;
    TopK best(k);
    for (const Hit& h : hits) {
        distances(rerank_, query, h.second, 1, dist);
        best.push(dist[0], h.second);
    }
    return best.sorted();
}

size_t ScanIndex::memory_bytes() const {
    return (uses(Repr::f32) ? n_ * d_ * sizeof(float) : 0) + codes_.size() +
           (scales_.size() + norms_.size() + mean_.size()) * sizeof(float) +
           bits_.size() * sizeof(uint64_t);
}

}  // namespace nvi
