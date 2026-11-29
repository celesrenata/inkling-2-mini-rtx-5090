#!/usr/bin/env python3
"""P4-4 arithmetic: PCIe bandwidth needed to read historical full-attention KV once per decode window.

Stdlib only; CPU only. Inputs are constants from docs (cited in docs/ws-e-obs-memory.md) and labeled assumptions.
Nothing here is a measurement. Usage:
    kv_tier_arith.py            print the tables (markdown)
    kv_tier_arith.py --selftest check the arithmetic against hand-computed values
"""
import argparse
import sys

VISITS = 8                      # full-attention visits per token (docs/model-contract.md:28)
KV_HEADS = 8                    # docs/model-contract.md:32
# Bytes per position over all 8 visits (docs/kv-kivi.md:37-39, docs/model-contract.md:84).
# fp8: 8 visits x 8 heads x (128 B K + 128 B V). kivi5 includes 4 B/head/position amortized group metadata.
FORMATS = {"fp8": 16384, "kivi5": 10496, "nvfp4": 10240}
CONTEXTS = {"256K": 262144, "512K": 524288, "1M": 1048576}
WINDOWS_MS = (9.0, 12.0)        # the brief's decode window; measured 9.43 / 12.09 ms at 32K / 262K (docs/profile.md:10,22)
# PCIe 4.0 x16: 16 GT/s x 16 lanes x 128/130 / 8 bits = 31.5 GB/s per direction (theoretical, spec arithmetic).
PCIE_THEORETICAL_GBPS = 16e9 * 16 * 128 / 130 / 8 / 1e9
PCIE_ASSUMED_GBPS = 25.0        # ESTIMATE of achievable pinned H2D. Not measured on this host (P4-1 measures it).
HOST_RAM_MEASURED_GBPS = 48.6   # docs/benchmarks.md:23 (host RAM read, measured)


def bytes_per_position_from_parts() -> dict:
    """Rebuild FORMATS from row sizes so the constants cannot drift."""
    per_head_fp8 = 128 + 128                 # K row + V row, 128 dims at 1 B
    per_head_kivi5 = 80 + 4 + 80             # sealed K 80 B + metadata 4 B + V NVFP4 row 80 B
    per_head_nvfp4 = 80 + 80
    return {k: VISITS * KV_HEADS * v for k, v in
            (("fp8", per_head_fp8), ("kivi5", per_head_kivi5), ("nvfp4", per_head_nvfp4))}


def history_bytes(context: int, fmt: str) -> int:
    return context * FORMATS[fmt]


def required_gbps(total_bytes: float, window_ms: float) -> float:
    return total_bytes / (window_ms * 1e-3) / 1e9


def max_fetch_fraction(link_gbps: float, window_ms: float, total_bytes: float) -> float:
    """Share of the history one window can pull over the link if the whole window is available for transfer."""
    return min(1.0, link_gbps * 1e9 * window_ms * 1e-3 / total_bytes)


def render() -> str:
    out = ["| Context | Format | History GiB | GB/s @9 ms | GB/s @12 ms | x of 25 GB/s link @12 ms | Max share fetchable per window @25 GB/s (9 / 12 ms) |",
           "|---|---|---:|---:|---:|---:|---|"]
    for cname, ctx in CONTEXTS.items():
        for fmt in FORMATS:
            b = history_bytes(ctx, fmt)
            r9, r12 = (required_gbps(b, w) for w in WINDOWS_MS)
            f9, f12 = (max_fetch_fraction(PCIE_ASSUMED_GBPS, w, b) for w in WINDOWS_MS)
            out.append(f"| {cname} | {fmt} | {b / 2**30:.2f} | {r9:.0f} | {r12:.0f} | {r12 / PCIE_ASSUMED_GBPS:.1f} | {f9 * 100:.1f}% / {f12 * 100:.1f}% |")
    return "\n".join(out)


def selftest() -> None:
    assert bytes_per_position_from_parts() == FORMATS, bytes_per_position_from_parts()
    assert abs(PCIE_THEORETICAL_GBPS - 31.508) < 0.01, PCIE_THEORETICAL_GBPS
    b = history_bytes(262144, "fp8")
    assert b == 4294967296 and b == 4 * 2**30                    # 262144 x 16384, hand-computed
    assert abs(required_gbps(b, 12.0) - 357.9) < 0.1             # 4294967296 / 0.012 s
    assert abs(required_gbps(b, 9.0) - 477.2) < 0.1
    assert history_bytes(1048576, "fp8") == 16 * 2**30           # docs/model-contract.md:85 (16 GiB fp8 at 1M)
    assert abs(history_bytes(1048576, "nvfp4") / 2**30 - 10.0) < 1e-9
    assert abs(max_fetch_fraction(25.0, 12.0, b) - 0.0698) < 1e-3   # 300 MB / 4.29 GB
    assert max_fetch_fraction(1e9, 12.0, b) == 1.0
    table = render()
    assert table.count("\n") == 2 + 9 - 1 and "1M | nvfp4 | 10.00" in table
    print("selftest ok")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return 0
    print(f"PCIe 4.0 x16 theoretical {PCIE_THEORETICAL_GBPS:.1f} GB/s per direction; assumed achievable {PCIE_ASSUMED_GBPS} GB/s (estimate)")
    print(render())
    return 0


if __name__ == "__main__":
    sys.exit(main())
