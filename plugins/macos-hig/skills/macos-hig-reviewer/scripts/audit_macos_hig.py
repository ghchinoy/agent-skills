#!/usr/bin/env python3
"""Zero-dependency macOS HIG static Swift & compiled .app bundle validator.

Audits macOS Swift/SwiftUI/AppKit source trees and built .app bundles against
Apple's macOS Human Interface Guidelines (including macOS 26+ Liquid Glass,
standard scenes, Menu Bar completeness, accessibility, and bundle metadata).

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

TOOL_NAME = "audit_macos_hig"
TOOL_VERSION = "2.2.0"

IGNORE_DIRS = {
    ".git",
    ".build",
    ".swiftpm",
    "DerivedData",
    "Pods",
    "Carthage",
    "node_modules",
    "dist",
    "build",
    "Tests",
    "UITests",
    "Snapshots",
}

RULE_DOCS: dict[str, tuple[str, str]] = {
    "GLS-01": ("FAIL", "Liquid Glass (.glassEffect) must not be applied inside content-layer containers (List, ScrollView, Table, ForEach)."),
    "GLS-02": ("WARN", "Sibling or nested .glassEffect() views should be grouped inside a single GlassEffectContainer without stacking glass on glass."),
    "GLS-03": ("WARN", "Opaque toolbar/sidebar background overrides interfere with macOS 26+ Liquid Glass translucency and scroll edge effects."),
    "SCN-01": ("FAIL", "iOS-only UIKit or navigation APIs found in macOS target code."),
    "SCN-02": ("WARN", "Deprecated NavigationView used; prefer NavigationSplitView or NavigationStack on macOS."),
    "SCN-03": ("WARN", "@AppStorage user preferences declared without a standard Settings { ... } scene."),
    "SCN-04": ("WARN", "NavigationSplitView missing SidebarCommands() or .inspector(isPresented:) missing InspectorCommands() in Menu Bar commands."),
    "SCN-05": ("WARN", "TabView inside Settings scene is unbound (missing selection: binding backed by @AppStorage for tab persistence)."),
    "SCN-06": ("WARN", "Standalone SwiftPM .executableTarget macOS SwiftUI App lacks NSApp.setActivationPolicy(.regular) in applicationDidFinishLaunching."),
    "MEN-01": ("FAIL", "macOS App lacks Menu Bar command definitions (.commands, CommandGroup, CommandMenu, or AppKit NSMenu/MainMenu)."),
    "MEN-02": ("WARN", "Legacy 'Preferences' UI copy used instead of macOS 'Settings' terminology."),
    "MEN-03": ("WARN", "CommandMenu/CommandGroup uses conditional if/else hiding lifecycle commands instead of keeping both visible with .disabled(...)."),
    "WIN-01": ("WARN", "Primary WindowGroup appears non-resizable or artificially fixed-size."),
    "WIN-02": ("WARN", "Primary WindowGroup sets minWidth > 800pt or non-tiling resizability, blocking macOS half-screen Window Tiling on 13-16in displays."),
    "A11Y-01": ("FAIL", "Icon-only Button missing .accessibilityLabel(...) for VoiceOver."),
    "A11Y-02": ("WARN", "Interactive .onTapGesture without button accessibility trait, or unbalanced NSCursor.push() inside .onHover."),
    "A11Y-03": ("WARN", "Animations used across project without referencing accessibilityReduceMotion."),
    "CLR-01": ("WARN", "Hardcoded color literal (Color.white, Color.black, or raw RGB) used instead of semantic system colors."),
    "TYP-01": ("WARN", "Fixed .font(.system(size: ...)) used instead of semantic text styles (.body, .headline, etc.)."),
    "INP-01": ("WARN", "Deprecated .cornerRadius(...) modifier used; prefer .clipShape(.rect(cornerRadius:)) or RoundedRectangle(style: .continuous)."),
    "BND-01": ("FAIL", "Compiled .app bundle missing valid Contents/Info.plist or core bundle identity keys."),
    "BND-02": ("WARN", "Compiled .app bundle missing recommended macOS desktop Info.plist metadata."),
    "BND-03": ("WARN", "Compiled .app bundle missing declared icon key or icon assets (Assets.car, .icns, or Icon Composer .icon)."),
    "BND-04": ("WARN", "Compiled .app bundle has empty or uneven Contents/Resources/*.lproj localization bundles."),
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


def strip_swift(source: str) -> tuple[str, str]:
    """Lexically strip Swift comments (including nested /* */) and optionally strings.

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

        # Block comment start
        if ch == "/" and nxt == "*":
            block_depth = 1
            code_only.extend([" ", " "])
            code_with_strings.extend([" ", " "])
            i += 2
            continue

        # Raw string delimiter count: #*"..."#*
        if ch == "#":
            j = i
            while j < n and source[j] == "#":
                j += 1
            if j < n and source[j] == '"':
                hashes = j - i
                is_multiline = source[j : j + 3] == '"""'
                delim_len = 3 if is_multiline else 1
                end_marker = ('"""' if is_multiline else '"') + ("#" * hashes)
                # Emit opening delimiter
                opening = source[i : j + delim_len]
                code_with_strings.append(opening)
                code_only.append('"' + " " * (len(opening) - 1))
                i = j + delim_len
                while i < n:
                    if source.startswith(end_marker, i):
                        code_with_strings.append(end_marker)
                        code_only.append(" " * (len(end_marker) - 1) + '"')
                        i += len(end_marker)
                        break
                    c = source[i]
                    code_with_strings.append(c)
                    code_only.append("\n" if c == "\n" else " ")
                    i += 1
                continue

        # Standard or multiline string literal
        if ch == '"':
            is_multiline = source[i : i + 3] == '"""'
            if is_multiline:
                code_with_strings.append('"""')
                code_only.append('"  ')
                i += 3
                while i < n:
                    if source[i] == "\\" and i + 1 < n:
                        c1, c2 = source[i], source[i + 1]
                        code_with_strings.extend([c1, c2])
                        code_only.extend(["\n" if c1 == "\n" else " ", "\n" if c2 == "\n" else " "])
                        i += 2
                        continue
                    if source[i : i + 3] == '"""':
                        code_with_strings.append('"""')
                        code_only.append('  "')
                        i += 3
                        break
                    c = source[i]
                    code_with_strings.append(c)
                    code_only.append("\n" if c == "\n" else " ")
                    i += 1
            else:
                code_with_strings.append('"')
                code_only.append('"')
                i += 1
                while i < n:
                    c = source[i]
                    if c == "\\" and i + 1 < n:
                        c2 = source[i + 1]
                        code_with_strings.extend([c, c2])
                        code_only.extend([" ", "\n" if c2 == "\n" else " "])
                        i += 2
                        continue
                    if c == '"':
                        code_with_strings.append('"')
                        code_only.append('"')
                        i += 1
                        break
                    code_with_strings.append(c)
                    code_only.append("\n" if c == "\n" else " ")
                    i += 1
            continue

        code_only.append(ch)
        code_with_strings.append(ch)
        i += 1

    return "".join(code_only), "".join(code_with_strings)


