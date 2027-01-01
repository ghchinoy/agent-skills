#!/usr/bin/env python3
"""Zero-dependency Flutter UI craft, accessibility & desktop HIG static auditor.

Audits Dart widget trees (`lib/**/*.dart`), macOS `MainMenu.xib`, and optional
compiled macOS `.app` bundles against WCAG 2.1 AA, Material Design 3 Adaptive,
Flutter Accessibility guidelines, and Desktop HIG rules (`FLUI-*`).

Supports human-readable text, JSON, and SARIF 2.1.0 output formats.
"""

from __future__ import annotations

import argparse
import json
import os
import plistlib
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

TOOL_NAME = "audit_flutter_ui"
TOOL_VERSION = "1.0.0"

IGNORE_DIRS = {
    ".git",
    ".dart_tool",
    ".fvm",
    "build",
    "Pods",
    "node_modules",
    "test",
    "integration_test",
    "test_driver",
    "generated",
    "l10n",
}

THEME_FILE_HINTS = ("theme", "color", "palette", "token", "style", "constants")

RULE_DOCS: dict[str, tuple[str, str]] = {
    "FLUI-A11Y-01": (
        "FAIL",
        "Interactive GestureDetector/InkWell wrapping an icon-only child without Semantics label or Tooltip.",
    ),
    "FLUI-A11Y-02": (
        "FAIL",
        "IconButton/MacosIconButton missing tooltip/Semantics label or constrained below 16pt minimum target size.",
    ),
    "FLUI-A11Y-03": (
        "WARN",
        "App defines animations without honoring MediaQuery.disableAnimationsOf or highContrastOf.",
    ),
    "FLUI-CLR-01": (
        "WARN",
        "Unadapted raw Color(0xFF...) or Colors.white/black literal in UI widget outside theme/dynamic color branching.",
    ),
    "FLUI-CLR-02": (
        "FAIL",
        "Statically paired foreground/background Color literals fail WCAG 2.1 AA contrast (< 4.5:1 regular / < 3.0:1 large).",
    ),
    "FLUI-DESK-01": (
        "FAIL",
        "macOS desktop app missing PlatformMenuBar, missing File menu, or exposing dead onSelected: null Edit menu items.",
    ),
    "FLUI-DESK-02": (
        "WARN",
        "macos/Runner/Base.lproj/MainMenu.xib contains default template artifacts (Preferences copy, APP_NAME, or missing minSize).",
    ),
    "FLUI-DESK-03": (
        "WARN",
        "Exposed interactive UI callback contains an unimplemented TODO stub.",
    ),
    "FLUI-INP-01": (
        "WARN",
        "Desktop GestureDetector(onTap:) lacks FocusableActionDetector/Focus for keyboard Tab traversal.",
    ),
    "FLUI-BND-01": (
        "FAIL",
        "Compiled macOS .app bundle missing valid Contents/Info.plist or core identity keys.",
    ),
}


@dataclass
class Finding:
    rule: str
    severity: str  # FAIL or WARN
    file: str
    line: int
    message: str
    remediation: str


