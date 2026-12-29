// Distance kernels with runtime CPU dispatch.
//
// Every kernel works on a block of rows so the indirect call is paid once per block, not per row.
// The per-ISA translation units include only this header and <immintrin.h>: pulling std templates
// into a file compiled with -mavx2 can leak AVX code into functions shared with baseline code.
#pragma once
#include <stddef.h>
#include <stdint.h>

namespace nvi {

// out[i] = dot(q, base[i])   (d floats per row)
using DotF32 = void (*)(const float* q, const float* base, size_t rows, size_t d, float* out);
// out[i] = ||q - base[i]||^2
using L2F32 = void (*)(const float* q, const float* base, size_t rows, size_t d, float* out);
// out[i] = dot(q, base[i]); values must be in [-127, 127] and d <= 65536 so int32 cannot overflow
using DotI8 = void (*)(const int8_t* q, const int8_t* base, size_t rows, size_t d, int32_t* out);
// out[i] = popcount(q ^ base[i])   (words uint64 per row)
using Hamming = void (*)(const uint64_t* q, const uint64_t* base, size_t rows, size_t words,
                         uint32_t* out);

struct Kernels {
    DotF32 dot_f32;
    L2F32 l2_f32;
    DotI8 dot_i8;
    Hamming hamming;
};

enum class Isa : int { scalar = 0, avx2 = 1, avxvnni = 2, avx512 = 3, avx512vnni = 4 };
constexpr int kIsaCount = 5;

const char* isa_name(Isa isa);
bool isa_supported(Isa isa);  // compiled in, and supported by both the CPU and the OS
Isa best_isa();
const Kernels& kernels(Isa isa);  // throws std::invalid_argument when unsupported

extern const Kernels kScalarKernels;
#ifdef NVI_X86
extern const Kernels kAvx2Kernels;
extern const Kernels kAvx512Kernels;
void dot_i8_avxvnni(const int8_t*, const int8_t*, size_t, size_t, int32_t*);
void dot_i8_avx512vnni(const int8_t*, const int8_t*, size_t, size_t, int32_t*);
void hamming_avx512vpopcnt(const uint64_t*, const uint64_t*, size_t, size_t, uint32_t*);
#endif

}  // namespace nvi
