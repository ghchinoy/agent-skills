#!/usr/bin/env python3
"""Unit tests for profile_flutter_trace.sh summarize mode."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "profile_flutter_trace.sh"


class ProfileFlutterTraceTests(unittest.TestCase):
    def test_summarize_startup_pass_and_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "start_up_info.json"
            p.write_text(
                json.dumps(
                    {
                        "engineEnterTimestampMicros": 1000000,
                        "timeToFrameworkInitMicros": 420000,
                        "timeToFirstFrameMicros": 810000,
                        "timeToFirstFrameRasterizedMicros": 890000,
                        "timeAfterFrameworkInitMicros": 390000,
                    }
                ),
                encoding="utf-8",
            )
            ok = subprocess.run(
                [str(SCRIPT), "--mode", "summarize", "--file", str(p), "--startup-budget-ms", "1500", "--format", "json", "--fail-on-budget"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            payload = json.loads(ok.stdout)
            self.assertEqual(payload["status"], "PASS")
            self.assertEqual(payload["metrics"]["time_to_first_frame_rasterized_ms"], 890.0)

            bad = subprocess.run(
                [str(SCRIPT), "--mode", "summarize", "--file", str(p), "--startup-budget-ms", "500", "--format", "json", "--fail-on-budget"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(bad.returncode, 1)
            self.assertEqual(json.loads(bad.stdout)["status"], "FAIL")

    def test_summarize_timeline_60hz_and_120hz(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "timeline_summary.json"
            p.write_text(
                json.dumps(
                    {
                        "average_frame_build_time_millis": 4.2,
                        "90th_percentile_frame_build_time_millis": 9.8,
                        "99th_percentile_frame_build_time_millis": 12.1,
                        "average_frame_rasterizer_time_millis": 3.5,
                        "90th_percentile_frame_rasterizer_time_millis": 6.4,
                        "99th_percentile_frame_rasterizer_time_millis": 10.5,
                        "missed_frame_build_budget_count": 0,
                        "missed_frame_rasterizer_budget_count": 0,
                    }
                ),
                encoding="utf-8",
            )
            # Passes 60Hz (16.67ms)
            r60 = subprocess.run(
                [str(SCRIPT), "--mode", "summarize", "--file", str(p), "--refresh-hz", "60", "--format", "json", "--fail-on-budget"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r60.returncode, 0, r60.stderr)
            self.assertEqual(json.loads(r60.stdout)["status"], "PASS")

            # Fails 120Hz (8.33ms)
            r120 = subprocess.run(
                [str(SCRIPT), "--mode", "summarize", "--file", str(p), "--refresh-hz", "120", "--format", "json", "--fail-on-budget"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r120.returncode, 1)
            payload = json.loads(r120.stdout)
            self.assertEqual(payload["status"], "FAIL")
            self.assertGreaterEqual(len(payload["exceeded"]), 2)


if __name__ == "__main__":
    unittest.main()
