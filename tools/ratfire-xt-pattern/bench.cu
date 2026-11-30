// RATFIRE: does the routed-expert kernel's weight access pattern cap DRAM efficiency on this card?
// Reads ~E experts' gate_up weights (2304 rows x 1296 B each) in three patterns, timing each:
//   contig : each CTA streams one contiguous 64-row block (82,944 B) with 16 B loads
//   strip  : the expert kernel's order: 18 chunks; in each, 64 rows x 72 B pieces at a 1,296 B row stride (8 B loads)
//   strip16: the same order with 72 B pieces read as 16 B + 8 B loads where aligned (closest to cp.async16 use)
// Every byte is read once; a checksum keeps the loads live.  Build: nvcc -O3 -arch=sm_120a bench.cu -o bench
#include <cstdio>
#include <cstdint>
#include <cuda_runtime.h>

constexpr int kRowB = 1296, kRows = 64, kPiece = 72, kChunks = kRowB / kPiece;   // 18
constexpr int kBlockB = kRows * kRowB;                                             // 82,944

__global__ void contig(const uint4* __restrict__ w, unsigned long long* out) {
    const uint4* b = w + (size_t) blockIdx.x * (kBlockB / 16);
    uint32_t acc = 0;
    for (int i = threadIdx.x; i < kBlockB / 16; i += blockDim.x) { uint4 v = __ldcs(b + i); acc ^= v.x ^ v.y ^ v.z ^ v.w; }
    if (acc == 0x12345678u) atomicAdd(out, 1ull);
}
__global__ void strip(const uint8_t* __restrict__ w, unsigned long long* out) {
    const uint8_t* b = w + (size_t) blockIdx.x * kBlockB;
    uint32_t acc = 0;
    // 64 rows x 9 eight-byte words a chunk = 576 words; 128 threads take 4.5 each
    for (int q = 0; q < kChunks; ++q)
        for (int i = threadIdx.x; i < kRows * (kPiece / 8); i += blockDim.x) {
            const int r = i / (kPiece / 8), j = i % (kPiece / 8);
            const uint2 v = __ldcs(reinterpret_cast<const uint2*>(b + (size_t) r * kRowB + q * kPiece + j * 8));
            acc ^= v.x ^ v.y;
        }
    if (acc == 0x12345678u) atomicAdd(out, 1ull);
}
// strip8 after one bulk L2 prefetch of each half (the 32 gate rows and the 32 up rows are each one contiguous run)
__global__ void strip_pf(const uint8_t* __restrict__ w, unsigned long long* out) {
    const uint8_t* b = w + (size_t) blockIdx.x * kBlockB;
    if (threadIdx.x == 0) {
        asm volatile("cp.async.bulk.prefetch.L2.global [%0], %1;" :: "l"(b), "r"(kBlockB / 2) : "memory");
        asm volatile("cp.async.bulk.prefetch.L2.global [%0], %1;" :: "l"(b + kBlockB / 2), "r"(kBlockB / 2) : "memory");
    }
    uint32_t acc = 0;
    for (int q = 0; q < kChunks; ++q)
        for (int i = threadIdx.x; i < kRows * (kPiece / 8); i += blockDim.x) {
            const int r = i / (kPiece / 8), j = i % (kPiece / 8);
            const uint2 v = __ldcs(reinterpret_cast<const uint2*>(b + (size_t) r * kRowB + q * kPiece + j * 8));
            acc ^= v.x ^ v.y;
        }
    if (acc == 0x12345678u) atomicAdd(out, 1ull);
}
// the strip order with wider pieces (PIECE bytes a row a chunk)
template<int PIECE>
__global__ void strip_w(const uint8_t* __restrict__ w, unsigned long long* out) {
    const uint8_t* b = w + (size_t) blockIdx.x * kBlockB;
    uint32_t acc = 0;
    for (int q = 0; q < kRowB / PIECE; ++q)
        for (int i = threadIdx.x; i < kRows * (PIECE / 8); i += blockDim.x) {
            const int r = i / (PIECE / 8), j = i % (PIECE / 8);
            const uint2 v = __ldcs(reinterpret_cast<const uint2*>(b + (size_t) r * kRowB + q * PIECE + j * 8));
            acc ^= v.x ^ v.y;
        }
    if (acc == 0x12345678u) atomicAdd(out, 1ull);
}
__global__ void contig8(const uint2* __restrict__ w, unsigned long long* out) {
    const uint2* b = w + (size_t) blockIdx.x * (kBlockB / 8);
    uint32_t acc = 0;
    for (int i = threadIdx.x; i < kBlockB / 8; i += blockDim.x) { uint2 v = __ldcs(b + i); acc ^= v.x ^ v.y; }
    if (acc == 0x12345678u) atomicAdd(out, 1ull);
}
__global__ void strip16(const uint8_t* __restrict__ w, unsigned long long* out) {
    const uint8_t* b = w + (size_t) blockIdx.x * kBlockB;
    uint32_t acc = 0;
    // a piece starts 8-aligned; read it as 16 B words from the first 16-aligned byte, plus 8 B at the ends
    for (int q = 0; q < kChunks; ++q)
        for (int r = threadIdx.x; r < kRows; r += blockDim.x) {
            const uint8_t* p = b + (size_t) r * kRowB + q * kPiece;
            int o = 0;
            if (((uintptr_t) p & 15) != 0) { const uint2 v = __ldcs(reinterpret_cast<const uint2*>(p)); acc ^= v.x ^ v.y; o = 8; }
            for (; o + 16 <= kPiece; o += 16) { const uint4 v = __ldcs(reinterpret_cast<const uint4*>(p + o)); acc ^= v.x ^ v.y ^ v.z ^ v.w; }
            if (o < kPiece) { const uint2 v = __ldcs(reinterpret_cast<const uint2*>(p + o)); acc ^= v.x ^ v.y; }
        }
    if (acc == 0x12345678u) atomicAdd(out, 1ull);
}