def mask_non_macos_blocks(text: str) -> str:
    """Replace lines inside `#if os(iOS)` / `#if !os(macOS)` branches with spaces.

    Preserves line count so cross-platform SwiftUI files don't trigger macOS false positives.
    """
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    # Stack entries: (is_non_macos_branch, saw_else)
    stack: list[list[bool]] = []

    non_macos_if = re.compile(
        r"^\s*#if\s+(?:os\((?:iOS|tvOS|watchOS|visionOS)\)|!os\(macOS\)|targetEnvironment\(macCatalyst\))(?:\s|$)"
    )
    any_if = re.compile(r"^\s*#if\b")
    else_re = re.compile(r"^\s*#else\b")
    elseif_re = re.compile(r"^\s*#elseif\b")
    elseif_macos_re = re.compile(r"^\s*#elseif\s+os\(macOS\)(?:\s|$)")
    endif_re = re.compile(r"^\s*#endif\b")

    for line in lines:
        if non_macos_if.match(line):
            stack.append([True, False])
            out.append(line)
            continue
        if any_if.match(line):
            stack.append([False, False])
            out.append(line)
            continue
        if elseif_re.match(line) and stack:
            if elseif_macos_re.match(line):
                stack[-1][0] = False
            elif non_macos_if.match(line.replace("#elseif", "#if", 1)):
                stack[-1][0] = True
            else:
                stack[-1][0] = False
            out.append(line)
            continue
        if else_re.match(line) and stack:
            stack[-1][0] = not stack[-1][0] if stack[-1][0] else False
            stack[-1][1] = True
            out.append(line)
            continue
        if endif_re.match(line) and stack:
            stack.pop()
            out.append(line)
            continue

        if any(entry[0] for entry in stack):
            out.append("\n" if line.endswith("\n") else "")
        else:
            out.append(line)

    return "".join(out)


def find_matching_brace(text: str, open_idx: int) -> int:
    """Return index of matching '}' for '{' at open_idx, or -1 if unbalanced."""
    depth = 0
    for idx in range(open_idx, len(text)):
        c = text[idx]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return idx
    return -1


def find_call_blocks(text: str, pattern: str) -> list[tuple[int, int, int]]:
    """Find constructs like `List(...) { ... }` returning (match_start, open_brace, close_brace)."""
    results: list[tuple[int, int, int]] = []
    for m in re.finditer(pattern, text):
        pos = m.end()
        # Skip optional parenthesized argument list before trailing closure '{'
        while pos < len(text) and text[pos] in " \t\r\n":
            pos += 1
        if pos < len(text) and text[pos] == "(":
            pdepth = 0
            while pos < len(text):
                if text[pos] == "(":
                    pdepth += 1
                elif text[pos] == ")":
                    pdepth -= 1
                    if pdepth == 0:
                        pos += 1
                        break
                pos += 1
            while pos < len(text) and text[pos] in " \t\r\n":
                pos += 1
        if pos < len(text) and text[pos] == "{":
            close_idx = find_matching_brace(text, pos)
            if close_idx != -1:
                results.append((m.start(), pos, close_idx))
    return results


def is_test_swift_file(path: Path) -> bool:
    name = path.name
    return name.endswith("Tests.swift") or name.endswith("UITests.swift") or name.endswith("Mock.swift")


def collect_swift_files(root: Path) -> list[Path]:
    if root.is_file():
        return [root] if root.suffix == ".swift" else []
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            d for d in dirnames
            if d not in IGNORE_DIRS and not d.endswith(".app") and not d.endswith(".xcodeproj") and not d.endswith(".xcworkspace")
        ]
        for fname in sorted(filenames):
            if fname.endswith(".swift"):
                p = Path(dirpath) / fname
                if not is_test_swift_file(p):
                    files.append(p)
    return files


