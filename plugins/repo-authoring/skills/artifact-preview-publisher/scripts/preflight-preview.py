#!/usr/bin/env python3
"""Preflight privacy, link, and asset auditor for ephemeral HTML artifact previews.

Scans a standalone static HTML artifact directory before deploying to a temporary
public preview URL (e.g. Firebase Hosting preview channel or GCS static prefix).

Checks:
  1. Entrypoint `index.html` exists.
  2. Zero `file://` URIs or local filesystem path leaks (`/Users/`, `/home/`, `C:\\`).
  3. Zero matches for caller-specified `--private-repo` slugs or `--deny-regex` rules.
  4. All relative `src`, `href`, `poster`, and `data-src-*` asset links exist inside
     the artifact directory and do not escape via `../`.
  5. Bundle size budget (warn > 25 MB) and uncompressed media check (`.wav`, `.bmp`).

Exit codes:
  0 — PASS (0 failures; warnings allowed unless `--strict`)
  1 — FAIL (one or more blocking findings)
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

TEXT_EXTS = {".html", ".htm", ".css", ".js", ".mjs", ".json", ".svg"}
UNCOMPRESSED_MEDIA_EXTS = {".wav", ".aiff", ".bmp", ".tiff", ".tif"}

ATTR_RE = re.compile(
    r"""\b(?:src|href|poster|data-src-stereo|data-src-left|data-src-right)\s*=\s*["']([^"']+)["']""",
    re.IGNORECASE,
)

LOCAL_PATH_PATTERNS = [
    ("FILE_URI", re.compile(r"file://", re.IGNORECASE)),
    ("MACOS_USER_PATH", re.compile(r"/Users/[A-Za-z0-9._-]+/")),
    ("LINUX_HOME_PATH", re.compile(r"/home/[A-Za-z0-9._-]+/")),
    ("WINDOWS_USER_PATH", re.compile(r"[A-Za-z]:\\Users\\")),
]


def is_external_or_special(ref: str) -> bool:
    stripped = ref.strip()
    if not stripped or stripped.startswith(("#", "?", "data:", "mailto:", "tel:", "javascript:")):
        return True
    parsed = urlsplit(stripped)
    return parsed.scheme in {"http", "https"} or stripped.startswith("//")


def audit_directory(
    root: Path,
    private_repos: list[str],
    deny_regexes: list[str],
    max_mb: float,
) -> tuple[list[str], list[str]]:
    failures: list[str] = []
    warnings: list[str] = []

    if not root.is_dir():
        return [f"[MISSING_DIR] Artifact directory does not exist: {root}"], warnings

    index_file = root / "index.html"
    if not index_file.is_file():
        failures.append(f"[MISSING_INDEX] Expected entrypoint not found: {index_file}")

    compiled_private = [
        (slug, re.compile(re.escape(slug), re.IGNORECASE)) for slug in private_repos if slug
    ]
    compiled_deny = [(pat, re.compile(pat, re.IGNORECASE)) for pat in deny_regexes if pat]

    total_bytes = 0
    root_resolved = root.resolve()

    for dirpath, _dirnames, filenames in os.walk(root):
        for fname in filenames:
            fpath = Path(dirpath) / fname
            rel = fpath.relative_to(root)
            try:
                size = fpath.stat().st_size
            except OSError as exc:
                failures.append(f"[STAT_ERROR] {rel}: {exc}")
                continue
            total_bytes += size

            ext = fpath.suffix.lower()
            if ext in UNCOMPRESSED_MEDIA_EXTS:
                mb = size / (1024 * 1024)
                warnings.append(
                    f"[UNCOMPRESSED_MEDIA] {rel} ({mb:.1f} MB) — transcode to .m4a or .webp before publishing"
                )
            elif size > 5 * 1024 * 1024:
                mb = size / (1024 * 1024)
                warnings.append(f"[LARGE_ASSET] {rel} ({mb:.1f} MB) exceeds 5 MB single-file recommendation")

            if ext not in TEXT_EXTS:
                continue

            try:
                text = fpath.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                failures.append(f"[READ_ERROR] {rel}: {exc}")
                continue

            for lineno, line in enumerate(text.splitlines(), start=1):
                for code, pat in LOCAL_PATH_PATTERNS:
                    if pat.search(line):
                        failures.append(f"[{code}] {rel}:{lineno}: {line.strip()[:120]}")

                for slug, pat in compiled_private:
                    if pat.search(line):
                        failures.append(
                            f"[PRIVATE_REPO_REF] {rel}:{lineno} matches '{slug}': {line.strip()[:120]}"
                        )

                for raw_pat, pat in compiled_deny:
                    if pat.search(line):
                        failures.append(
                            f"[DENY_PATTERN] {rel}:{lineno} matches /{raw_pat}/: {line.strip()[:120]}"
                        )

            if ext in {".html", ".htm"}:
                for match in ATTR_RE.finditer(text):
                    raw_ref = match.group(1)
                    if is_external_or_special(raw_ref):
                        continue
                    clean_ref = unquote(urlsplit(raw_ref).path)
                    if not clean_ref:
                        continue
                    target = (fpath.parent / clean_ref).resolve()
                    try:
                        target.relative_to(root_resolved)
                    except ValueError:
                        failures.append(f"[ESCAPED_ASSET_LINK] {rel} references outside root: {raw_ref}")
                        continue
                    if not target.exists():
                        failures.append(f"[MISSING_ASSET] {rel} references missing file: {raw_ref}")

    total_mb = total_bytes / (1024 * 1024)
    if total_mb > max_mb:
        warnings.append(
            f"[BUNDLE_SIZE] Total bundle is {total_mb:.1f} MB (recommended <= {max_mb:.0f} MB)"
        )

    return failures, warnings


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit a static HTML artifact directory before deploying a temporary public preview."
    )
    parser.add_argument("artifact_dir", type=Path, help="Directory containing index.html and assets/")
    parser.add_argument(
        "--private-repo",
        action="append",
        default=[],
        help="Private repository name or URL fragment to block (repeatable)",
    )
    parser.add_argument(
        "--deny-regex",
        action="append",
        default=[],
        help="Additional case-insensitive regex pattern to block (repeatable)",
    )
    parser.add_argument(
        "--max-mb",
        type=float,
        default=25.0,
        help="Warn if total bundle size exceeds this threshold in MB (default: 25)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as failures",
    )
    args = parser.parse_args()

    failures, warnings = audit_directory(
        args.artifact_dir,
        private_repos=args.private_repo,
        deny_regexes=args.deny_regex,
        max_mb=args.max_mb,
    )

    for w in warnings:
        print(f"WARN  {w}")
    for f in failures:
        print(f"FAIL  {f}")

    if failures or (args.strict and warnings):
        print(
            f"[FAIL] {args.artifact_dir} ({len(failures)} failure(s), {len(warnings)} warning(s))"
        )
        return 1

    print(f"[PASS] {args.artifact_dir} (0 failure(s), {len(warnings)} warning(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
