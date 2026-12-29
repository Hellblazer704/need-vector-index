// Portable reference kernels. The SIMD kernels are tested against these.
#include "kernels.h"

namespace nvi {
namespace {

void dot_f32(const float* q, const float* base, size_t rows, size_t d, float* out) {
    for (size_t r = 0; r < rows; ++r, base += d) {
        float s = 0;
        for (size_t i = 0; i < d; ++i) s += q[i] * base[i];
        out[r] = s;
    }
}

void l2_f32(const float* q, const float* base, size_t rows, size_t d, float* out) {
    for (size_t r = 0; r < rows; ++r, base += d) {
        float s = 0;
        for (size_t i = 0; i < d; ++i) {
            const float t = q[i] - base[i];
            s += t * t;
        }
        out[r] = s;
    }
}

void dot_i8(const int8_t* q, const int8_t* base, size_t rows, size_t d, int32_t* out) {
    for (size_t r = 0; r < rows; ++r, base += d) {
        int32_t s = 0;
        for (size_t i = 0; i < d; ++i) s += int32_t(q[i]) * int32_t(base[i]);
        out[r] = s;
    }
}

uint32_t popcount64(uint64_t x) {
    x -= (x >> 1) & 0x5555555555555555ULL;
    x = (x & 0x3333333333333333ULL) + ((x >> 2) & 0x3333333333333333ULL);
    x = (x + (x >> 4)) & 0x0f0f0f0f0f0f0f0fULL;
    return uint32_t((x * 0x0101010101010101ULL) >> 56);
}

void hamming(const uint64_t* q, const uint64_t* base, size_t rows, size_t words, uint32_t* out) {
    for (size_t r = 0; r < rows; ++r, base += words) {
        uint32_t s = 0;
        for (size_t i = 0; i < words; ++i) s += popcount64(q[i] ^ base[i]);
        out[r] = s;
    }
}

}  // namespace

const Kernels kScalarKernels{dot_f32, l2_f32, dot_i8, hamming};

}  // namespace nvi
