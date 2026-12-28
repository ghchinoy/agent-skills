#!/usr/bin/env python3
"""
lint-walkthrough-artifact.py

Audits zero-dependency interactive-state-walkthrough HTML artifacts for:
  1. Sticky step-nav anchor integrity (href="#step-..." resolves to id="...")
  2. Tab switcher wiring (every aria-controls target resolves to a figure.frame)
  3. Image accessibility & lazy loading (non-empty alt, loading="lazy" after first img)
  4. Zero external CDN dependencies (Google Fonts, unpkg, jsdelivr, cdnjs)
  5. Markdown/LaTeX bleed (`backticks`, raw $...$ math)
  6. Narrative brevity guardrail (warns when a left-column .step-copy body > 90 words)
  7. Native <dialog> lightbox presence
  8. Optional --check-assets (verifies local src paths exist & warns on >5 MB .wav files)
  9. Optional --check-gitignored (verifies scratch artifacts are gitignored)

Usage:
  ./scripts/lint-walkthrough-artifact.py <path/to/walkthrough.html> [--check-assets] [--check-gitignored]
"""

from __future__ import annotations

import argparse
import pathlib
import re
import subprocess
import sys

CDN_RE = re.compile(
    r"https?://(?:fonts\.googleapis\.com|fonts\.gstatic\.com|unpkg\.com|cdn\.jsdelivr\.net|cdnjs\.cloudflare\.com)/",
    re.IGNORECASE,
)
BACKTICK_RE = re.compile(r"`([^`\n]{1,80})`")
INLINE_MATH_RE = re.compile(r"\$(?![0-9]+(?:\.[0-9]+)?\b|[A-Z_]{2,}\b)([^$\n]{1,120})\$")


def strip_script_and_style(html: str) -> str:
    def _blank(m: re.Match[str]) -> str:
        return "\n" * m.group(0).count("\n")

    cleaned = re.sub(r"<style\b[^>]*>.*?</style>", _blank, html, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"<script\b[^>]*>.*?</script>", _blank, cleaned, flags=re.DOTALL | re.IGNORECASE)
    return cleaned


def strip_tags(fragment: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fragment)).strip()


