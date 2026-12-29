// AVX2 + FMA + POPCNT kernels.
#include <immintrin.h>

#include "kernels.h"

namespace nvi {
namespace {

inline float hsum(__m256 v) {
    __m128 x = _mm_add_ps(_mm256_castps256_ps128(v), _mm256_extractf128_ps(v, 1));
    x = _mm_add_ps(x, _mm_movehl_ps(x, x));
    return _mm_cvtss_f32(_mm_add_ss(x, _mm_shuffle_ps(x, x, 1)));
}

inline int32_t hsum(__m256i v) {
    __m128i x = _mm_add_epi32(_mm256_castsi256_si128(v), _mm256_extracti128_si256(v, 1));
    x = _mm_add_epi32(x, _mm_shuffle_epi32(x, 0x4e));
    return _mm_cvtsi128_si32(_mm_add_epi32(x, _mm_shuffle_epi32(x, 0xb1)));
}

template <bool L2>
void f32(const float* q, const float* base, size_t rows, size_t d, float* out) {
    for (size_t r = 0; r < rows; ++r, base += d) {
        __m256 acc[4] = {_mm256_setzero_ps(), _mm256_setzero_ps(), _mm256_setzero_ps(),
                         _mm256_setzero_ps()};
        size_t i = 0;
        auto step = [&](__m256& a, size_t at) {
            const __m256 x = _mm256_loadu_ps(q + at);
            const __m256 y = _mm256_loadu_ps(base + at);
            if (L2) {
                const __m256 t = _mm256_sub_ps(x, y);
                a = _mm256_fmadd_ps(t, t, a);
            } else {
                a = _mm256_fmadd_ps(x, y, a);
            }
        };
        for (; i + 32 <= d; i += 32) {
            step(acc[0], i);
            step(acc[1], i + 8);
            step(acc[2], i + 16);
            step(acc[3], i + 24);
        }
        for (; i + 8 <= d; i += 8) step(acc[0], i);
        float s = hsum(_mm256_add_ps(_mm256_add_ps(acc[0], acc[1]), _mm256_add_ps(acc[2], acc[3])));
        for (; i < d; ++i) {
            const float t = L2 ? q[i] - base[i] : 0.0f;
            s += L2 ? t * t : q[i] * base[i];
        }
        out[r] = s;
    }
}

void dot_i8(const int8_t* q, const int8_t* base, size_t rows, size_t d, int32_t* out) {
    for (size_t r = 0; r < rows; ++r, base += d) {
        __m256i a = _mm256_setzero_si256(), b = _mm256_setzero_si256();
        size_t i = 0;
        auto step = [&](__m256i& acc, size_t at) {
            const __m256i x = _mm256_cvtepi8_epi16(
                _mm_loadu_si128(reinterpret_cast<const __m128i*>(q + at)));
            const __m256i y = _mm256_cvtepi8_epi16(
                _mm_loadu_si128(reinterpret_cast<const __m128i*>(base + at)));
            acc = _mm256_add_epi32(acc, _mm256_madd_epi16(x, y));
        };
        for (; i + 32 <= d; i += 32) {
            step(a, i);
            step(b, i + 16);
        }
        for (; i + 16 <= d; i += 16) step(a, i);
        int32_t s = hsum(_mm256_add_epi32(a, b));
        for (; i < d; ++i) s += int32_t(q[i]) * int32_t(base[i]);
        out[r] = s;
    }
}

void hamming(const uint64_t* q, const uint64_t* base, size_t rows, size_t words, uint32_t* out) {
    // Nibble lookup popcount (W. Mula). Each iteration ends in a SAD, so bytes cannot overflow.
    const __m256i lut = _mm256_setr_epi8(0, 1, 1, 2, 1, 2, 2, 3, 1, 2, 2, 3, 2, 3, 3, 4, 0, 1, 1, 2,
                                         1, 2, 2, 3, 1, 2, 2, 3, 2, 3, 3, 4);
    const __m256i low = _mm256_set1_epi8(0x0f);
    for (size_t r = 0; r < rows; ++r, base += words) {
        __m256i acc = _mm256_setzero_si256();
        size_t i = 0;
        for (; i + 4 <= words; i += 4) {
            const __m256i x = _mm256_xor_si256(
                _mm256_loadu_si256(reinterpret_cast<const __m256i*>(q + i)),
                _mm256_loadu_si256(reinterpret_cast<const __m256i*>(base + i)));
            const __m256i c = _mm256_add_epi8(
                _mm256_shuffle_epi8(lut, _mm256_and_si256(x, low)),
                _mm256_shuffle_epi8(lut, _mm256_and_si256(_mm256_srli_epi16(x, 4), low)));
            acc = _mm256_add_epi64(acc, _mm256_sad_epu8(c, _mm256_setzero_si256()));
        }
        __m128i h = _mm_add_epi64(_mm256_castsi256_si128(acc), _mm256_extracti128_si256(acc, 1));
        uint64_t s = uint64_t(_mm_cvtsi128_si64(h)) + uint64_t(_mm_extract_epi64(h, 1));
        for (; i < words; ++i) s += uint64_t(_mm_popcnt_u64(q[i] ^ base[i]));
        out[r] = uint32_t(s);
    }
}

}  // namespace

const Kernels kAvx2Kernels{f32<false>, f32<true>, dot_i8, hamming};

}  // namespace nvi
