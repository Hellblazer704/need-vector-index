// AVX-512 F/BW/DQ/VL kernels (Skylake-X level).
#include <immintrin.h>

#include "kernels.h"

namespace nvi {
namespace {

template <bool L2>
void f32(const float* q, const float* base, size_t rows, size_t d, float* out) {
    for (size_t r = 0; r < rows; ++r, base += d) {
        __m512 a = _mm512_setzero_ps(), b = _mm512_setzero_ps();
        size_t i = 0;
        auto add = [](__m512 acc, __m512 x, __m512 y) {
            if (L2) {
                const __m512 t = _mm512_sub_ps(x, y);
                return _mm512_fmadd_ps(t, t, acc);
            }
            return _mm512_fmadd_ps(x, y, acc);
        };
        for (; i + 32 <= d; i += 32) {
            a = add(a, _mm512_loadu_ps(q + i), _mm512_loadu_ps(base + i));
            b = add(b, _mm512_loadu_ps(q + i + 16), _mm512_loadu_ps(base + i + 16));
        }
        for (; i < d; i += 16) {
            const __mmask16 m = d - i >= 16 ? __mmask16(0xffff) : __mmask16((1u << (d - i)) - 1);
            a = add(a, _mm512_maskz_loadu_ps(m, q + i), _mm512_maskz_loadu_ps(m, base + i));
        }
        out[r] = _mm512_reduce_add_ps(_mm512_add_ps(a, b));
    }
}

void dot_i8(const int8_t* q, const int8_t* base, size_t rows, size_t d, int32_t* out) {
    for (size_t r = 0; r < rows; ++r, base += d) {
        __m512i a = _mm512_setzero_si512();
        for (size_t i = 0; i < d; i += 32) {
            const __mmask32 m =
                d - i >= 32 ? __mmask32(0xffffffffu) : __mmask32((uint64_t(1) << (d - i)) - 1);
            const __m512i x = _mm512_cvtepi8_epi16(_mm256_maskz_loadu_epi8(m, q + i));
            const __m512i y = _mm512_cvtepi8_epi16(_mm256_maskz_loadu_epi8(m, base + i));
            a = _mm512_add_epi32(a, _mm512_madd_epi16(x, y));
        }
        out[r] = _mm512_reduce_add_epi32(a);
    }
}

void hamming(const uint64_t* q, const uint64_t* base, size_t rows, size_t words, uint32_t* out) {
    const __m512i lut = _mm512_broadcast_i32x4(
        _mm_setr_epi8(0, 1, 1, 2, 1, 2, 2, 3, 1, 2, 2, 3, 2, 3, 3, 4));
    const __m512i low = _mm512_set1_epi8(0x0f);
    for (size_t r = 0; r < rows; ++r, base += words) {
        __m512i acc = _mm512_setzero_si512();
        for (size_t i = 0; i < words; i += 8) {
            const __mmask8 m = words - i >= 8 ? __mmask8(0xff) : __mmask8((1u << (words - i)) - 1);
            const __m512i x = _mm512_xor_si512(_mm512_maskz_loadu_epi64(m, q + i),
                                               _mm512_maskz_loadu_epi64(m, base + i));
            const __m512i c = _mm512_add_epi8(
                _mm512_shuffle_epi8(lut, _mm512_and_si512(x, low)),
                _mm512_shuffle_epi8(lut, _mm512_and_si512(_mm512_srli_epi16(x, 4), low)));
            acc = _mm512_add_epi64(acc, _mm512_sad_epu8(c, _mm512_setzero_si512()));
        }
        out[r] = uint32_t(_mm512_reduce_add_epi64(acc));
    }
}

}  // namespace

const Kernels kAvx512Kernels{f32<false>, f32<true>, dot_i8, hamming};

}  // namespace nvi
