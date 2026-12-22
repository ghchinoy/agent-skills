#!/usr/bin/env python3
"""audit_screenshot_metrics.py — Zero-dependency offline PNG visual sanity analyzer.

Decodes 8-bit PNG screenshots (RGB, RGBA, Grayscale, Grayscale+Alpha) using only the
Python standard library (struct + zlib) and computes pixel-grounded composition metrics:
  - Image dimensions and aspect ratio
  - Dark-Mode pure-black flat-inversion ratio (% of pixels with luma <= 5/255)
  - Luminance quantiles (mean, p10, p50, p90) and dynamic range
  - Active-vs-inactive window dimming delta (mean absolute RGB difference)
  - Saturated-pixel ratio (detecting garish over-saturated palettes)

Usage:
  python3 audit_screenshot_metrics.py --light light.png [--dark dark.png] [--inactive inactive.png]
  python3 audit_screenshot_metrics.py --image screen.png
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
import zlib
from pathlib import Path
from typing import Any


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def decode_png_rgb_grid(path: Path, sample_step: int = 4) -> dict[str, Any]:
    """Decode an 8-bit non-interlaced PNG and return a strided RGB pixel sample."""
    data = path.read_bytes()
    if len(data) < 24 or data[:8] != PNG_SIGNATURE:
        raise ValueError(f"{path} is not a valid PNG file")

    pos = 8
    width = height = bit_depth = color_type = interlace = 0
    idat_chunks: list[bytes] = []

    while pos + 8 <= len(data):
        length, ctype = struct.unpack(">I4s", data[pos : pos + 8])
        chunk_data = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _comp, _filt, interlace = struct.unpack(
                ">IIBBBBB", chunk_data
            )
        elif ctype == b"IDAT":
            idat_chunks.append(chunk_data)
        elif ctype == b"IEND":
            break

    if width <= 0 or height <= 0:
        raise ValueError(f"{path}: missing or invalid IHDR")
    if bit_depth != 8 or interlace != 0:
        return {
            "width": width,
            "height": height,
            "decoded": False,
            "note": f"Skipped pixel decode (bit_depth={bit_depth}, interlace={interlace}); header metrics only.",
            "samples": [],
        }

    channels_map = {0: 1, 2: 3, 4: 2, 6: 4}
    if color_type not in channels_map:
        return {
            "width": width,
            "height": height,
            "decoded": False,
            "note": f"Skipped pixel decode for indexed/unsupported PNG color_type={color_type}.",
            "samples": [],
        }

    bpp = channels_map[color_type]
    stride = width * bpp
    raw = zlib.decompress(b"".join(idat_chunks))

    prev_row = bytearray(stride)
    samples: list[tuple[int, int, int]] = []
    offset = 0

    for y in range(height):
        if offset >= len(raw):
            break
        ftype = raw[offset]
        offset += 1
        row = bytearray(raw[offset : offset + stride])
        offset += stride

        if ftype == 1:  # Sub
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif ftype == 2:  # Up
            for i in range(stride):
                row[i] = (row[i] + prev_row[i]) & 0xFF
        elif ftype == 3:  # Average
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((left + prev_row[i]) >> 1)) & 0xFF
        elif ftype == 4:  # Paeth
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                up = prev_row[i]
                up_left = prev_row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + _paeth(left, up, up_left)) & 0xFF

        if y % sample_step == 0:
            for x in range(0, width, sample_step):
                idx = x * bpp
                if color_type == 6:  # RGBA
                    if row[idx + 3] < 200:
                        continue  # Ignore transparent window-shadow fringe
                    samples.append((row[idx], row[idx + 1], row[idx + 2]))
                elif color_type == 2:  # RGB
                    samples.append((row[idx], row[idx + 1], row[idx + 2]))
                elif color_type == 4:  # GA
                    if row[idx + 1] < 200:
                        continue
                    g = row[idx]
                    samples.append((g, g, g))
                else:  # Grayscale
                    g = row[idx]
                    samples.append((g, g, g))

        prev_row = row

    return {
        "width": width,
        "height": height,
        "decoded": True,
        "samples": samples,
    }


def summarize_image(path: Path, sample_step: int = 8) -> dict[str, Any]:
    info = decode_png_rgb_grid(path, sample_step=sample_step)
    res: dict[str, Any] = {
        "path": str(path),
        "dimensions_px": [info["width"], info["height"]],
        "aspect_ratio": round(info["width"] / info["height"], 3) if info["height"] else None,
        "decoded": info["decoded"],
    }
    if not info["decoded"]:
        res["note"] = info.get("note", "")
        return res

    samples = info["samples"]
    if not samples:
        res["note"] = "No opaque pixels sampled."
        return res

    lumas = sorted(0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in samples)
    n = len(lumas)
    pure_black = sum(1 for l in lumas if l <= 5.0)
    pure_white = sum(1 for l in lumas if l >= 250.0)
    high_sat = sum(
        1 for r, g, b in samples if (max(r, g, b) - min(r, g, b)) >= 140 and max(r, g, b) >= 120
    )

    res.update(
        {
            "opaque_samples": n,
            "mean_luma": round(sum(lumas) / n, 1),
            "p10_luma": round(lumas[int(0.10 * (n - 1))], 1),
            "p50_luma": round(lumas[int(0.50 * (n - 1))], 1),
            "p90_luma": round(lumas[int(0.90 * (n - 1))], 1),
            "pure_black_ratio": round(pure_black / n, 4),
            "pure_white_ratio": round(pure_white / n, 4),
            "high_saturation_ratio": round(high_sat / n, 4),
        }
    )
    return res


def compute_dimming_delta(active_path: Path, inactive_path: Path, sample_step: int = 8) -> dict[str, Any]:
    a = decode_png_rgb_grid(active_path, sample_step=sample_step)
    b = decode_png_rgb_grid(inactive_path, sample_step=sample_step)
    if not (a["decoded"] and b["decoded"]):
        return {"computed": False, "note": "One or both PNGs could not be pixel-decoded."}

    sa, sb = a["samples"], b["samples"]
    n = min(len(sa), len(sb))
    if n == 0:
        return {"computed": False, "note": "No overlapping opaque samples."}

    diffs = [
        (abs(sa[i][0] - sb[i][0]) + abs(sa[i][1] - sb[i][1]) + abs(sa[i][2] - sb[i][2])) / 3.0
        for i in range(n)
    ]
    mae = sum(diffs) / n
    changed = sum(1 for d in diffs if d >= 4.0) / n
    return {
        "computed": True,
        "mean_abs_rgb_delta": round(mae, 3),
        "changed_pixel_ratio": round(changed, 4),
        "dimming_detected": mae >= 0.5 and changed >= 0.005,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Offline PNG visual sanity analyzer")
    parser.add_argument("--image", help="Single PNG screenshot to analyze")
    parser.add_argument("--light", help="Light Mode active PNG screenshot")
    parser.add_argument("--dark", help="Dark Mode active PNG screenshot")
    parser.add_argument("--inactive", help="Inactive/unfocused Light Mode PNG screenshot")
    parser.add_argument("--step", type=int, default=8, help="Pixel sampling stride (default: 8)")
    args = parser.parse_args()

    if not any([args.image, args.light, args.dark, args.inactive]):
        parser.error("Provide at least one of --image, --light, --dark, or --inactive")

    report: dict[str, Any] = {"findings": [], "metrics": {}}

    for label, raw_path in [
        ("image", args.image),
        ("light", args.light),
        ("dark", args.dark),
        ("inactive", args.inactive),
    ]:
        if raw_path:
            summary = summarize_image(Path(raw_path), sample_step=max(1, args.step))
            report["metrics"][label] = summary
            if label == "dark" and summary.get("decoded"):
                if summary.get("pure_black_ratio", 0.0) >= 0.35:
                    report["findings"].append(
                        {
                            "axis": "C6",
                            "severity": "WARN",
                            "message": f"Dark Mode has {summary['pure_black_ratio']*100:.1f}% near-pure-black pixels (luma <= 5), suggesting flat #000000 inversion rather than layered dark elevation.",
                        }
                    )
            if summary.get("decoded") and summary.get("high_saturation_ratio", 0.0) >= 0.15:
                report["findings"].append(
                    {
                        "axis": "C6",
                        "severity": "WARN",
                        "message": f"{label} capture has {summary['high_saturation_ratio']*100:.1f}% highly saturated pixels; verify visual restraint and text legibility.",
                    }
                )

    if args.light and args.inactive:
        dim = compute_dimming_delta(Path(args.light), Path(args.inactive), sample_step=max(1, args.step))
        report["metrics"]["active_vs_inactive"] = dim
        if dim.get("computed") and not dim.get("dimming_detected"):
            report["findings"].append(
                {
                    "axis": "C6",
                    "severity": "WARN",
                    "message": f"Minimal pixel delta between active and inactive captures (MAE={dim['mean_abs_rgb_delta']}); verify native inactive-window dimming.",
                }
            )

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
