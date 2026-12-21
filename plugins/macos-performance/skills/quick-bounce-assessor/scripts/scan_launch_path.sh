#!/usr/bin/env bash
# quick-bounce-assessor: backward-compatible wrapper around audit_macos_perf.py
#
# Read-only and advisory by default (exits 0 unless --fail-on fail|warn is passed).
# Usage: scan_launch_path.sh [PROJECT_DIR] [audit_macos_perf.py options...]

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$SCRIPT_DIR/audit_macos_perf.py" "$@"