def line_at(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def strip_dart(source: str) -> tuple[str, str]:
    """Lexically strip Dart comments and optionally string literals.

    Returns (code_only, code_with_strings), both preserving exact line numbers.
    """
    n = len(source)
    i = 0
    code_only: list[str] = []
    code_with_strings: list[str] = []
    block_depth = 0

    while i < n:
        ch = source[i]
        nxt = source[i + 1] if i + 1 < n else ""

        if block_depth > 0:
            if ch == "/" and nxt == "*":
                block_depth += 1
                code_only.extend([" ", " "])
                code_with_strings.extend([" ", " "])
                i += 2
            elif ch == "*" and nxt == "/":
                block_depth -= 1
                code_only.extend([" ", " "])
                code_with_strings.extend([" ", " "])
                i += 2
            else:
                out = "\n" if ch == "\n" else " "
                code_only.append(out)
                code_with_strings.append(out)
                i += 1
            continue

        # Line comment
        if ch == "/" and nxt == "/":
            while i < n and source[i] != "\n":
                code_only.append(" ")
                code_with_strings.append(" ")
                i += 1
            continue

        # Block comment
        if ch == "/" and nxt == "*":
            block_depth = 1
            code_only.extend([" ", " "])
            code_with_strings.extend([" ", " "])
            i += 2
            continue

        # Raw strings r'...' / r"..." / r'''...''' / r"""..."""
        is_raw = ch == "r" and nxt in ("'", '"') and (i == 0 or not (source[i - 1].isalnum() or source[i - 1] == "_"))
        if is_raw or ch in ("'", '"'):
            raw_prefix = is_raw
            start_i = i
            if raw_prefix:
                code_only.append(" ")
                code_with_strings.append(ch)
                i += 1
                ch = source[i]
            quote = ch
            triple = source[i : i + 3] == quote * 3
            delim = quote * 3 if triple else quote
            dlen = len(delim)
            code_only.extend([" "] * dlen)
            code_with_strings.extend(list(delim))
            i += dlen
            while i < n:
                if not raw_prefix and source[i] == "\\" and i + 1 < n:
                    esc = source[i : i + 2]
                    code_only.extend(["\n" if c == "\n" else " " for c in esc])
                    code_with_strings.extend(list(esc))
                    i += 2
                    continue
                if source[i : i + dlen] == delim:
                    code_only.extend([" "] * dlen)
                    code_with_strings.extend(list(delim))
                    i += dlen
                    break
                c = source[i]
                code_only.append("\n" if c == "\n" else " ")
                code_with_strings.append(c)
                i += 1
            _ = start_i
            continue

        code_only.append(ch)
        code_with_strings.append(ch)
        i += 1

    return "".join(code_only), "".join(code_with_strings)


def extract_balanced(text: str, open_pos: int, open_ch: str = "(", close_ch: str = ")") -> tuple[int, int]:
    """Return (open_pos, close_pos) for balanced delimiters starting at open_pos."""
    if open_pos >= len(text) or text[open_pos] != open_ch:
        return (open_pos, open_pos)
    depth = 0
    for idx in range(open_pos, len(text)):
        c = text[idx]
        if c == open_ch:
            depth += 1
        elif c == close_ch:
            depth -= 1
            if depth == 0:
                return (open_pos, idx)
    return (open_pos, len(text) - 1)


def _linearize(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _contrast_ratio_hex8(hex_a: str, hex_b: str) -> float | None:
    """Compute exact WCAG contrast for two opaque 8-digit Dart hex strings (AARRGGBB)."""
    if len(hex_a) != 8 or len(hex_b) != 8:
        return None
    if hex_a[:2].upper() != "FF" or hex_b[:2].upper() != "FF":
        return None

    def lum(hx: str) -> float:
        r = int(hx[2:4], 16) / 255.0
        g = int(hx[4:6], 16) / 255.0
        b = int(hx[6:8], 16) / 255.0
        return 0.2126 * _linearize(r) + 0.7152 * _linearize(g) + 0.0722 * _linearize(b)

    l1, l2 = lum(hex_a), lum(hex_b)
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return (hi + 0.05) / (lo + 0.05)


def collect_dart_files(root: Path) -> list[Path]:
    lib_dir = root / "lib"
    search_root = lib_dir if lib_dir.is_dir() else root
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(search_root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORE_DIRS and not d.startswith("."))
        for fname in sorted(filenames):
            if fname.endswith(".dart") and not fname.endswith(".g.dart") and not fname.endswith(".freezed.dart"):
                files.append(Path(dirpath) / fname)
    return files


def is_ui_widget_path(rel_path: str) -> bool:
    low = rel_path.lower()
    if any(hint in Path(low).stem for hint in THEME_FILE_HINTS):
        return False
    return any(seg in low.split("/") for seg in ("widgets", "screens", "views", "pages", "components", "ui"))


def find_call_ranges(code: str, names_regex: str) -> list[tuple[int, int]]:
    """Return balanced (call_start, close_paren) spans for matching widget/function calls."""
    ranges: list[tuple[int, int]] = []
    for m in re.finditer(rf"\b(?:{names_regex})\s*\(", code):
        open_pos = m.end() - 1
        _, close_pos = extract_balanced(code, open_pos)
        ranges.append((m.start(), close_pos))
    return ranges


def is_inside_any(pos: int, ranges: list[tuple[int, int]]) -> bool:
    return any(start < pos < end for start, end in ranges)


def check_gesture_and_focus(
    rel_path: str,
    code: str,
    code_str: str,
    has_desktop: bool,
    findings: list[Finding],
) -> None:
    a11y_ranges = find_call_ranges(code, r"Semantics|Tooltip|MacosTooltip")
    focus_ranges = find_call_ranges(code, r"FocusableActionDetector|Focus|Actions")

    pattern = re.compile(r"\b(GestureDetector|InkWell)\s*\(")
    for m in pattern.finditer(code):
        widget = m.group(1)
        open_pos = m.end() - 1
        _, close_pos = extract_balanced(code, open_pos)
        call_code = code[open_pos : close_pos + 1]

        if not re.search(r"\b(onTap|onDoubleTap|onLongPress)\s*:", call_code):
            continue
        # Skip null callbacks (explicitly disabled)
        if re.search(r"\bonTap\s*:\s*null\b", call_code) and not re.search(r"\b(onDoubleTap|onLongPress)\s*:", call_code):
            continue

        line = line_at(code, m.start())

        # FLUI-A11Y-01: icon-only interactive detector without Semantics/Tooltip
        has_icon = bool(re.search(r"\b(Icon|MacosIcon|CupertinoIcon)\s*\(", call_code))
        has_text = bool(re.search(r"\b(Text|RichText|SelectableText|AutoSizeText)\s*\(", call_code))
        has_a11y = (
            is_inside_any(m.start(), a11y_ranges)
            or bool(re.search(r"\b(Semantics|Tooltip|MacosTooltip)\s*\(", call_code))
            or bool(re.search(r"\bsemanticLabel\s*:", call_code))
        )
        if has_icon and not has_text and not has_a11y:
            findings.append(
                Finding(
                    rule="FLUI-A11Y-01",
                    severity="FAIL",
                    file=rel_path,
                    line=line,
                    message=f"Interactive {widget} wraps an icon-only child without Semantics(label:) or Tooltip.",
                    remediation="Wrap with Semantics(button: true, label: '...', excludeSemantics: true) and/or Tooltip/MacosTooltip.",
                )
            )

        # FLUI-INP-01: desktop GestureDetector without keyboard focus support
        if has_desktop and widget == "GestureDetector":
            has_focus = (
                is_inside_any(m.start(), focus_ranges)
                or bool(re.search(r"\b(FocusableActionDetector|Focus|FocusNode|Actions|InkWell)\b", call_code))
            )
            if not has_focus:
                findings.append(
                    Finding(
                        rule="FLUI-INP-01",
                        severity="WARN",
                        file=rel_path,
                        line=line,
                        message="Desktop GestureDetector(onTap:) has no FocusableActionDetector/Focus for keyboard Tab navigation.",
                        remediation="Wrap with FocusableActionDetector binding ActivateIntent (with visible focus indicator) or use a standard button/InkWell.",
                    )
                )


def check_icon_buttons(rel_path: str, code: str, code_str: str, findings: list[Finding]) -> None:
    a11y_ranges = find_call_ranges(code, r"Semantics|Tooltip|MacosTooltip")
    pattern = re.compile(r"\b(IconButton|MacosIconButton)\s*\(")
    for m in pattern.finditer(code):
        widget = m.group(1)
        open_pos = m.end() - 1
        _, close_pos = extract_balanced(code, open_pos)
        call_code = code[open_pos : close_pos + 1]
        call_str = code_str[open_pos : close_pos + 1]
        line = line_at(code, m.start())

        has_tooltip = (
            is_inside_any(m.start(), a11y_ranges)
            or bool(re.search(r"\btooltip\s*:", call_code))
            or bool(re.search(r"\bsemanticLabel\s*:", call_str))
        )
        if not has_tooltip:
            findings.append(
                Finding(
                    rule="FLUI-A11Y-02",
                    severity="FAIL",
                    file=rel_path,
                    line=line,
                    message=f"{widget} has no tooltip or enclosing Semantics/Tooltip label.",
                    remediation="Add tooltip: '...' (for IconButton) or wrap with Semantics(button: true, label: '...', excludeSemantics: true) + MacosTooltip.",
                )
            )

        # Check undersized target constraints (< 16pt)
        m_size = re.search(
            r"\b(?:minWidth|maxWidth|minHeight|maxHeight)\s*:\s*([0-9]+(?:\.[0-9]+)?)\b",
            call_code,
        )
        if m_size:
            val = float(m_size.group(1))
            if 0 < val < 16.0:
                findings.append(
                    Finding(
                        rule="FLUI-A11Y-02",
                        severity="FAIL",
                        file=rel_path,
                        line=line,
                        message=f"{widget} constrains hit target below 16pt minimum ({m_size.group(0)}).",
                        remediation="Use at least 16–24pt hit targets on desktop (and 44–48dp on touch targets).",
                    )
                )


def check_colors_and_contrast(rel_path: str, code: str, findings: list[Finding]) -> None:
    # FLUI-CLR-02: deterministic contrast on statically paired opaque Color(0xFF...) inside Container/DecoratedBox/Chip
    for m in re.finditer(r"\b(Container|DecoratedBox|Chip)\s*\(", code):
        open_pos = m.end() - 1
        _, close_pos = extract_balanced(code, open_pos)
        block = code[open_pos : close_pos + 1]
        if "CupertinoDynamicColor" in block or "Brightness.dark" in block:
            continue
        m_bg = re.search(r"\b(?:backgroundColor|color)\s*:\s*(?:const\s+)?Color\(\s*0x([0-9a-fA-F]{8})\s*\)", block)
        m_ts = re.search(r"\bTextStyle\s*\(", block)
        if not m_bg or not m_ts:
            continue
        _, ts_close = extract_balanced(block, m_ts.end() - 1)
        ts_block = block[m_ts.end() - 1 : ts_close + 1]
        m_fg = re.search(r"\bcolor\s*:\s*(?:const\s+)?Color\(\s*0x([0-9a-fA-F]{8})\s*\)", ts_block)
        if not m_fg:
            continue
        bg_hex = m_bg.group(1).upper()
        fg_hex = m_fg.group(1).upper()
        ratio = _contrast_ratio_hex8(fg_hex, bg_hex)
        if ratio is None:
            continue
        m_fs = re.search(r"\bfontSize\s*:\s*([0-9]+(?:\.[0-9]+)?)", ts_block)
        font_size = float(m_fs.group(1)) if m_fs else 13.0
        required = 3.0 if font_size >= 18.0 else 4.5
        if ratio < required:
            findings.append(
                Finding(
                    rule="FLUI-CLR-02",
                    severity="FAIL",
                    file=rel_path,
                    line=line_at(code, m.start()),
                    message=(
                        f"Static color pair fg 0x{fg_hex} on bg 0x{bg_hex} has contrast {ratio:.2f}:1 "
                        f"(requires >= {required:.1f}:1 WCAG AA at {font_size:g}pt)."
                    ),
                    remediation="Tune foreground/background contrast to >= 4.5:1 using scripts/check_contrast.py and CupertinoDynamicColor or ColorScheme.",
                )
            )

    # FLUI-CLR-01: unadapted hardcoded Color literals inside UI widget/screen files
    if not is_ui_widget_path(rel_path):
        return

    # Collect ranges inside CupertinoDynamicColor.withBrightness(...) so we don't flag adaptive definitions
    adaptive_ranges: list[tuple[int, int]] = []
    for m_dyn in re.finditer(r"\bCupertinoDynamicColor\s*\.\s*withBrightness\s*\(", code):
        adaptive_ranges.append(extract_balanced(code, m_dyn.end() - 1))

    def in_adaptive(pos: int) -> bool:
        return any(s <= pos <= e for s, e in adaptive_ranges)

    flagged_lines: set[int] = set()
    color_pat = re.compile(
        r"\b(?:Color\(\s*0x[fF]{2}[0-9a-fA-F]{6}\s*\)|Colors\.(?:white|black)\b)(?!\s*\.\s*(?:withValues|withAlpha|withOpacity))"
    )
    for m in color_pat.finditer(code):
        if in_adaptive(m.start()):
            continue
        line_no = line_at(code, m.start())
        if line_no in flagged_lines:
            continue
        # Look at surrounding line + 2 lines for dark-mode branching
        line_start = code.rfind("\n", 0, m.start()) + 1
        ctx_start = max(0, line_start - 180)
        ctx_end = min(len(code), m.end() + 140)
        nearby = code[ctx_start:ctx_end]
        if re.search(r"\b(Brightness\.dark|Brightness\.light|isDark|isDarkMode|CupertinoDynamicColor)\b", nearby):
            continue
        flagged_lines.add(line_no)
        findings.append(
            Finding(
                rule="FLUI-CLR-01",
                severity="WARN",
                file=rel_path,
                line=line_no,
                message=f"Hardcoded opaque color literal `{m.group(0)}` in UI widget without dark-mode adaptation.",
                remediation="Use Theme.of(context).colorScheme, a ThemeExtension, or CupertinoDynamicColor.withBrightness(color: ..., darkColor: ...).",
            )
        )


def check_todo_callbacks(rel_path: str, raw_source: str, findings: list[Finding]) -> None:
    pat = re.compile(
        r"\b(?:onPressed|onTap|onSelected)\s*:\s*\([^)]*\)\s*(?:async\s*)?\{\s*"
        r"(?://[^\n]*\bTODO\b[^\n]*|/\*[\s\S]*?\bTODO\b[\s\S]*?\*/)\s*\}",
        re.IGNORECASE,
    )
    for m in pat.finditer(raw_source):
        findings.append(
            Finding(
                rule="FLUI-DESK-03",
                severity="WARN",
                file=rel_path,
                line=line_at(raw_source, m.start()),
                message="Interactive callback is an unimplemented TODO no-op exposed in UI.",
                remediation="Implement the action, disable the control with an explanatory tooltip, or remove it until ready.",
            )
        )


def check_macos_desktop(root: Path, all_code_str: dict[str, str], findings: list[Finding]) -> None:
    macos_dir = root / "macos"
    if not macos_dir.is_dir():
        return

    # FLUI-DESK-01: PlatformMenuBar presence, File menu, and Edit menu onSelected: null
    menu_bar_files = [
        (rel, text) for rel, text in all_code_str.items() if re.search(r"\bPlatformMenuBar\s*\(", text)
    ]
    if not menu_bar_files:
        main_rel = "lib/main.dart" if (root / "lib/main.dart").exists() else "macos"
        findings.append(
            Finding(
                rule="FLUI-DESK-01",
                severity="FAIL",
                file=main_rel,
                line=1,
                message="macOS Flutter target defines no PlatformMenuBar in lib/.",
                remediation="Add a root PlatformMenuBar with App, File, Edit (working text intents), and View menus.",
            )
        )
    else:
        has_file_menu = False
        for rel, text in menu_bar_files:
            if re.search(r"PlatformMenu\s*\([^)]*label\s*:\s*['\"]File['\"]", text, re.DOTALL):
                has_file_menu = True
            for m_edit in re.finditer(r"PlatformMenu\s*\(\s*label\s*:\s*['\"]Edit['\"]", text):
                open_pos = text.find("(", m_edit.start())
                _, close_pos = extract_balanced(text, open_pos)
                edit_block = text[open_pos : close_pos + 1]
                for m_null in re.finditer(r"PlatformMenuItem\s*\([^)]*onSelected\s*:\s*null", edit_block, re.DOTALL):
                    findings.append(
                        Finding(
                            rule="FLUI-DESK-01",
                            severity="FAIL",
                            file=rel,
                            line=line_at(text, open_pos + m_null.start()),
                            message="Edit menu contains a dead PlatformMenuItem with onSelected: null.",
                            remediation="Dispatch Undo/Redo/Cut/Copy/Paste/SelectAll via Actions.maybeInvoke(primaryFocus.context, ...) or PlatformProvidedMenuItem.",
                        )
                    )
        if not has_file_menu:
            first_rel, first_text = menu_bar_files[0]
            m_pmb = re.search(r"\bPlatformMenuBar\s*\(", first_text)
            findings.append(
                Finding(
                    rule="FLUI-DESK-01",
                    severity="FAIL",
                    file=first_rel,
                    line=line_at(first_text, m_pmb.start()) if m_pmb else 1,
                    message="PlatformMenuBar is missing a standard macOS 'File' menu.",
                    remediation="Add PlatformMenu(label: 'File', menus: [...]) exposing primary creation/open/refresh actions.",
                )
            )

    # FLUI-DESK-02: MainMenu.xib template hygiene
    xib_path = macos_dir / "Runner/Base.lproj/MainMenu.xib"
    if xib_path.is_file():
        xib = xib_path.read_text(encoding="utf-8", errors="replace")
        rel_xib = str(xib_path.relative_to(root))
        m_pref = re.search(r'title="Preferences(?:…|\.\.\.)?"', xib)
        if m_pref:
            findings.append(
                Finding(
                    rule="FLUI-DESK-02",
                    severity="WARN",
                    file=rel_xib,
                    line=line_at(xib, m_pref.start()),
                    message='MainMenu.xib still uses legacy "Preferences…" copy instead of macOS "Settings…".',
                    remediation='Rename title="Preferences…" to title="Settings…" in MainMenu.xib.',
                )
            )
        m_app = re.search(r"\bAPP_NAME\b", xib)
        if m_app:
            findings.append(
                Finding(
                    rule="FLUI-DESK-02",
                    severity="WARN",
                    file=rel_xib,
                    line=line_at(xib, m_app.start()),
                    message="MainMenu.xib still contains unedited APP_NAME template placeholder.",
                    remediation="Replace APP_NAME with the actual macOS application display name.",
                )
            )
        m_win = re.search(r"<window\b[^>]*>", xib)
        if m_win and 'key="minSize"' not in xib:
            findings.append(
                Finding(
                    rule="FLUI-DESK-02",
                    severity="WARN",
                    file=rel_xib,
                    line=line_at(xib, m_win.start()),
                    message='MainMenu.xib main <window> does not declare a <size key="minSize" .../> constraint.',
                    remediation='Add <size key="minSize" width="680" height="480"/> (keeping width <= 800pt for macOS Window Tiling).',
                )
            )


def check_bundle(bundle_path: Path, findings: list[Finding]) -> None:
    plist_path = bundle_path / "Contents/Info.plist"
    if not plist_path.is_file():
        findings.append(
            Finding(
                rule="FLUI-BND-01",
                severity="FAIL",
                file=str(plist_path),
                line=1,
                message="Compiled macOS .app bundle is missing Contents/Info.plist.",
                remediation="Rebuild with `flutter build macos --release` and verify macos/Runner/Info.plist.",
            )
        )
        return
    try:
        with plist_path.open("rb") as fh:
            plist = plistlib.load(fh)
    except Exception as exc:  # noqa: BLE001
        findings.append(
            Finding(
                rule="FLUI-BND-01",
                severity="FAIL",
                file=str(plist_path),
                line=1,
                message=f"Unable to parse Contents/Info.plist: {exc}",
                remediation="Fix malformed Info.plist XML and rebuild the macOS bundle.",
            )
        )
        return

    required_keys = ("CFBundleIdentifier", "CFBundleName", "CFBundleExecutable", "CFBundleShortVersionString")
    missing = [k for k in required_keys if not plist.get(k)]
    if missing:
        findings.append(
            Finding(
                rule="FLUI-BND-01",
                severity="FAIL",
                file=str(plist_path),
                line=1,
                message=f"Contents/Info.plist missing core bundle identity key(s): {', '.join(missing)}.",
                remediation="Populate PRODUCT_BUNDLE_IDENTIFIER, PRODUCT_NAME, and version keys in macos/Runner/Configs/AppInfo.xcconfig.",
            )
        )


def audit_project(root: Path, bundle: Path | None = None) -> list[Finding]:
    findings: list[Finding] = []
    dart_files = collect_dart_files(root)
    has_desktop = any((root / d).is_dir() for d in ("macos", "windows", "linux"))

    all_code_str: dict[str, str] = {}
    uses_animations = False
    animation_anchor: tuple[str, int] | None = None
    honors_a11y_media = False

    anim_pat = re.compile(
        r"\b(AnimatedContainer|AnimatedOpacity|AnimatedCrossFade|AnimatedSwitcher|"
        r"AnimatedRotation|AnimatedScale|AnimatedPadding|AnimatedPositioned|AnimationController)\b"
    )
    a11y_media_pat = re.compile(r"\b(disableAnimationsOf|disableAnimations|highContrastOf|highContrast)\b")

    for path in dart_files:
        raw = path.read_text(encoding="utf-8", errors="replace")
        rel = str(path.relative_to(root))
        code, code_str = strip_dart(raw)
        all_code_str[rel] = code_str

        if not uses_animations:
            m_anim = anim_pat.search(code)
            if m_anim:
                uses_animations = True
                animation_anchor = (rel, line_at(code, m_anim.start()))
        if not honors_a11y_media and a11y_media_pat.search(code):
            honors_a11y_media = True

        check_gesture_and_focus(rel, code, code_str, has_desktop, findings)
        check_icon_buttons(rel, code, code_str, findings)
        check_colors_and_contrast(rel, code, findings)
        check_todo_callbacks(rel, raw, findings)

    if uses_animations and not honors_a11y_media and animation_anchor is not None:
        findings.append(
            Finding(
                rule="FLUI-A11Y-03",
                severity="WARN",
                file=animation_anchor[0],
                line=animation_anchor[1],
                message="Animations are used in lib/ without honoring MediaQuery.disableAnimationsOf or highContrastOf.",
                remediation="Add an adaptiveDuration(context, duration) helper returning Duration.zero when MediaQuery.disableAnimationsOf(context) is true.",
            )
        )

    check_macos_desktop(root, all_code_str, findings)
    if bundle is not None:
        check_bundle(bundle, findings)

    findings.sort(key=lambda f: (0 if f.severity == "FAIL" else 1, f.rule, f.file, f.line))
    return findings


def to_sarif(findings: list[Finding]) -> dict[str, Any]:
    rules = [
        {
            "id": rid,
            "shortDescription": {"text": desc},
            "defaultConfiguration": {"level": "error" if sev == "FAIL" else "warning"},
        }
        for rid, (sev, desc) in RULE_DOCS.items()
    ]
    results = [
        {
            "ruleId": f.rule,
            "level": "error" if f.severity == "FAIL" else "warning",
            "message": {"text": f"{f.message} Fix: {f.remediation}"},
            "locations": [
                {
                    "physicalLocation": {
                        "artifactLocation": {"uri": f.file},
                        "region": {"startLine": max(1, f.line)},
                    }
                }
            ],
        }
        for f in findings
    ]
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": TOOL_NAME,
                        "version": TOOL_VERSION,
                        "rules": rules,
                    }
                },
                "results": results,
            }
        ],
    }


