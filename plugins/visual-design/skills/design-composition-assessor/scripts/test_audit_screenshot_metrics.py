#!/usr/bin/env python3
"""Unit tests for audit_screenshot_metrics.py."""

import struct
import tempfile
import unittest
import zlib
from pathlib import Path

from audit_screenshot_metrics import compute_dimming_delta, summarize_image


def write_solid_rgb_png(path: Path, width: int, height: int, rgb: tuple[int, int, int]) -> None:
    def chunk(ctype: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(ctype + payload) & 0xFFFFFFFF
        return struct.pack(">I4s", len(payload), ctype) + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    row = bytes([0] + list(rgb) * width)
    idat = zlib.compress(row * height)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    path.write_bytes(data)


class AuditScreenshotMetricsTests(unittest.TestCase):
    def test_pure_black_dark_mode_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "flat_black.png"
            write_solid_rgb_png(p, 32, 24, (2, 2, 2))
            res = summarize_image(p, sample_step=2)
            self.assertTrue(res["decoded"])
            self.assertEqual(res["dimensions_px"], [32, 24])
            self.assertEqual(res["pure_black_ratio"], 1.0)

    def test_layered_dark_elevation_not_flagged_pure_black(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "elevated_dark.png"
            write_solid_rgb_png(p, 32, 24, (30, 32, 36))
            res = summarize_image(p, sample_step=2)
            self.assertTrue(res["decoded"])
            self.assertEqual(res["pure_black_ratio"], 0.0)
            self.assertGreater(res["mean_luma"], 25.0)

    def test_active_vs_inactive_dimming_delta(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            active = Path(tmp) / "active.png"
            inactive = Path(tmp) / "inactive.png"
            same = Path(tmp) / "same.png"
            write_solid_rgb_png(active, 32, 24, (40, 120, 240))
            write_solid_rgb_png(inactive, 32, 24, (140, 140, 140))
            write_solid_rgb_png(same, 32, 24, (40, 120, 240))

            diff_res = compute_dimming_delta(active, inactive, sample_step=2)
            self.assertTrue(diff_res["computed"])
            self.assertTrue(diff_res["dimming_detected"])

            same_res = compute_dimming_delta(active, same, sample_step=2)
            self.assertTrue(same_res["computed"])
            self.assertFalse(same_res["dimming_detected"])


if __name__ == "__main__":
    unittest.main()
