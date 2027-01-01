#!/usr/bin/env bash
# profile_flutter_trace.sh — Headless Flutter --profile startup & frame-budget tracer.
#
# Records cold-launch metrics (`flutter run --profile --trace-startup`) or driver
# traces (`flutter drive --profile --trace-startup`) and parses Flutter's
# `start_up_info.json` and `timeline_summary.json` against cold-start and
# 60Hz (16.67ms) / 120Hz (8.33ms) P90/P99 frame budgets.

set -euo pipefail

MODE="startup"
PROJECT_DIR="."
DEVICE="macos"
DRIVER_PATH=""
TARGET_PATH=""
SUMMARY_FILE=""
STARTUP_BUDGET_MS="2000"
REFRESH_HZ="60"
FORMAT="text"
FAIL_ON_BUDGET="0"
OUT_DIR=""

usage() {
  cat <<'EOF'
Usage:
  profile_flutter_trace.sh --mode startup [--project <dir>] [--device <id>] [options]
  profile_flutter_trace.sh --mode drive --target <app.dart> --driver <driver.dart> [options]
  profile_flutter_trace.sh --mode summarize --file <start_up_info.json|timeline_summary.json> [options]

Options:
  --mode <name>               startup (default), drive, or summarize
  --project <dir>             Flutter project directory (default: .)
  --device <id>               Flutter device id, e.g. macos, linux, windows (default: macos)
  --target <path>             Target app entrypoint for --mode drive
  --driver <path>             Driver script for --mode drive
  --file <path>               JSON file to parse for --mode summarize
  --startup-budget-ms <num>   Cold-start first-frame budget in ms (default: 2000)
  --refresh-hz <60|120>       Display refresh rate for frame budgets (default: 60 -> 16.67ms)
  --out <dir>                 Optional directory to copy captured JSON trace artifacts
  --format <text|json>        Output format (default: text)
  --fail-on-budget            Exit 1 if startup or P90/P99 frame budgets are exceeded
  -h, --help                  Show this help

Examples:
  ./scripts/profile_flutter_trace.sh --mode startup --project /path/to/app --device macos
  ./scripts/profile_flutter_trace.sh --mode summarize --file build/start_up_info.json --startup-budget-ms 1500
  ./scripts/profile_flutter_trace.sh --mode summarize --file build/timeline_summary.json --refresh-hz 120 --format json
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help)
      usage
      exit 0
      ;;
    --mode)
      MODE="${2:-}"
      shift 2
      ;;
    --project)
      PROJECT_DIR="${2:-}"
      shift 2
      ;;
    --device)
      DEVICE="${2:-}"
      shift 2
      ;;
    --target)
      TARGET_PATH="${2:-}"
      shift 2
      ;;
    --driver)
      DRIVER_PATH="${2:-}"
      shift 2
      ;;
    --file)
      SUMMARY_FILE="${2:-}"
      shift 2
      ;;
    --startup-budget-ms)
      STARTUP_BUDGET_MS="${2:-}"
      shift 2
      ;;
    --refresh-hz)
      REFRESH_HZ="${2:-}"
      shift 2
      ;;
    --out)
      OUT_DIR="${2:-}"
      shift 2
      ;;
    --format)
      FORMAT="${2:-}"
      shift 2
      ;;
    --fail-on-budget)
      FAIL_ON_BUDGET="1"
      shift
      ;;
    *)
      echo "Error: unknown argument '$1'" >&2
      usage >&2
      exit 2
      ;;
  esac
done

