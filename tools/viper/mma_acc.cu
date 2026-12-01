// Viper accumulation micro-test, step 2: run the kernel's exact mxf4nvf4 m16n8k64 fragment layout (patch 0066) on the operands
// of mma_acc_gen.py and compare with the exact dot product of the dequantised values.
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <vector>
#include <cmath>
#include <cuda_runtime.h>
__device__ __forceinline__ void mma_fp4(float (&acc)[4], const unsigned (&qa)[4], unsigned b0, unsigned b1, unsigned sfa, unsigned sfb) {
    asm volatile(
        "mma.sync.aligned.kind::mxf4nvf4.block_scale.scale_vec::4X.m16n8k64.row.col.f32.e2m1.e2m1.f32.ue4m3 "
        "{%0, %1, %2, %3}, {%4, %5, %6, %7}, {%8, %9}, {%0, %1, %2, %3}, {%10}, {%11, %12}, {%13}, {%11, %12};\n"
        : "+f"(acc[0]), "+f"(acc[1]), "+f"(acc[2]), "+f"(acc[3])
        : "r"(qa[0]), "r"(qa[1]), "r"(qa[2]), "r"(qa[3]), "r"(b0), "r"(b1), "r"(sfa), "h"((unsigned short) 0),
          "h"((unsigned short) 0), "r"(sfb));
}
constexpr int kTile = 16 * 64 + 16 * 8 + 8 * 64 + 8 * 8;
// out per tile: [step0 16x8][step1 accumulated into the same accumulator 16x8][step1 alone 16x8]
__global__ void run(const uint8_t* ops, float* out) {
    const int lane = threadIdx.x, g = lane >> 2, c = lane & 3;
    const uint8_t* A = ops + (size_t) blockIdx.x * kTile;
    const uint8_t* As = A + 16 * 64;
    const uint8_t* B = As + 16 * 8;
    const uint8_t* Bs = B + 8 * 64;
    float acc[4] = {0, 0, 0, 0}, alone[4] = {0, 0, 0, 0};
    float* o = out + (size_t) blockIdx.x * 3 * 128;
    for (int ks = 0; ks < 2; ++ks) {
        unsigned qa[4];
        qa[0] = *reinterpret_cast<const unsigned*>(A + g * 64 + 32 * ks + 4 * c);
        qa[2] = *reinterpret_cast<const unsigned*>(A + g * 64 + 32 * ks + 16 + 4 * c);
        qa[1] = *reinterpret_cast<const unsigned*>(A + (g + 8) * 64 + 32 * ks + 4 * c);
        qa[3] = *reinterpret_cast<const unsigned*>(A + (g + 8) * 64 + 32 * ks + 16 + 4 * c);
        const int rs = (c & 1) ? g + 8 : g;
        const unsigned sfa = *reinterpret_cast<const unsigned*>(As + rs * 8 + 4 * ks);
        const unsigned b0 = *reinterpret_cast<const unsigned*>(B + g * 64 + 32 * ks + 4 * c);
        const unsigned b1 = *reinterpret_cast<const unsigned*>(B + g * 64 + 32 * ks + 16 + 4 * c);
        const unsigned sfb = *reinterpret_cast<const unsigned*>(Bs + g * 8 + 4 * ks);
        mma_fp4(acc, qa, b0, b1, sfa, sfb);
        if (ks == 0) { for (int i = 0; i < 4; ++i) { o[(g + 8 * (i >> 1)) * 8 + 2 * c + (i & 1)] = acc[i]; } }
        else mma_fp4(alone, qa, b0, b1, sfa, sfb);
    }
    for (int i = 0; i < 4; ++i) {
        o[128 + (g + 8 * (i >> 1)) * 8 + 2 * c + (i & 1)] = acc[i];
        o[256 + (g + 8 * (i >> 1)) * 8 + 2 * c + (i & 1)] = alone[i];
    }
}
int main(int argc, char** argv) {
    FILE* f = fopen(argv[1], "rb"); fseek(f, 0, SEEK_END); long n = ftell(f); rewind(f);
    std::vector<uint8_t> ops(n); fread(ops.data(), 1, n, f); fclose(f);
    const int tiles = (int) (n / kTile);
    std::vector<double> ref((size_t) tiles * 3 * 128);
    f = fopen(argv[2], "rb"); fread(ref.data(), 8, ref.size(), f); fclose(f);
    uint8_t* d; float* o; cudaMalloc(&d, n); cudaMalloc(&o, (size_t) tiles * 3 * 128 * 4);
    cudaMemcpy(d, ops.data(), n, cudaMemcpyHostToDevice);
    run<<<tiles, 32>>>(d, o);
    std::vector<float> got((size_t) tiles * 3 * 128);
    cudaMemcpy(got.data(), o, got.size() * 4, cudaMemcpyDeviceToHost);
    // ref layout per tile: [k 0..63 sum][k 64..127 sum][total]; got: [after step 0][after step 1 accumulated][step 1 alone]
    double e0 = 0, e1 = 0, e2 = 0, s0 = 0, s1 = 0, s2 = 0, mx0 = 0, mx1 = 0, mx2 = 0, scale = 0;
    for (int t = 0; t < tiles; ++t) for (int i = 0; i < 128; ++i) {
        const double r0 = ref[(size_t) t * 384 + i], r1 = ref[(size_t) t * 384 + 128 + i], rt = ref[(size_t) t * 384 + 256 + i];
        const double g0 = got[(size_t) t * 384 + i], g1 = got[(size_t) t * 384 + 128 + i], g2 = got[(size_t) t * 384 + 256 + i];
        const double d0 = g0 - r0, d1 = g1 - rt, d2 = g2 - r1;
        e0 += d0 * d0; e1 += d1 * d1; e2 += d2 * d2; s0 += r0 * r0; s1 += rt * rt; s2 += r1 * r1;
        mx0 = fmax(mx0, fabs(d0)); mx1 = fmax(mx1, fabs(d1)); mx2 = fmax(mx2, fabs(d2)); scale = fmax(scale, fabs(rt));
    }
    printf("tiles %d, max |ref| %.4g\n", tiles, scale);
    printf("step 0 alone       : rel rms %.3e, max abs %.3e\n", sqrt(e0 / s0), mx0);
    printf("step 1 alone       : rel rms %.3e, max abs %.3e\n", sqrt(e2 / s2), mx2);
    printf("steps 0+1 same acc : rel rms %.3e, max abs %.3e\n", sqrt(e1 / s1), mx1);
    return 0;
}