def scan_swift_file(
    path: Path,
    rel_path: str,
    findings: list[Finding],
    project_signals: dict[str, Any],
) -> None:
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return

    code_only_raw, code_with_strings_raw = strip_swift(raw)
    code_only = mask_non_macos_blocks(code_only_raw)
    code_with_strings = mask_non_macos_blocks(code_with_strings_raw)

    # Track project-wide signals
    if re.search(r"@main\b[\s\S]{0,120}\bApp\b", code_only):
        project_signals["has_swiftui_app"] = True
        project_signals.setdefault("app_file", (rel_path, line_at(code_only, re.search(r"@main\b", code_only).start())))
    if re.search(
        r"\.commands\s*\{|\bCommandMenu\s*\(|\bCommandGroup\s*\(|\bSidebarCommands\s*\(|\bToolbarCommands\s*\(|\bInspectorCommands\s*\(|\bNSMenu\b|\bNSStatusItem\b",
        code_only,
    ):
        project_signals["has_menubar_commands"] = True
    if re.search(r"@AppStorage\s*\(", code_only):
        m = re.search(r"@AppStorage\s*\(", code_only)
        project_signals["has_app_storage"] = True
        project_signals.setdefault("app_storage_loc", (rel_path, line_at(code_only, m.start())))
    if re.search(r"\bSettings\s*\{|\bSettingsLink\b|showSettingsWindow", code_only):
        project_signals["has_settings_scene"] = True
    if re.search(r"\bwithAnimation\s*[\(\{]|\.animation\s*\(", code_only):
        m = re.search(r"\bwithAnimation\s*[\(\{]|\.animation\s*\(", code_only)
        project_signals["has_animation"] = True
        project_signals.setdefault("animation_loc", (rel_path, line_at(code_only, m.start())))
    if "accessibilityReduceMotion" in code_only:
        project_signals["has_reduce_motion"] = True
    if re.search(r"\bUtilityWindow\s*\(", code_only):
        m = re.search(r"\bUtilityWindow\s*\(", code_only)
        project_signals["has_utility_window"] = True
        project_signals.setdefault("utility_window_loc", (rel_path, line_at(code_only, m.start())))
    if re.search(r"\bNavigationSplitView\b", code_only):
        m = re.search(r"\bNavigationSplitView\b", code_only)
        project_signals["has_split_view"] = True
        project_signals.setdefault("split_view_loc", (rel_path, line_at(code_only, m.start())))
    if re.search(r"\bSidebarCommands\s*\(", code_only):
        project_signals["has_sidebar_commands"] = True
    if re.search(r"\.inspector\s*\(\s*isPresented\s*:", code_only):
        m = re.search(r"\.inspector\s*\(\s*isPresented\s*:", code_only)
        project_signals["has_inspector"] = True
        project_signals.setdefault("inspector_loc", (rel_path, line_at(code_only, m.start())))
    if re.search(r"\bInspectorCommands\s*\(", code_only):
        project_signals["has_inspector_commands"] = True
    if re.search(r"\bsetActivationPolicy\s*\(\s*\.regular\s*\)", code_only):
        project_signals["has_app_delegate_activation"] = True

    # --- GLS-01: .glassEffect inside content-layer containers ----------------
    content_blocks = find_call_blocks(code_only, r"\b(?:List|ScrollView|Table|ForEach)\b")
    overlay_blocks = find_call_blocks(code_only, r"\.(?:toolbar|overlay|safeAreaInset)\b")

    def inside_any(offset: int, blocks: list[tuple[int, int, int]]) -> bool:
        return any(open_i < offset < close_i for _, open_i, close_i in blocks)

    glass_offsets = [m.start() for m in re.finditer(r"\.glassEffect\s*\(", code_only)]
    flagged_gls01: set[int] = set()
    for off in glass_offsets:
        if inside_any(off, content_blocks) and not inside_any(off, overlay_blocks):
            flagged_gls01.add(off)
            findings.append(
                Finding(
                    rule="GLS-01",
                    severity="FAIL",
                    file=rel_path,
                    line=line_at(code_only, off),
                    message=".glassEffect() applied inside a content-layer container (List/ScrollView/Table/ForEach).",
                    remediation="Reserve Liquid Glass for the navigation/control layer (sidebars, toolbars, floating bars). Use standard materials or semantic surfaces for content rows.",
                )
            )

    # --- GLS-02: Multiple sibling/nested .glassEffect without GlassEffectContainer ---
    glass_containers = find_call_blocks(code_only, r"\bGlassEffectContainer\b")
    uncontained_glass = [off for off in glass_offsets if off not in flagged_gls01 and not inside_any(off, glass_containers)]
    if len(uncontained_glass) >= 2:
        findings.append(
            Finding(
                rule="GLS-02",
                severity="WARN",
                file=rel_path,
                line=line_at(code_only, uncontained_glass[0]),
                message=f"{len(uncontained_glass)} .glassEffect() modifiers found without a wrapping GlassEffectContainer.",
                remediation="Wrap adjacent or morphing Liquid Glass controls in GlassEffectContainer and never nest glass on glass.",
            )
        )

    # Check direct glass-on-glass nesting (a block that has .glassEffect attached to it also containing .glassEffect)
    for _, open_i, close_i in find_call_blocks(code_only, r"\b(?:VStack|HStack|ZStack|Group)\b"):
        after_close = code_only[close_i + 1 : close_i + 120]
        if re.match(r"[\s\S]{0,60}\.glassEffect\s*\(", after_close):
            inner = code_only[open_i:close_i]
            inner_glass = re.search(r"\.glassEffect\s*\(", inner)
            if inner_glass:
                findings.append(
                    Finding(
                        rule="GLS-02",
                        severity="FAIL",
                        file=rel_path,
                        line=line_at(code_only, open_i + inner_glass.start()),
                        message="Nested glass-on-glass: .glassEffect() used inside a container that also applies .glassEffect().",
                        remediation="Remove the inner or outer .glassEffect(); glass cannot cleanly sample other glass.",
                    )
                )

    # --- GLS-03: Opaque toolbar/sidebar background overrides -----------------
    for m in re.finditer(r"\.toolbarBackground\s*\(\s*\.visible\b", code_only):
        findings.append(
            Finding(
                rule="GLS-03",
                severity="WARN",
                file=rel_path,
                line=line_at(code_only, m.start()),
                message="Explicit .toolbarBackground(.visible) may override automatic Liquid Glass toolbar and scroll edge effects.",
                remediation="Allow the system to manage toolbar material automatically unless a strong contrast exception requires a custom background.",
            )
        )

    # --- SCN-01: iOS-only / UIKit APIs in macOS code -------------------------
    ios_patterns = [
        (r"\bimport\s+UIKit\b", "import UIKit"),
        (r"\.navigationBarTitleDisplayMode\s*\(", ".navigationBarTitleDisplayMode(...)"),
        (r"\.navigationBarTitle\s*\(", ".navigationBarTitle(...)"),
        (r"\.navigationBarItems\s*\(", ".navigationBarItems(...)"),
        (r"\.tabViewStyle\s*\(\s*\.page\b", ".tabViewStyle(.page)"),
        (r"\bUIScreen\.main\b", "UIScreen.main"),
        (r"\bUIApplication\.shared\b", "UIApplication.shared"),
    ]
    for pat, label in ios_patterns:
        for m in re.finditer(pat, code_only):
            findings.append(
                Finding(
                    rule="SCN-01",
                    severity="FAIL",
                    file=rel_path,
                    line=line_at(code_only, m.start()),
                    message=f"iOS-only API `{label}` used in macOS target code.",
                    remediation="Replace with native macOS SwiftUI/AppKit equivalents (e.g., NavigationSplitView, .toolbar, NSScreen, NSApplication) or guard inside `#if os(iOS)`.",
                )
            )

    # --- SCN-02: Deprecated NavigationView -----------------------------------
    for m in re.finditer(r"\bNavigationView\s*\{", code_only):
        findings.append(
            Finding(
                rule="SCN-02",
                severity="WARN",
                file=rel_path,
                line=line_at(code_only, m.start()),
                message="Deprecated `NavigationView` used.",
                remediation="Migrate to `NavigationSplitView` for multi-column macOS layouts or `NavigationStack` for linear drill-down inside a detail pane.",
            )
        )

    # --- MEN-02: Legacy "Preferences" UI copy --------------------------------
    for m in re.finditer(
        r'\b(?:Button|Text|CommandMenu|Window|WindowGroup|Menu|Label)\s*\(\s*"[^"]*\bPreferences\b[^"]*"',
        code_with_strings,
    ):
        findings.append(
            Finding(
                rule="MEN-02",
                severity="WARN",
                file=rel_path,
                line=line_at(code_with_strings, m.start()),
                message="UI copy uses legacy 'Preferences' terminology.",
                remediation="Use 'Settings' (macOS 13+ HIG convention) and expose configuration via the standard SwiftUI `Settings { ... }` scene (⌘,).",
            )
        )

    # --- MEN-03: Conditional if/else hiding commands inside CommandMenu ------
    for _, cm_open, cm_close in find_call_blocks(code_only, r"\b(?:CommandMenu|CommandGroup)\b"):
        cm_body = code_only[cm_open:cm_close]
        if_else_m = re.search(r"\bif\b[\s\S]{0,240}\bButton\b[\s\S]{0,240}\}\s*else\s*\{[\s\S]{0,240}\bButton\b", cm_body)
        if if_else_m:
            findings.append(
                Finding(
                    rule="MEN-03",
                    severity="WARN",
                    file=rel_path,
                    line=line_at(code_only, cm_open + if_else_m.start()),
                    message="CommandMenu/CommandGroup hides commands behind `if/else` instead of keeping items visible and using `.disabled(...)`.",
                    remediation="Per macOS HIG, keep lifecycle Menu Bar commands (e.g., Load/Unload, Start/Stop) consistently visible and toggle availability via `.disabled(...)`.",
                )
            )

    # --- SCN-05: Unbound TabView inside Settings scene -----------------------
    for _, st_open, st_close in find_call_blocks(code_only, r"\bSettings\b"):
        st_body = code_only[st_open:st_close]
        unbound_tab = re.search(r"\bTabView\s*\{", st_body)
        if unbound_tab:
            findings.append(
                Finding(
                    rule="SCN-05",
                    severity="WARN",
                    file=rel_path,
                    line=line_at(code_only, st_open + unbound_tab.start()),
                    message="Unbound `TabView { ... }` inside `Settings` scene does not persist the selected tab across launches.",
                    remediation="Bind `TabView(selection: $selectedTab)` to an `@AppStorage` property so macOS restores the user's last Settings pane.",
                )
            )

    # --- WIN-01 & WIN-02: Non-resizable or half-screen-tiling-blocking WindowGroup ---
    for _, open_i, close_i in find_call_blocks(code_only, r"\bWindowGroup\b"):
        body = code_only[open_i:close_i]
        has_fixed_wh = re.search(r"\.frame\s*\([^)]*\bwidth\s*:[^)]*\bheight\s*:", body)
        has_min = re.search(r"\bminWidth\s*:|\bminHeight\s*:", body)
        if has_fixed_wh and ".fixedSize(" in body and not has_min:
            findings.append(
                Finding(
                    rule="WIN-01",
                    severity="WARN",
                    file=rel_path,
                    line=line_at(code_only, open_i + has_fixed_wh.start()),
                    message="Primary WindowGroup combines fixed width/height with .fixedSize(), preventing user resizing.",
                    remediation="Use .frame(minWidth: ..., minHeight: ...), .defaultSize(width:height:), and .windowResizability(.contentMinSize) on primary workspace windows.",
                )
            )

        # WIN-02: minWidth > 800pt or .windowResizability(.contentSize) blocking half-screen tiling
        for mw in re.finditer(r"\bminWidth\s*:\s*([0-9]+(?:\.[0-9]+)?)", body):
            if float(mw.group(1)) > 800.0:
                findings.append(
                    Finding(
                        rule="WIN-02",
                        severity="WARN",
                        file=rel_path,
                        line=line_at(code_only, open_i + mw.start()),
                        message=f"Primary WindowGroup sets `minWidth: {mw.group(1)}` (> 800pt), blocking macOS half-screen Window Tiling on 13-16in displays.",
                        remediation="Keep `minWidth <= 800` (e.g., 640-720pt) and pair `.defaultSize(width:height:)` with `.windowResizability(.contentMinSize)`.",
                    )
                )
        tail_scene = code_only[close_i + 1 : close_i + 200]
        cs_m = re.search(r"\.windowResizability\s*\(\s*\.contentSize\s*\)", tail_scene)
        if cs_m:
            findings.append(
                Finding(
                    rule="WIN-02",
                    severity="WARN",
                    file=rel_path,
                    line=line_at(code_only, close_i + 1 + cs_m.start()),
                    message="Primary WindowGroup uses `.windowResizability(.contentSize)`, which can prevent half-screen macOS Window Tiling.",
                    remediation="Use `.windowResizability(.contentMinSize)` on primary resizable workspace windows (reserve `.contentSize` for compact utility/Settings windows).",
                )
            )

    # --- A11Y-01: Icon-only Button missing .accessibilityLabel ---------------
    # Pattern A: Button(...) { Image(systemName: ...) }
    # Pattern B: Button { ... } label: { Image(systemName: ...) }
    for m in re.finditer(r"\bButton\b", code_only):
        # Scan ahead to inspect button label closure and immediate modifier chain
        pos = m.end()
        # Capture up to the closing brace of the button expression
        window = code_only[m.start() : m.start() + 600]
        label_match = re.search(r"label\s*:\s*\{", window)
        open_brace_rel: int | None = None
        if label_match:
            open_brace_rel = label_match.end() - 1
        else:
            # Skip optional (...) args if present
            p = pos
            while p < len(code_only) and code_only[p] in " \t\r\n":
                p += 1
            if p < len(code_only) and code_only[p] == "(":
                # If Button("Title", ...) uses string/key first argument, it already has a text label
                arg_start = p
                pdepth = 0
                while p < len(code_only):
                    if code_only[p] == "(":
                        pdepth += 1
                    elif code_only[p] == ")":
                        pdepth -= 1
                        if pdepth == 0:
                            p += 1
                            break
                    p += 1
                arg_slice = code_only[arg_start:p]
                if '"' in arg_slice or "systemImage:" in arg_slice:
                    continue
                while p < len(code_only) and code_only[p] in " \t\r\n":
                    p += 1
                if p < len(code_only) and code_only[p] == "{":
                    open_brace_rel = p - m.start()

        if open_brace_rel is None:
            continue
        abs_open = m.start() + open_brace_rel
        abs_close = find_matching_brace(code_only, abs_open)
        if abs_close == -1:
            continue
        label_body = code_only[abs_open:abs_close]
        if re.search(r"\bImage\s*\(\s*systemName\s*:", label_body) and not re.search(
            r"\b(?:Text|Label)\s*\(", label_body
        ):
            # Inspect chained modifiers immediately following the closing brace
            tail = code_only[abs_close + 1 : abs_close + 320]
            # Stop at next statement / closing brace of enclosing container
            chain_end = len(tail)
            for idx, ch in enumerate(tail):
                if ch == "}":
                    chain_end = idx
                    break
            chain = tail[:chain_end]
            if ".accessibilityLabel(" not in chain:
                findings.append(
                    Finding(
                        rule="A11Y-01",
                        severity="FAIL",
                        file=rel_path,
                        line=line_at(code_only, m.start()),
                        message="Icon-only Button using Image(systemName:) is missing .accessibilityLabel(...).",
                        remediation="Add `.accessibilityLabel(\"...\")` (and `.help(\"...\")` for a macOS toolbar tooltip), or use `Label(\"Title\", systemImage: ...)` with `.labelStyle(.iconOnly)`.",
                    )
                )

    # --- A11Y-02: .onTapGesture without traits & NSCursor.push in .onHover ---
    for m in re.finditer(r"\.onTapGesture\b", code_only):
        tail = code_only[m.start() : m.start() + 300]
        if ".accessibilityAddTraits(" not in tail:
            findings.append(
                Finding(
                    rule="A11Y-02",
                    severity="WARN",
                    file=rel_path,
                    line=line_at(code_only, m.start()),
                    message=".onTapGesture used without .accessibilityAddTraits(.isButton) or native Button semantics.",
                    remediation="Prefer `Button` (automatic Full Keyboard Access focus, VoiceOver role, and touch support), or add `.focusable()` + `.accessibilityAddTraits(.isButton)`.",
                )
            )

    for _, open_i, close_i in find_call_blocks(code_only, r"\.onHover\b"):
        body = code_only[open_i:close_i]
        push_m = re.search(r"\bNSCursor\.[A-Za-z_]+\.push\s*\(", body)
        if push_m:
            findings.append(
                Finding(
                    rule="A11Y-02",
                    severity="WARN",
                    file=rel_path,
                    line=line_at(code_only, open_i + push_m.start()),
                    message="NSCursor.push() inside .onHover can leak stuck cursors if the view disappears while hovered.",
                    remediation="Use SwiftUI `.pointerStyle(_:)` on macOS 15+, or manage cursor state via NSTrackingArea / onDisappear cleanup.",
                )
            )

    # --- CLR-01: Hardcoded structural color literals & low-contrast system badge pairs ---
    for m in re.finditer(
        r"(?:\b(?:Color\.(?:white|black)\b|Color\s*\(\s*(?:red|srgbRed)\s*:|NSColor\s*\(\s*(?:srgbRed|calibratedRed|deviceRed)\s*:)|\.(?:foregroundStyle|foregroundColor|background)\s*\(\s*\.(?:white|black)\b)",
        code_only,
    ):
        nearby = code_only[max(0, m.start() - 120) : min(len(code_only), m.end() + 160)]
        system_badge_note = ""
        if ".white" in m.group(0) and re.search(r"\.(?:orange|green|yellow)\b", nearby):
            system_badge_note = " Note: white text on Apple system .orange (#FF9500 -> 2.20:1) or .green (#34C759 -> 2.22:1) fails WCAG AA (4.5:1); verify with `check_contrast.py --fg white --bg apple-orange` and use a darkened accessible fill or tinted-background + dark-label style."
        findings.append(
            Finding(
                rule="CLR-01",
                severity="WARN",
                file=rel_path,
                line=line_at(code_only, m.start()),
                message=f"Hardcoded color `{m.group(0).strip()}` does not adapt to Dark Mode or Increase Contrast.",
                remediation=f"Prefer semantic colors (.primary, .secondary, .accentColor, Color(nsColor: .windowBackgroundColor), Color(nsColor: .controlBackgroundColor)) or named Asset Catalog colors.{system_badge_note}",
            )
        )

    # --- TYP-01: Fixed .font(.system(size: ...)) or NSFont.systemFont(ofSize:) ---
    for m in re.finditer(
        r"(?:\.font\s*\(\s*\.system\s*\(\s*size\s*:|\bNSFont\.(?:monospacedSystemFont|systemFont)\s*\(\s*ofSize\s*:)",
        code_only,
    ):
        findings.append(
            Finding(
                rule="TYP-01",
                severity="WARN",
                file=rel_path,
                line=line_at(code_only, m.start()),
                message=f"Fixed font size `{m.group(0).strip()}` bypasses semantic macOS text styles and text-size scaling.",
                remediation="Use semantic text styles (.largeTitle, .title, .headline, .body, .callout, .footnote, .caption) paired with `.dynamicTypeSize(...)` presets for Cmd+/Cmd- desktop reading zoom (see `macos-hig-foundations/references/AccessibilityAndFocus.swift`).",
            )
        )

    # --- INP-01: Deprecated .cornerRadius(...) -------------------------------
    for m in re.finditer(r"\.cornerRadius\s*\(", code_only):
        findings.append(
            Finding(
                rule="INP-01",
                severity="WARN",
                file=rel_path,
                line=line_at(code_only, m.start()),
                message="Deprecated `.cornerRadius(...)` modifier used.",
                remediation="Replace with `.clipShape(.rect(cornerRadius: ...))` or `RoundedRectangle(cornerRadius: ..., style: .continuous)`.",
            )
        )


