#!/usr/bin/env bash
# profile_xctrace.sh — Headless Instruments CLI profiler wrapper for macOS apps.
#
# Records an Instruments .trace bundle using `xcrun xctrace` and exports a
# table-of-contents XML summary (including hang/hitch/signpost tables when
# available) so developers and agents can verify real launch and frame budgets
# without opening Xcode's GUI.

set -euo pipefail

TEMPLATE="App Launch"
LAUNCH_PATH=""
ATTACH_TARGET=""
DURATION="10s"
OUT_DIR="./xctrace-out"

usage() {
  cat <<'EOF'
Usage:
  profile_xctrace.sh (--launch <App.app|binary> | --attach <PID|Name>) [options]

Options:
  --template <name>   Instruments template: "App Launch" (default), "Time Profiler",
                      "SwiftUI", "Animation Hitches", "Allocations", or "Leaks"
  --launch <path>     Launch and profile a compiled .app bundle or executable
  --attach <target>   Attach to an already-running process ID or app name
  --duration <time>   Recording time limit, e.g. 10s, 30s (default: 10s)
  --out <dir>         Output directory for .trace and toc.xml (default: ./xctrace-out)
  -h, --help          Show this help

Examples:
  ./scripts/profile_xctrace.sh --template "App Launch" --launch ./Build/MyApp.app --duration 8s
  ./scripts/profile_xctrace.sh --template "Time Profiler" --attach MyApp --duration 15s
  ./scripts/profile_xctrace.sh --template "SwiftUI" --attach 12345 --duration 10s
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help)
      usage
      exit 0
      ;;
    --template)
      TEMPLATE="${2:-}"
      shift 2
      ;;
    --launch)
      LAUNCH_PATH="${2:-}"
      shift 2
      ;;
    --attach)
      ATTACH_TARGET="${2:-}"
      shift 2
      ;;
    --duration)
      DURATION="${2:-}"
      shift 2
      ;;
    --out)
      OUT_DIR="${2:-}"
      shift 2
      ;;
    *)
      echo "Error: unknown argument '$1'" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ -z "$LAUNCH_PATH" && -z "$ATTACH_TARGET" ]]; then
  echo "Error: provide either --launch <path> or --attach <PID|Name>." >&2
  usage >&2
  exit 2
fi

if [[ -n "$LAUNCH_PATH" && -n "$ATTACH_TARGET" ]]; then
  echo "Error: --launch and --attach are mutually exclusive." >&2
  exit 2
fi

if ! command -v xcrun >/dev/null 2>&1 || ! xcrun --find xctrace >/dev/null 2>&1; then
  echo "Error: xcrun xctrace not found. Install Xcode and select it with xcode-select." >&2
  exit 2
fi

mkdir -p "$OUT_DIR"
STAMP="$(date +%Y%m%d-%H%M%S)"
SLUG="$(echo "$TEMPLATE" | tr '[:upper:] ' '[:lower:]-' | tr -cd 'a-z0-9-')"
TRACE_PATH="${OUT_DIR}/${SLUG}-${STAMP}.trace"
TOC_PATH="${OUT_DIR}/${SLUG}-${STAMP}-toc.xml"

echo "Recording Instruments trace..."
echo "  Template: $TEMPLATE"
echo "  Duration: $DURATION"
echo "  Output:   $TRACE_PATH"

CMD=(xcrun xctrace record --template "$TEMPLATE" --time-limit "$DURATION" --output "$TRACE_PATH" --no-prompt)
if [[ -n "$LAUNCH_PATH" ]]; then
  CMD+=(--launch -- "$LAUNCH_PATH")
else
  CMD+=(--attach "$ATTACH_TARGET")
fi

"${CMD[@]}"

echo "Exporting trace Table of Contents to $TOC_PATH..."
if xcrun xctrace export --input "$TRACE_PATH" --toc > "$TOC_PATH" 2>/dev/null; then
  python3 - "$TOC_PATH" "$TRACE_PATH" <<'PY'
import sys
import xml.etree.ElementTree as ET

toc_path, trace_path = sys.argv[1], sys.argv[2]
try:
    root = ET.parse(toc_path).getroot()
except Exception as exc:
    print(f"Warning: could not parse TOC XML: {exc}", file=sys.stderr)
    sys.exit(0)

schemas = sorted({t.attrib.get("schema", "") for t in root.findall(".//table") if t.attrib.get("schema")})
print(f"\nTrace recorded: {trace_path}")
print(f"TOC exported:   {toc_path}")
print(f"Schemas ({len(schemas)}): {', '.join(schemas[:20])}")
if len(schemas) > 20:
    print(f"  ... (+{len(schemas) - 20} more)")
print("\nExport a specific table with:")
print(f"  xcrun xctrace export --input \"{trace_path}\" --xpath '/trace-toc/run[@number=\"1\"]/data/table[@schema=\"<schema>\"]'")
PY
else
  echo "Trace recorded at $TRACE_PATH (TOC export skipped or unavailable)."
fi
