# Hardware characterization

Host: the 5090 machine (`esnixi`). Read-only observations on 2026-11-27 around 22:26 UTC. The production `qwen27b.service` was active and owned the GPU the whole time. No GPU, CUDA, sudo or writes were used. Source: the recon host-measurements note.

## Measured

| Item | Command | Result |
|---|---|---|
| Kernel | `uname -r` | 7.3.3 |
| CPU | `lscpu` | AMD Ryzen 9 3900X, 12 cores, 24 threads (`nproc` = 24) |
| Relevant ISA flags | `lscpu \| grep -o "avx2\|avx512[a-z]*\|fma\|bmi2"` | `avx2 bmi2 fma`. No `avx512*`. A second read of `/proc/cpuinfo` (area E) also showed `f16c` and no `avx_vnni`. |
| NUMA | `lscpu` / `/proc/cpuinfo` (area E) | single node 0 |
| RAM | `free -m` | total 128,704 MiB; used 50,727; free 4,077; buff/cache 111,349; available 77,978; shared 36,265. The production service pins a host cache (`STATE_HOST_CACHE=32` GiB). |
| Block devices | `lsblk -o NAME,SIZE,TYPE,MOUNTPOINT,ROTA` | `nvme0n1` 3.6T: p1 2G `/boot`, p2 32G swap, p3 2T `/`, p4 1.6T. `nvme1n1` 3.6T: p1 2G, p2 32G swap, p3 2T, p4 1.6T. No `nvme1n1` partition is mounted. |
| Software RAID | `cat /proc/mdstat` | file absent, no md array |
| Root filesystem | `df -h /` | `/dev/nvme0n1p3` 2.0T, 1.5T used, 515G available (75%) |
| Models filesystem | `df -h /var/lib/vllm`, `findmnt` | `/dev/nvme0n1p4`, btrfs subvolume `@var-lib-vllm`, 3.3T, 2.1T used, 1.2T available. Options `rw,noatime,compress=zstd:1,ssd,discard=async,space_cache=v2` |
| I/O scheduler | `/sys/block/nvme{0,1}n1/queue/scheduler` | `none` selected on both |
| Load | `uptime` | load average 2.17, 2.90, 2.91; up 8 days |
| Sequential read, one file | `dd` with `iflag=direct`, `bs=16M count=128`, nice 19, ionice idle, on a 3.1 GB Qwen NVFP4 safetensors blob | 2,147,483,648 bytes in 0.447 s = 4.8 GB/s |
| NVIDIA driver (from the live Qwen unit, not a fresh query) | `systemctl cat qwen27b.service` | 620.70.06 in `LD_LIBRARY_PATH` |

## Caveats on what was measured

- The 4.8 GB/s figure is one 0.45 s sample of about 2 GiB at the start of one file. On btrfs with `compress=zstd`, `O_DIRECT` reads may go through the buffered path, so the 111 GiB page cache may have inflated it. Treat it as an upper bound, not a cold NVMe number.
- A second `dd` at `skip=256` returned 0 bytes because the file is only 3.1 GB. It is not a measurement.
- Free RAM was only about 4 GiB (4.9 GiB in area E's read) with the Qwen service running. Whether the cache is reclaimable was not tested.
- "Two NVMe drives striped" is false for the current mounts: the model directory is on `nvme0n1`, `nvme1n1` is unmounted, and there is no md array. `btrfs filesystem show` was not run because it needs root, so a multi-device btrfs on `nvme0n1p4` plus another device is not formally excluded.

## Not measured

- PCIe link speed and bandwidth under load. A user note says the idle link reports Gen1, which is probably a power state. The 3900X supports PCIe 4.0. Neither was measured. Needs GPU activity.
- Cold NVMe sequential and random read on either drive. Needs a cache drop (root) or an uncompressed file.
- NVMe striping or any multi-drive read. Not configured.
- Contents of `nvme1n1` partitions (data, or an unmounted btrfs/ZFS member).
- DRAM bandwidth, pinned-memory throughput. Expect dual-channel DDR4, well below the 98 GB/s in Basalt PR #860's Xeon test (inference, not measured).
- GPU clocks, power, free VRAM, and any GPU performance (`nvidia-smi` and CUDA were not run).
- CPU expert throughput on Zen 2 (AVX2 kernels). No measurement exists upstream either. Upstream's `tests/kernels/cpu/avx_bench.cpp` would measure it.
- Network latency and throughput to OmniRoute consumers.
- Whether the model directory read path survives `O_DIRECT` on this filesystem. Basalt PR #835 adds a buffered fallback for `EINVAL`; behavior here is untested.

## Implications that follow from the measurements only

- The CPU supports AVX2 only. Basalt's AVX-512, VBMI and AVX-VNNI expert kernels cannot run, and the AVX2 kernels are the path (`src/kernels/cpu/expert_layout.cpp:42-60`).
- The Nix build must not use `-march=native`, so the binary does not depend on the build machine's CPU (see `architecture-decisions.md`).
- RAM available for spilled experts must be checked with the Qwen service stopped. It cannot be assumed from this snapshot.
