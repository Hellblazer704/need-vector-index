#include <stdexcept>
#include <string>

#include "kernels.h"

#ifdef NVI_X86
#ifdef _MSC_VER
#include <intrin.h>
#else
#include <cpuid.h>
#endif
#endif

namespace nvi {
namespace {

#ifdef NVI_X86
struct Regs {
    unsigned a = 0, b = 0, c = 0, d = 0;
};

Regs cpuid(unsigned leaf, unsigned sub) {
    Regs r;
#ifdef _MSC_VER
    int v[4];
    __cpuidex(v, int(leaf), int(sub));
    r.a = unsigned(v[0]), r.b = unsigned(v[1]), r.c = unsigned(v[2]), r.d = unsigned(v[3]);
#else
    __cpuid_count(leaf, sub, r.a, r.b, r.c, r.d);
#endif
    return r;
}

uint64_t xcr0() {
#ifdef _MSC_VER
    return _xgetbv(0);
#else
    unsigned lo, hi;
    __asm__ volatile("xgetbv" : "=a"(lo), "=d"(hi) : "c"(0));
    return (uint64_t(hi) << 32) | lo;
#endif
}

struct Features {
    bool have[kIsaCount] = {true, false, false, false, false};
    Features() {
        const unsigned max_leaf = cpuid(0, 0).a;
        if (max_leaf < 7) return;
        const Regs l1 = cpuid(1, 0);
        const auto bit = [](unsigned reg, int n) { return ((reg >> n) & 1u) != 0; };
        if (!bit(l1.c, 27)) return;  // OSXSAVE
        const uint64_t os = xcr0();
        const bool os_avx = (os & 0x6) == 0x6, os_avx512 = (os & 0xe6) == 0xe6;
        const Regs l7 = cpuid(7, 0);
        const bool avx2 =
            os_avx && bit(l1.c, 12) && bit(l1.c, 23) && bit(l1.c, 28) && bit(l7.b, 5);
        const bool avx512 = avx2 && os_avx512 && bit(l7.b, 16) && bit(l7.b, 17) && bit(l7.b, 30) &&
                            bit(l7.b, 31);
        have[int(Isa::avx2)] = avx2;
        have[int(Isa::avxvnni)] = avx2 && l7.a >= 1 && bit(cpuid(7, 1).a, 4);
        have[int(Isa::avx512)] = avx512;
        have[int(Isa::avx512vnni)] = avx512 && bit(l7.c, 11) && bit(l7.c, 14);
    }
};
#else
struct Features {
    bool have[kIsaCount] = {true, false, false, false, false};
};
#endif

const Features& features() {
    static const Features f;
    return f;
}

}  // namespace

const char* isa_name(Isa isa) {
    static const char* names[kIsaCount] = {"scalar", "avx2", "avxvnni", "avx512", "avx512vnni"};
    return names[int(isa)];
}

bool isa_supported(Isa isa) { return features().have[int(isa)]; }

Isa best_isa() {
    for (int i = kIsaCount - 1; i > 0; --i)
        if (features().have[i]) return Isa(i);
    return Isa::scalar;
}

const Kernels& kernels(Isa isa) {
    if (!isa_supported(isa))
        throw std::invalid_argument(std::string("this CPU or build does not support ") +
                                    isa_name(isa));
#ifdef NVI_X86
    static const Kernels vnni{kAvx2Kernels.dot_f32, kAvx2Kernels.l2_f32, dot_i8_avxvnni,
                              kAvx2Kernels.hamming};
    static const Kernels vnni512{kAvx512Kernels.dot_f32, kAvx512Kernels.l2_f32, dot_i8_avx512vnni,
                                 hamming_avx512vpopcnt};
    switch (isa) {
        case Isa::avx2: return kAvx2Kernels;
        case Isa::avxvnni: return vnni;
        case Isa::avx512: return kAvx512Kernels;
        case Isa::avx512vnni: return vnni512;
        default: break;
    }
#endif
    return kScalarKernels;
}

}  // namespace nvi
