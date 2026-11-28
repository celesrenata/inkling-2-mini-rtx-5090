// CPU-only proof for NVFP4 reader generation D (patch 0006): the quad-parallel row sum of attn_nvfp4_d_kernel returns the same
// bits as the warp-per-row sum of attn_mma_kernel (b2) for the 64 probabilities of one chunk.
//   b2:   lane L = key mod 32 holds l = (0 + pr[L]) + pr[L + 32]; then v += shfl_xor(v, m) for m = 16, 8, 4, 2, 1.
//   quad: member m of the row's quad holds keys 4i + m + 32h (i < 8, h < 2): leaf[i] = (0 + pr[4i+m]) + pr[4i+m+32]; the levels
//         xor 16, 8, 4 (bits 2, 1, 0 of i, the lane bits 4, 3, 2) are in registers, xor 2 and xor 1 are the shuffles.
// Build: clang++ -O2 -ffp-contract=off softmax_tree_check.cpp && ./a.out   (prints mismatches=0)
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>

static uint64_t g_state = 0x9e3779b97f4a7c15ull;
static uint64_t next() {
    g_state ^= g_state << 13;
    g_state ^= g_state >> 7;
    g_state ^= g_state << 17;
    return g_state;
}
// a probability-like value: 0 (a masked key), or a mantissa under an exponent from 2^0 down to 2^-24
static float probability() {
    const uint64_t r = next();
    if ((r & 3) == 0) return 0.0f;
    const float mant = 1.0f + (float) ((r >> 8) & 0xFFFFFF) / 16777216.0f;
    return std::ldexp(mant, -(int) ((r >> 40) % 25));
}
static float b2_sum(const float* pr) {
    float v[32];
    for (int L = 0; L < 32; ++L) {
        float l = 0.0f;
        l += pr[L];
        l += pr[L + 32];
        v[L] = l;
    }
    for (int m = 16; m; m >>= 1) {
        float w[32];
        for (int L = 0; L < 32; ++L) w[L] = v[L] + v[L ^ m];
        std::memcpy(v, w, sizeof(v));
    }
    for (int L = 1; L < 32; ++L)
        if (std::memcmp(&v[0], &v[L], 4) != 0) return NAN;   // every lane must hold the same bits
    return v[0];
}
static void quad_sum(const float* pr, float out[4]) {
    float w[4];
    for (int m = 0; m < 4; ++m) {
        float leaf[8];
        for (int i = 0; i < 8; ++i) {
            float l = 0.0f;
            l += pr[4 * i + m];
            l += pr[4 * i + m + 32];
            leaf[i] = l;
        }
        float t[4];
        for (int i = 0; i < 4; ++i) t[i] = leaf[i] + leaf[i + 4];   // xor 16
        const float u0 = t[0] + t[2], u1 = t[1] + t[3];             // xor 8
        w[m] = u0 + u1;                                             // xor 4
    }
    float x[4], y[4];
    for (int m = 0; m < 4; ++m) x[m] = w[m] + w[m ^ 2];             // xor 2
    for (int m = 0; m < 4; ++m) y[m] = x[m] + x[m ^ 1];             // xor 1
    std::memcpy(out, y, sizeof(y));
}
int main() {
    constexpr int kRows = 1000000;
    long mismatches = 0;
    for (int n = 0; n < kRows; ++n) {
        float pr[64];
        for (float& x : pr) x = probability();
        const float want = b2_sum(pr);
        float got[4];
        quad_sum(pr, got);
        for (int m = 0; m < 4; ++m)
            if (std::memcmp(&want, &got[m], 4) != 0) {
                ++mismatches;
                break;
            }
    }
    std::printf("softmax_tree_check: rows=%d mismatches=%ld\n", kRows, mismatches);
    return mismatches == 0 ? 0 : 1;
}