summarize_json() {
  local json_file="$1"
  python3 - "$json_file" "$STARTUP_BUDGET_MS" "$REFRESH_HZ" "$FORMAT" "$FAIL_ON_BUDGET" <<'PY'
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
startup_budget_ms = float(sys.argv[2])
refresh_hz = int(sys.argv[3])
fmt = sys.argv[4]
fail_on_budget = sys.argv[5] == "1"

if not path.is_file():
    print(f"Error: trace file not found: {path}", file=sys.stderr)
    sys.exit(2)

data = json.loads(path.read_text(encoding="utf-8"))
frame_budget_ms = round(1000.0 / refresh_hz, 2)
exceeded = []

# Detect start_up_info.json vs timeline_summary.json
is_startup = any(
    k in data
    for k in (
        "timeToFirstFrameMicros",
        "timeToFirstFrameRasterizedMicros",
        "engineEnterTimestampMicros",
    )
)

result = {
    "file": str(path),
    "kind": "startup" if is_startup else "timeline_summary",
    "status": "PASS",
    "exceeded": [],
    "metrics": {},
}

if is_startup:
    def ms(key):
        val = data.get(key)
        return round(val / 1000.0, 2) if isinstance(val, (int, float)) else None

    first_frame_ms = ms("timeToFirstFrameMicros")
    rasterized_ms = ms("timeToFirstFrameRasterizedMicros")
    fw_init_ms = ms("timeToFrameworkInitMicros")
    after_fw_ms = ms("timeAfterFrameworkInitMicros")
    primary_ms = rasterized_ms if rasterized_ms is not None else first_frame_ms

    result["metrics"] = {
        "time_to_framework_init_ms": fw_init_ms,
        "time_to_first_frame_ms": first_frame_ms,
        "time_to_first_frame_rasterized_ms": rasterized_ms,
        "time_after_framework_init_ms": after_fw_ms,
        "startup_budget_ms": startup_budget_ms,
    }
    if primary_ms is not None and primary_ms > startup_budget_ms:
        exceeded.append(
            f"First frame ({primary_ms:.2f} ms) exceeds startup budget ({startup_budget_ms:.2f} ms)"
        )
else:
    avg_build = data.get("average_frame_build_time_millis")
    p90_build = data.get("90th_percentile_frame_build_time_millis")
    p99_build = data.get("99th_percentile_frame_build_time_millis")
    avg_raster = data.get("average_frame_rasterizer_time_millis")
    p90_raster = data.get("90th_percentile_frame_rasterizer_time_millis")
    p99_raster = data.get("99th_percentile_frame_rasterizer_time_millis")
    missed_build = data.get("missed_frame_build_budget_count", 0)
    missed_raster = data.get("missed_frame_rasterizer_budget_count", 0)

    result["metrics"] = {
        "refresh_hz": refresh_hz,
        "frame_budget_ms": frame_budget_ms,
        "average_frame_build_ms": avg_build,
        "p90_frame_build_ms": p90_build,
        "p99_frame_build_ms": p99_build,
        "average_frame_raster_ms": avg_raster,
        "p90_frame_raster_ms": p90_raster,
        "p99_frame_raster_ms": p99_raster,
        "missed_frame_build_budget_count": missed_build,
        "missed_frame_raster_budget_count": missed_raster,
    }
    for label, val in (
        ("P90 UI build", p90_build),
        ("P99 UI build", p99_build),
        ("P90 Raster", p90_raster),
        ("P99 Raster", p99_raster),
    ):
        if isinstance(val, (int, float)) and val > frame_budget_ms:
            exceeded.append(f"{label} ({val:.2f} ms) exceeds {refresh_hz}Hz budget ({frame_budget_ms:.2f} ms)")

result["exceeded"] = exceeded
if exceeded:
    result["status"] = "FAIL"

if fmt == "json":
    print(json.dumps(result, indent=2))
else:
    print(f"Flutter Profile Trace Summary ({result['kind']}): {path}")
    print(f"Status: {result['status']}")
    for k, v in result["metrics"].items():
        if v is not None:
            print(f"  {k}: {v}")
    if exceeded:
        print("Budget Violations:")
        for item in exceeded:
            print(f"  - {item}")

if fail_on_budget and exceeded:
    sys.exit(1)
PY
}

case "$MODE" in
  summarize)
    if [[ -z "$SUMMARY_FILE" ]]; then
      echo "Error: --mode summarize requires --file <path>." >&2
      exit 2
    fi
    summarize_json "$SUMMARY_FILE"
    ;;

  startup)
    if ! command -v flutter >/dev/null 2>&1; then
      echo "Error: flutter CLI not found on PATH." >&2
      exit 2
    fi
    cd "$PROJECT_DIR"
    STARTUP_JSON="build/start_up_info.json"
    rm -f "$STARTUP_JSON"
    echo "Recording Flutter --profile --trace-startup on device '$DEVICE'..." >&2
    flutter run --profile --trace-startup -d "$DEVICE" >&2
    if [[ ! -f "$STARTUP_JSON" ]]; then
      echo "Error: expected $STARTUP_JSON after flutter run --trace-startup, but file was not created." >&2
      exit 1
    fi
    if [[ -n "$OUT_DIR" ]]; then
      mkdir -p "$OUT_DIR"
      STAMP="$(date +%Y%m%d-%H%M%S)"
      cp -f "$STARTUP_JSON" "${OUT_DIR}/start_up_info-${STAMP}.json"
    fi
    summarize_json "$STARTUP_JSON"
    ;;

  drive)
    if ! command -v flutter >/dev/null 2>&1; then
      echo "Error: flutter CLI not found on PATH." >&2
      exit 2
    fi
    if [[ -z "$TARGET_PATH" || -z "$DRIVER_PATH" ]]; then
      echo "Error: --mode drive requires both --target <app.dart> and --driver <driver.dart>." >&2
      exit 2
    fi
    cd "$PROJECT_DIR"
    rm -f build/start_up_info.json
    echo "Running Flutter driver --profile --trace-startup on device '$DEVICE'..." >&2
    flutter drive --profile --trace-startup --driver="$DRIVER_PATH" --target="$TARGET_PATH" -d "$DEVICE" >&2
    if [[ -f build/start_up_info.json ]]; then
      summarize_json build/start_up_info.json
    fi
    while IFS= read -r summary_json; do
      [ -f "$summary_json" ] && summarize_json "$summary_json"
    done < <(find build -maxdepth 2 -name '*summary*.json' 2>/dev/null | sort)
    ;;

  *)
    echo "Error: unsupported --mode '$MODE' (expected startup, drive, or summarize)." >&2
    exit 2
    ;;
esac
