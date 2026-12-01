// Viper accumulation micro-test, step 3: the kernel's own query quantisation (patch 0066/0067, copied) into T E2M1 terms, the
// mxf4nvf4 MMA over the stored keys of mma_acc_gen.py, against the exact dot of the true fp32 query and the dequantised keys.
#include <cstdio>
#include <cstdint>
#include <vector>
#include <cmath>
#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <cuda_fp8.h>
__device__ __forceinline__ void mma_fp4(float (&acc)[4], const unsigned (&qa)[4], unsigned b0, unsigned b1, unsigned sfa, unsigned sfb) {
    asm volatile(
        "mma.sync.aligned.kind::mxf4nvf4.block_scale.scale_vec::4X.m16n8k64.row.col.f32.e2m1.e2m1.f32.ue4m3 "
        "{%0, %1, %2, %3}, {%4, %5, %6, %7}, {%8, %9}, {%0, %1, %2, %3}, {%10}, {%11, %12}, {%13}, {%11, %12};\n"
        : "+f"(acc[0]), "+f"(acc[1]), "+f"(acc[2]), "+f"(acc[3])
        : "r"(qa[0]), "r"(qa[1]), "r"(qa[2]), "r"(qa[3]), "r"(b0), "r"(b1), "r"(sfa), "h"((unsigned short) 0),
          "h"((unsigned short) 0), "r"(sfb));
}
__device__ __forceinline__ unsigned cvt_e2m1x2_f32(float even, float odd) {
    unsigned short r;
    asm("{\n .reg .b8 t;\n cvt.rn.satfinite.e2m1x2.f32 t, %1, %2;\n cvt.u16.u8 %0, t;\n}" : "=h"(r) : "f"(odd), "f"(even));
    return r & 0xffu;
}
__device__ __forceinline__ float e2m1_nib(unsigned n) {
    const unsigned m = n & 7u;
    const float mag = m < 4u ? 0.5f * (float) m : (1.0f + 0.5f * (float) (m & 1u)) * (float) (1u << ((m >> 1) - 1u));
    return (n & 8u) ? -mag : mag;
}
constexpr int kTile = 16 * 64 + 16 * 8 + 8 * 64 + 8 * 8;
template <int T>
__global__ void run(const uint8_t* ops, const float* q, float* out) {
    __shared__ __align__(16) unsigned char sm[T * 16 * 72];
    const int lane = threadIdx.x, g = lane >> 2, c = lane & 3;
    const uint8_t* A = ops + (size_t) blockIdx.x * kTile;
    const uint8_t* B = A + 16 * 64 + 16 * 8;
    const uint8_t* Bs = B + 8 * 64;
    const float* Q = q + (size_t) blockIdx.x * 16 * 128;
    constexpr int BM = 16;
    for (int idx = lane; idx < 16 * 8; idx += 32) {
        const int i = idx >> 3, blk = idx & 7;
        float x[16];
        for (int e = 0; e < 16; ++e) x[e] = Q[i * 128 + blk * 16 + e];
#pragma unroll
        for (int term = 0; term < T; ++term) {
            unsigned char* const tcode = sm + term * (BM * 72);
            float amax = 0.0f;
            for (int e = 0; e < 16; ++e) amax = fmaxf(amax, fabsf(x[e]));
            const __nv_fp8_storage_t sfq = __nv_cvt_float_to_fp8(amax / 6.0f, __NV_SATFINITE, __NV_E4M3);
            const float sf = float(__half(__nv_cvt_fp8_to_halfraw(sfq, __NV_E4M3)));
            const float inv = sf != 0.0f ? 1.0f / sf : 0.0f;
            uint32_t w[2] = {0u, 0u};
            for (int q4 = 0; q4 < 2; ++q4)
                for (int b = 0; b < 4; ++b) {
                    const unsigned byte = cvt_e2m1x2_f32(x[8 * q4 + 2 * b] * inv, x[8 * q4 + 2 * b + 1] * inv);
                    w[q4] |= byte << (8 * b);
                    x[8 * q4 + 2 * b] -= sf * e2m1_nib(byte & 15u);
                    x[8 * q4 + 2 * b + 1] -= sf * e2m1_nib(byte >> 4);
                }
            *reinterpret_cast<uint2*>(tcode + i * 64 + blk * 8) = make_uint2(w[0], w[1]);
            tcode[BM * 64 + i * 8 + blk] = sfq;
        }
    }
    __syncthreads();
    float acc[4] = {0, 0, 0, 0};
    const int r0 = g, r1 = g + 8;
    for (int ks = 0; ks < 2; ++ks) {
        const unsigned b0 = *reinterpret_cast<const unsigned*>(B + g * 64 + 32 * ks + 4 * c);
        const unsigned b1 = *reinterpret_cast<const unsigned*>(B + g * 64 + 32 * ks + 16 + 4 * c);
        const unsigned sfb = *reinterpret_cast<const unsigned*>(Bs + g * 8 + 4 * ks);
        for (int term = 0; term < T; ++term) {
            const unsigned char* tcode = sm + term * (BM * 72);
            unsigned qa[4];
            qa[0] = *reinterpret_cast<const unsigned*>(tcode + r0 * 64 + 32 * ks + 4 * c);
            qa[2] = *reinterpret_cast<const unsigned*>(tcode + r0 * 64 + 32 * ks + 16 + 4 * c);
            qa[1] = *reinterpret_cast<const unsigned*>(tcode + r1 * 64 + 32 * ks + 4 * c);
            qa[3] = *reinterpret_cast<const unsigned*>(tcode + r1 * 64 + 32 * ks + 16 + 4 * c);
            const int rs = (c & 1) ? r1 : r0;
            const unsigned sfa = *reinterpret_cast<const unsigned*>(tcode + BM * 64 + rs * 8 + 4 * ks);
            mma_fp4(acc, qa, b0, b1, sfa, sfb);
        }
    }
    float* o = out + (size_t) blockIdx.x * 128;
    for (int i = 0; i < 4; ++i) o[(g + 8 * (i >> 1)) * 8 + 2 * c + (i & 1)] = acc[i];
}
template <int T> void go(const uint8_t* d, const float* dq, int tiles, const std::vector<double>& rt, const char* name) {
    float* o; cudaMalloc(&o, (size_t) tiles * 128 * 4);
    run<T><<<tiles, 32>>>(d, dq, o);
    std::vector<float> got((size_t) tiles * 128);
    cudaMemcpy(got.data(), o, got.size() * 4, cudaMemcpyDeviceToHost);
    double e = 0, s = 0, mx = 0, ea = 0;
    for (size_t i = 0; i < got.size(); ++i) { const double d_ = got[i] - rt[i]; e += d_ * d_; s += rt[i] * rt[i]; mx = fmax(mx, fabs(d_)); ea += fabs(d_); }
    printf("%s: logit-dot rel rms %.3e, max abs %.3e, mean abs %.3e (|ref| rms %.3g)\n", name, sqrt(e / s), mx, ea / got.size(), sqrt(s / got.size()));
    cudaFree(o);
}
int main(int argc, char** argv) {
    FILE* f = fopen(argv[1], "rb"); fseek(f, 0, SEEK_END); long n = ftell(f); rewind(f);
    std::vector<uint8_t> ops(n); if (fread(ops.data(), 1, n, f) != (size_t) n) return 1; fclose(f);
    const int tiles = (int) (n / kTile);
    std::vector<float> q((size_t) tiles * 16 * 128);
    f = fopen(argv[2], "rb"); if (fread(q.data(), 4, q.size(), f) != q.size()) return 1; fclose(f);
    std::vector<double> rt((size_t) tiles * 128);
    f = fopen(argv[3], "rb"); if (fread(rt.data(), 8, rt.size(), f) != rt.size()) return 1; fclose(f);
    uint8_t* d; float* dq; cudaMalloc(&d, n); cudaMalloc(&dq, q.size() * 4);
    cudaMemcpy(d, ops.data(), n, cudaMemcpyHostToDevice); cudaMemcpy(dq, q.data(), q.size() * 4, cudaMemcpyHostToDevice);
    go<1>(d, dq, tiles, rt, "1 term ");
    go<2>(d, dq, tiles, rt, "2 terms");
    go<3>(d, dq, tiles, rt, "3 terms");
    go<4>(d, dq, tiles, rt, "4 terms");
    return 0;
}