def format_text(findings: list[Finding], root: Path) -> str:
    fails = sum(1 for f in findings if f.severity == "FAIL")
    warns = sum(1 for f in findings if f.severity == "WARN")
    lines = [
        f"Flutter UI Craft Audit: {root}",
        f"Summary: {fails} FAIL, {warns} WARN",
    ]
    if not findings:
        lines.append("PASS: No static Flutter UI/accessibility issues detected.")
        return "\n".join(lines)
    lines.append("")
    for f in findings:
        lines.append(f"[{f.severity}] {f.rule} {f.file}:{f.line}")
        lines.append(f"  {f.message}")
        lines.append(f"  Fix: {f.remediation}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Static Flutter UI craft, accessibility & desktop HIG auditor")
    parser.add_argument("path", help="Path to Flutter project root")
    parser.add_argument("--bundle", help="Optional path to compiled macOS .app bundle")
    parser.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    parser.add_argument("--fail-on", choices=("none", "fail", "warn"), default="fail")
    args = parser.parse_args(argv)

    root = Path(args.path).resolve()
    if not root.exists():
        print(f"Error: path does not exist: {root}", file=sys.stderr)
        return 2

    bundle = Path(args.bundle).resolve() if args.bundle else None
    findings = audit_project(root, bundle=bundle)

    if args.format == "json":
        payload = {
            "tool": TOOL_NAME,
            "version": TOOL_VERSION,
            "root": str(root),
            "summary": {
                "fail": sum(1 for f in findings if f.severity == "FAIL"),
                "warn": sum(1 for f in findings if f.severity == "WARN"),
            },
            "findings": [asdict(f) for f in findings],
        }
        print(json.dumps(payload, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(findings), indent=2))
    else:
        print(format_text(findings, root))

    fails = sum(1 for f in findings if f.severity == "FAIL")
    warns = sum(1 for f in findings if f.severity == "WARN")
    if args.fail_on == "fail" and fails > 0:
        return 1
    if args.fail_on == "warn" and (fails > 0 or warns > 0):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
