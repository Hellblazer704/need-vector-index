// 256-bit VNNI int8 dot product (Alder Lake and later client CPUs, Zen 5).
#include <immintrin.h>

#include "kernels.h"

namespace nvi {

void dot_i8_avxvnni(const int8_t* q, const int8_t* base, size_t rows, size_t d, int32_t* out) {
    for (size_t r = 0; r < rows; ++r, base += d) {
        __m256i a = _mm256_setzero_si256(), b = _mm256_setzero_si256();
        size_t i = 0;
        auto step = [&](__m256i& acc, size_t at) {
            // dpbusd needs unsigned * signed: use |q| * sign(base, q). Safe because -128 is excluded.
            const __m256i x = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(q + at));
            const __m256i y = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(base + at));
            acc = _mm256_dpbusd_avx_epi32(acc, _mm256_abs_epi8(x), _mm256_sign_epi8(y, x));
        };
        for (; i + 64 <= d; i += 64) {
            step(a, i);
            step(b, i + 32);
        }
        for (; i + 32 <= d; i += 32) step(a, i);
        a = _mm256_add_epi32(a, b);
        __m128i x = _mm_add_epi32(_mm256_castsi256_si128(a), _mm256_extracti128_si256(a, 1));
        x = _mm_add_epi32(x, _mm_shuffle_epi32(x, 0x4e));
        int32_t s = _mm_cvtsi128_si32(_mm_add_epi32(x, _mm_shuffle_epi32(x, 0xb1)));
        for (; i < d; ++i) s += int32_t(q[i]) * int32_t(base[i]);
        out[r] = s;
    }
}

}  // namespace nvi