def check_appkit_menu_files(root: Path) -> bool:
    if not root.is_dir():
        return False
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS and not d.endswith(".app")]
        for fname in filenames:
            if fname in ("MainMenu.xib", "Main.storyboard"):
                return True
    return False


def scan_app_bundle(bundle_path: Path, findings: list[Finding]) -> None:
    """Inspect a compiled macOS .app bundle for HIG & desktop packaging compliance."""
    rel_bundle = str(bundle_path)
    contents = bundle_path / "Contents"
    info_plist_path = contents / "Info.plist"
    resources = contents / "Resources"

    if not info_plist_path.is_file():
        findings.append(
            Finding(
                rule="BND-01",
                severity="FAIL",
                file=rel_bundle,
                line=0,
                message="Compiled .app bundle is missing Contents/Info.plist.",
                remediation="Ensure the macOS app target generates and embeds a valid Info.plist inside Contents/.",
            )
        )
        return

    try:
        with info_plist_path.open("rb") as fh:
            plist = plistlib.load(fh)
    except Exception as exc:
        findings.append(
            Finding(
                rule="BND-01",
                severity="FAIL",
                file=str(info_plist_path),
                line=0,
                message=f"Failed to parse Contents/Info.plist: {exc}",
                remediation="Validate Info.plist syntax using `plutil -lint`.",
            )
        )
        return

    # BND-01: Core identity keys
    required_keys = ["CFBundleIdentifier", "CFBundleShortVersionString"]
    missing_core = [k for k in required_keys if not plist.get(k)]
    if not (plist.get("CFBundleName") or plist.get("CFBundleDisplayName")):
        missing_core.append("CFBundleName/CFBundleDisplayName")
    if missing_core:
        findings.append(
            Finding(
                rule="BND-01",
                severity="FAIL",
                file=str(info_plist_path),
                line=0,
                message=f"Info.plist missing core bundle identity keys: {', '.join(missing_core)}.",
                remediation="Populate CFBundleIdentifier, CFBundleName/CFBundleDisplayName, and CFBundleShortVersionString.",
            )
        )

    # BND-02: Recommended macOS desktop metadata keys
    recommended = [
        "LSApplicationCategoryType",
        "NSHumanReadableCopyright",
        "LSMinimumSystemVersion",
        "NSPrincipalClass",
    ]
    missing_meta = [k for k in recommended if not plist.get(k)]
    if missing_meta:
        findings.append(
            Finding(
                rule="BND-02",
                severity="WARN",
                file=str(info_plist_path),
                line=0,
                message=f"Info.plist missing recommended macOS metadata keys: {', '.join(missing_meta)}.",
                remediation="Set LSApplicationCategoryType, NSHumanReadableCopyright, LSMinimumSystemVersion, and NSPrincipalClass (NSApplication) for full macOS integration.",
            )
        )

    # BND-03: App icon declaration & asset presence
    icon_name = plist.get("CFBundleIconName")
    icon_file = plist.get("CFBundleIconFile")
    has_assets_car = (resources / "Assets.car").is_file()
    has_icns = any(resources.glob("*.icns")) if resources.is_dir() else False
    has_icon_composer = any(resources.glob("*.icon")) if resources.is_dir() else False

    if not (icon_name or icon_file):
        findings.append(
            Finding(
                rule="BND-03",
                severity="WARN",
                file=str(info_plist_path),
                line=0,
                message="Info.plist declares neither CFBundleIconName nor CFBundleIconFile.",
                remediation="Configure an App Icon (Icon Composer .icon or AppIcon asset catalog) so CFBundleIconName/CFBundleIconFile is embedded.",
            )
        )
    elif not (has_assets_car or has_icns or has_icon_composer):
        findings.append(
            Finding(
                rule="BND-03",
                severity="WARN",
                file=str(resources),
                line=0,
                message="Icon key declared in Info.plist, but Contents/Resources contains no Assets.car, .icns, or .icon asset.",
                remediation="Verify Asset Catalog compilation or Icon Composer packaging in the target's Copy Bundle Resources phase.",
            )
        )

    # BND-04: Localization parity across *.lproj bundles
    if resources.is_dir():
        lprojs = sorted(p for p in resources.iterdir() if p.is_dir() and p.name.endswith(".lproj"))
        if lprojs:
            empty_lprojs = [p.name for p in lprojs if not any(p.iterdir())]
            if empty_lprojs:
                findings.append(
                    Finding(
                        rule="BND-04",
                        severity="WARN",
                        file=str(resources),
                        line=0,
                        message=f"Empty localization directories in Contents/Resources: {', '.join(empty_lprojs)}.",
                        remediation="Remove unused .lproj folders or populate their Localizable.strings / String Catalog entries.",
                    )
                )