int main() {
    const int experts = 40, blocks = experts * (2304 / kRows);   // 40 experts x 36 blocks = 1,440 CTAs, 119 MB
    const size_t bytes = (size_t) blocks * kBlockB;
    const size_t pool = bytes * 8;                                // rotate through 8 copies so L2 (96 MB) cannot hold a pass
    uint8_t* w; unsigned long long* out;
    cudaMalloc(&w, pool); cudaMalloc(&out, 8);
    cudaMemset(w, 1, pool); cudaMemset(out, 0, 8);
    int dev; cudaGetDevice(&dev); int clk = 0, bus = 0;
    cudaDeviceGetAttribute(&clk, cudaDevAttrMemoryClockRate, dev); cudaDeviceGetAttribute(&bus, cudaDevAttrGlobalMemoryBusWidth, dev);
    std::printf("bytes a pass %.1f MB, pool %.0f MB, bus %d bit\n", bytes / 1e6, pool / 1e6, bus);
    cudaEvent_t a, b; cudaEventCreate(&a); cudaEventCreate(&b);
    const char* names[] = {"contig16", "strip8", "strip16", "strip8+L2pf", "strip w144", "strip w216", "strip w432", "contig8"};
    for (int k = 0; k < 8; ++k) {
        const char* name = names[k];
        float best = 1e9f;
        for (int rep = 0; rep < 24; ++rep) {
            const uint8_t* src = w + (size_t) (rep % 8) * bytes;
            cudaEventRecord(a);
            if (k == 0) contig<<<blocks, 128>>>(reinterpret_cast<const uint4*>(src), out);
            else if (k == 1) strip<<<blocks, 128>>>(src, out);
            else if (k == 2) strip16<<<blocks, 128>>>(src, out);
            else if (k == 3) strip_pf<<<blocks, 128>>>(src, out);
            else if (k == 4) strip_w<144><<<blocks, 128>>>(src, out);
            else if (k == 5) strip_w<216><<<blocks, 128>>>(src, out);
            else if (k == 6) strip_w<432><<<blocks, 128>>>(src, out);
            else contig8<<<blocks, 128>>>(reinterpret_cast<const uint2*>(src), out);
            cudaEventRecord(b); cudaEventSynchronize(b);
            float ms; cudaEventElapsedTime(&ms, a, b); if (rep >= 8 && ms < best) best = ms;
        }
        std::printf("%-12s %8.1f us  %7.1f GB/s\n", name, best * 1e3, bytes / (best * 1e-3) / 1e9);
    }
    std::printf("err %s\n", cudaGetErrorString(cudaGetLastError()));
    return 0;
}
