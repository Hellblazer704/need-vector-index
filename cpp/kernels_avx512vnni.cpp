// AVX-512 VNNI and VPOPCNTDQ kernels (Ice Lake server, Zen 4 and later).
#include <immintrin.h>

#include "kernels.h"

namespace nvi {

void dot_i8_avx512vnni(const int8_t* q, const int8_t* base, size_t rows, size_t d, int32_t* out) {
    for (size_t r = 0; r < rows; ++r, base += d) {
        __m512i a = _mm512_setzero_si512();
        for (size_t i = 0; i < d; i += 64) {
            const __mmask64 m = d - i >= 64 ? ~__mmask64(0) : ((__mmask64(1) << (d - i)) - 1);
            const __m512i x = _mm512_maskz_loadu_epi8(m, q + i);
            const __m512i y = _mm512_maskz_loadu_epi8(m, base + i);
            // No 512-bit sign instruction: negate y where q is negative.
            const __m512i ys =
                _mm512_mask_sub_epi8(y, _mm512_movepi8_mask(x), _mm512_setzero_si512(), y);
            a = _mm512_dpbusd_epi32(a, _mm512_abs_epi8(x), ys);
        }
        out[r] = _mm512_reduce_add_epi32(a);
    }
}

void hamming_avx512vpopcnt(const uint64_t* q, const uint64_t* base, size_t rows, size_t words,
                           uint32_t* out) {
    for (size_t r = 0; r < rows; ++r, base += words) {
        __m512i a = _mm512_setzero_si512();
        for (size_t i = 0; i < words; i += 8) {
            const __mmask8 m = words - i >= 8 ? __mmask8(0xff) : __mmask8((1u << (words - i)) - 1);
            a = _mm512_add_epi64(
                a, _mm512_popcnt_epi64(_mm512_xor_si512(_mm512_maskz_loadu_epi64(m, q + i),
                                                        _mm512_maskz_loadu_epi64(m, base + i))));
        }
        out[r] = uint32_t(_mm512_reduce_add_epi64(a));
    }
}

}  // namespace nvi