def audit_walkthrough(path: pathlib.Path, check_assets: bool = False, check_gitignored: bool = False) -> int:
    if not path.exists():
        print(f"[FAIL] File not found: {path}", file=sys.stderr)
        return 1

    raw = path.read_text(encoding="utf-8")
    body = strip_script_and_style(raw)
    body_lines = body.splitlines()
    raw_lines = raw.splitlines()

    errors: list[tuple[int, str, str]] = []
    warnings: list[tuple[int, str, str]] = []

    # 1. Zero external CDN dependencies
    for idx, line in enumerate(raw_lines, start=1):
        for m in CDN_RE.finditer(line):
            errors.append((idx, "EXTERNAL_CDN", f"External CDN URL disallowed in zero-dependency artifact: {m.group(0)}"))

    # 2. Markdown / LaTeX bleed
    for idx, line in enumerate(body_lines, start=1):
        for m in BACKTICK_RE.finditer(line):
            errors.append((idx, "MARKDOWN_BACKTICK", f"Stray Markdown backtick `{m.group(1)}` — use <code>"))
        for m in INLINE_MATH_RE.finditer(line):
            errors.append((idx, "INLINE_MATH_$", f"Raw inline math '${m.group(1)}$' — convert to HTML"))

    # 3. Anchor & aria-controls integrity
    defined_ids = set(re.findall(r'\bid=["\']([^"\']+)["\']', body))
    for idx, line in enumerate(body_lines, start=1):
        for m in re.finditer(r'<a\b[^>]*\bhref=["\']#([^"\']+)["\']', line, flags=re.IGNORECASE):
            if m.group(1) not in defined_ids:
                errors.append((idx, "BROKEN_ANCHOR", f"href='#{m.group(1)}' has no matching id"))
        for m in re.finditer(r'\baria-controls=["\']([^"\']+)["\']', line, flags=re.IGNORECASE):
            if m.group(1) not in defined_ids:
                errors.append((idx, "BROKEN_ARIA_CONTROLS", f"aria-controls='{m.group(1)}' has no matching figure id"))

    # 4. Lightbox dialog presence
    if not re.search(r"<dialog\b", body, flags=re.IGNORECASE):
        errors.append((1, "MISSING_DIALOG", "Expected a native <dialog> lightbox element"))

    # 5. Image alt & lazy loading
    img_count = 0
    for idx, line in enumerate(body_lines, start=1):
        for m in re.finditer(r"<img\b([^>]*)>", line, flags=re.IGNORECASE):
            img_count += 1
            attrs = m.group(1)
            alt_m = re.search(r'\balt=["\']([^"\']*)["\']', attrs, flags=re.IGNORECASE)
            if not alt_m or not alt_m.group(1).strip():
                errors.append((idx, "IMG_MISSING_ALT", "<img> must include descriptive non-empty alt text"))
            if img_count > 1 and not re.search(r'\bloading=["\']lazy["\']', attrs, flags=re.IGNORECASE):
                warnings.append((idx, "IMG_EAGER_LOAD", "Add loading='lazy' on non-initial <img> elements"))

    # 6. Narrative brevity budget on .step-copy
    for m in re.finditer(r'<article\b[^>]*class=["\'][^"\']*step-copy[^"\']*["\'][^>]*>(.*?)</article>', body, flags=re.DOTALL | re.IGNORECASE):
        inner = m.group(1)
        without_notice = re.sub(r"<aside\b[^>]*>.*?</aside>", "", inner, flags=re.DOTALL | re.IGNORECASE)
        paragraphs = re.findall(r"<p\b[^>]*>(.*?)</p>", without_notice, flags=re.DOTALL | re.IGNORECASE)
        word_count = sum(len(strip_tags(p).split()) for p in paragraphs)
        if word_count > 90:
            line_no = body[: m.start()].count("\n") + 1
            warnings.append((line_no, "PROSE_BREVITY", f".step-copy body is {word_count} words (recommended <= 65, ceiling 90)"))

    # 7. Optional local asset check
    if check_assets:
        base_dir = path.parent
        for idx, line in enumerate(body_lines, start=1):
            for m in re.finditer(r'<(?:img|source|audio)\b[^>]*\bsrc=["\']([^"\']+)["\']', line, flags=re.IGNORECASE):
                src = m.group(1).strip()
                if src.startswith(("http://", "https://", "data:")):
                    continue
                resolved = (base_dir / src).resolve()
                if not resolved.exists():
                    errors.append((idx, "MISSING_ASSET", f"Local asset not found: {src}"))
                elif resolved.suffix.lower() == ".wav" and resolved.stat().st_size > 5 * 1024 * 1024:
                    warnings.append((idx, "LARGE_WAV_ASSET", f"Uncompressed WAV ({resolved.stat().st_size // (1024*1024)} MB): prefer .m4a/.mp3 for web delivery ({src})"))

    # 8. Optional gitignore check
    if check_gitignored:
        res = subprocess.run(["git", "check-ignore", "-q", str(path)], cwd=path.parent, check=False)
        if res.returncode != 0:
            errors.append((1, "GIT_NOT_IGNORED", f"{path} is not gitignored (--check-gitignored requested)"))

    for line_no, code, msg in warnings:
        print(f"[WARN] {path.name}:{line_no} [{code}] {msg}")
    for line_no, code, msg in errors:
        print(f"[FAIL] {path.name}:{line_no} [{code}] {msg}", file=sys.stderr)

    if errors:
        print(f"\n[FAIL] {len(errors)} error(s), {len(warnings)} warning(s) in {path}", file=sys.stderr)
        return 1
    print(f"[PASS] {path} ({len(warnings)} warning(s))")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint interactive-state-walkthrough HTML artifacts.")
    parser.add_argument("html_file", type=pathlib.Path)
    parser.add_argument("--check-assets", action="store_true", help="Verify relative image/audio assets exist on disk")
    parser.add_argument("--check-gitignored", action="store_true", help="Require target HTML file to be gitignored")
    args = parser.parse_args()
    return audit_walkthrough(args.html_file, check_assets=args.check_assets, check_gitignored=args.check_gitignored)


if __name__ == "__main__":
    raise SystemExit(main())