def filter_findings(findings: list[Finding], only_prefixes: list[str] | None) -> list[Finding]:
    if not only_prefixes:
        return findings
    prefixes = tuple(p.upper() for p in only_prefixes)
    return [f for f in findings if f.rule.startswith(prefixes)]


def format_sarif(findings: list[Finding]) -> dict[str, Any]:
    rules = []
    seen_rules = sorted({f.rule for f in findings})
    for rule_id in seen_rules:
        default_sev, desc = RULE_DOCS.get(rule_id, ("WARN", rule_id))
        rules.append(
            {
                "id": rule_id,
                "shortDescription": {"text": desc},
                "defaultConfiguration": {"level": "error" if default_sev == "FAIL" else "warning"},
            }
        )

    results = []
    for f in findings:
        region: dict[str, Any] = {"startLine": max(f.line, 1)}
        results.append(
            {
                "ruleId": f.rule,
                "level": "error" if f.severity == "FAIL" else "warning",
                "message": {"text": f"{f.message} Fix: {f.remediation}"},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": f.file},
                            "region": region,
                        }
                    }
                ],
            }
        )

    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": TOOL_NAME,
                        "version": TOOL_VERSION,
                        "informationUri": "https://developer.apple.com/design/human-interface-guidelines/macos",
                        "rules": rules,
                    }
                },
                "results": results,
            }
        ],
    }


def format_text(findings: list[Finding], files_scanned: int, bundles_scanned: int) -> str:
    fails = [f for f in findings if f.severity == "FAIL"]
    warns = [f for f in findings if f.severity == "WARN"]
    lines = [
        f"macOS HIG Audit ({TOOL_NAME} v{TOOL_VERSION})",
        f"Scanned: {files_scanned} Swift file(s), {bundles_scanned} .app bundle(s)",
        f"Summary: {len(fails)} FAIL, {len(warns)} WARN",
        "",
    ]
    if not findings:
        lines.append("[PASS] Zero static macOS HIG findings.")
        return "\n".join(lines)

    for f in findings:
        loc = f"{f.file}:{f.line}" if f.line > 0 else f.file
        lines.append(f"[{f.severity}] {f.rule} {loc}")
        lines.append(f"  {f.message}")
        lines.append(f"  Fix: {f.remediation}")
    return "\n".join(lines)


def run_audit(
    target: Path | None,
    bundle: Path | None,
    only: list[str] | None = None,
) -> tuple[list[Finding], int, int]:
    findings: list[Finding] = []
    files_scanned = 0
    bundles_scanned = 0

    if target is not None:
        if target.suffix == ".app" and target.is_dir():
            scan_app_bundle(target, findings)
            bundles_scanned += 1
        else:
            swift_files = collect_swift_files(target)
            files_scanned = len(swift_files)
            project_signals: dict[str, Any] = {
                "has_swiftui_app": False,
                "has_menubar_commands": check_appkit_menu_files(target),
                "has_app_storage": False,
                "has_settings_scene": False,
                "has_animation": False,
                "has_reduce_motion": False,
                "has_utility_window": False,
                "has_split_view": False,
                "has_sidebar_commands": False,
                "has_inspector": False,
                "has_inspector_commands": False,
                "has_app_delegate_activation": False,
            }
            base = target if target.is_dir() else target.parent
            for sf in swift_files:
                try:
                    rel = sf.relative_to(base).as_posix()
                except ValueError:
                    rel = sf.as_posix()
                scan_swift_file(sf, rel, findings, project_signals)

            # Project-level checks
            if project_signals["has_swiftui_app"] and not project_signals["has_menubar_commands"]:
                app_file, app_line = project_signals.get("app_file", (str(target), 1))
                findings.append(
                    Finding(
                        rule="MEN-01",
                        severity="FAIL",
                        file=app_file,
                        line=app_line,
                        message="macOS SwiftUI App defines no Menu Bar commands (.commands, CommandGroup, CommandMenu, or SidebarCommands).",
                        remediation="Add `.commands { ... }` to your App scene so every major toolbar and app action is accessible in the Menu Bar.",
                    )
                )

            if project_signals["has_app_storage"] and not project_signals["has_settings_scene"]:
                st_file, st_line = project_signals.get("app_storage_loc", (str(target), 1))
                findings.append(
                    Finding(
                        rule="SCN-03",
                        severity="WARN",
                        file=st_file,
                        line=st_line,
                        message="Project uses @AppStorage without declaring a standard macOS `Settings { ... }` scene.",
                        remediation="Expose user-configurable settings in a `Settings { ... }` scene (wired automatically to ⌘,) instead of custom sheets or hidden defaults.",
                    )
                )

            if project_signals["has_animation"] and not project_signals["has_reduce_motion"]:
                an_file, an_line = project_signals.get("animation_loc", (str(target), 1))
                findings.append(
                    Finding(
                        rule="A11Y-03",
                        severity="WARN",
                        file=an_file,
                        line=an_line,
                        message="Animations detected without any `accessibilityReduceMotion` check in the project.",
                        remediation="Read `@Environment(\\.accessibilityReduceMotion)` and simplify or disable non-essential motion when Reduce Motion is enabled.",
                    )
                )

            if project_signals["has_swiftui_app"] and project_signals["has_split_view"] and not project_signals["has_sidebar_commands"]:
                sv_file, sv_line = project_signals.get("split_view_loc", (str(target), 1))
                findings.append(
                    Finding(
                        rule="SCN-04",
                        severity="WARN",
                        file=sv_file,
                        line=sv_line,
                        message="NavigationSplitView used without `SidebarCommands()` in the App's `.commands` block.",
                        remediation="Add `SidebarCommands()` inside `.commands { ... }` so View -> Hide/Show Sidebar (⌃⌘S) works via the Menu Bar.",
                    )
                )

            if project_signals["has_swiftui_app"] and project_signals["has_inspector"] and not project_signals["has_inspector_commands"]:
                in_file, in_line = project_signals.get("inspector_loc", (str(target), 1))
                findings.append(
                    Finding(
                        rule="SCN-04",
                        severity="WARN",
                        file=in_file,
                        line=in_line,
                        message="`.inspector(isPresented:)` used without `InspectorCommands()` in the App's `.commands` block.",
                        remediation="Add `InspectorCommands()` inside `.commands { ... }` so View -> Hide/Show Inspector (⌃⌘I) is exposed in the Menu Bar.",
                    )
                )

            pkg_swift = base / "Package.swift"
            has_spm_exec = False
            if pkg_swift.is_file():
                try:
                    pkg_text = pkg_swift.read_text(encoding="utf-8", errors="replace")
                    has_spm_exec = (".executableTarget" in pkg_text) or project_signals["has_utility_window"]
                except OSError:
                    has_spm_exec = project_signals["has_utility_window"]

            if (
                has_spm_exec
                and project_signals["has_swiftui_app"]
                and not project_signals["has_app_delegate_activation"]
            ):
                loc_key = "utility_window_loc" if project_signals["has_utility_window"] else "app_file"
                uw_file, uw_line = project_signals.get(loc_key, (str(target), 1))
                findings.append(
                    Finding(
                        rule="SCN-06",
                        severity="WARN",
                        file=uw_file,
                        line=uw_line,
                        message="Standalone SwiftPM `.executableTarget` macOS SwiftUI App lacks `NSApp.setActivationPolicy(.regular)` in `applicationDidFinishLaunching`.",
                        remediation="Add `@NSApplicationDelegateAdaptor` calling `NSApp.setActivationPolicy(.regular)` and `NSApp.activate(ignoringOtherApps: true)` in `applicationDidFinishLaunching` so the primary window reliably opens foregrounded.",
                    )
                )

    if bundle is not None:
        scan_app_bundle(bundle, findings)
        bundles_scanned += 1

    filtered = filter_findings(findings, only)
    filtered.sort(key=lambda x: (0 if x.severity == "FAIL" else 1, x.rule, x.file, x.line))
    return filtered, files_scanned, bundles_scanned


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Static SwiftUI/AppKit & compiled .app bundle validator for Apple macOS HIG."
    )
    parser.add_argument(
        "target",
        nargs="?",
        default=None,
        help="Swift source file, project directory, or .app bundle to inspect (defaults to '.' unless --bundle is passed).",
    )
    parser.add_argument(
        "--bundle",
        type=Path,
        default=None,
        help="Optional path to a compiled .app bundle to inspect alongside source.",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json", "sarif"),
        default="text",
        help="Output format (default: text).",
    )
    parser.add_argument(
        "--fail-on",
        choices=("fail", "warn", "none"),
        default="fail",
        help="Exit non-zero when findings at or above this severity exist (default: fail).",
    )
    parser.add_argument(
        "--only",
        default=None,
        help="Comma-separated rule IDs or prefixes to run (e.g. GLS,MEN,A11Y,BND).",
    )
    args = parser.parse_args(argv)

    target: Path | None = Path(args.target) if args.target is not None else (None if args.bundle else Path("."))
    if target is not None and not target.exists():
        print(f"Error: target path does not exist: {target}", file=sys.stderr)
        return 2
    if args.bundle is not None and not args.bundle.exists():
        print(f"Error: bundle path does not exist: {args.bundle}", file=sys.stderr)
        return 2

    only_list = [p.strip() for p in args.only.split(",") if p.strip()] if args.only else None
    findings, files_scanned, bundles_scanned = run_audit(target, args.bundle, only_list)

    if args.format == "json":
        payload = {
            "tool": TOOL_NAME,
            "version": TOOL_VERSION,
            "files_scanned": files_scanned,
            "bundles_scanned": bundles_scanned,
            "summary": {
                "fail": sum(1 for f in findings if f.severity == "FAIL"),
                "warn": sum(1 for f in findings if f.severity == "WARN"),
            },
            "findings": [asdict(f) for f in findings],
        }
        print(json.dumps(payload, indent=2))
    elif args.format == "sarif":
        print(json.dumps(format_sarif(findings), indent=2))
    else:
        print(format_text(findings, files_scanned, bundles_scanned))

    has_fail = any(f.severity == "FAIL" for f in findings)
    has_warn = any(f.severity == "WARN" for f in findings)
    if args.fail_on == "fail" and has_fail:
        return 1
    if args.fail_on == "warn" and (has_fail or has_warn):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
