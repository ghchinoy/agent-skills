#!/usr/bin/env python3
"""audit_composition.py — Zero-dependency Tier-1 static code lead-finder for C1-C8.

Scans macOS SwiftUI source trees to emit Code-Observed compositional leads when
live rendered screenshots or TCC Screen Recording permissions are unavailable:
  C1  Spatial & Pane Budget (default-open .inspector, minWidth > 800pt, 3-col width sum > 950pt)
  C2  Single-Source Control & Telemetry (multiple .borderedProminent CTAs, duplicated Pickers/actions)
  C3  Surface Hierarchy (stroked/bordered TextEditor wells)
  C5  Action Grouping & Destructive Isolation (destructive buttons adjacent to prominent CTAs)
  C7  Reflow & Density Resilience (Capsule() status pills missing .lineLimit(1) or .fixedSize)
  C8  Design Language Coherence (mixed GroupBox+ScrollView vs. .formStyle(.grouped) Settings tabs)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

TOOL_NAME = "audit_composition"
TOOL_VERSION = "0.2.0"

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

GENERIC_BUTTON_LABELS = {
    "ok",
    "cancel",
    "close",
    "done",
    "save",
    "retry",
    "continue",
    "back",
    "next",
    "apply",
    "confirm",
}


@dataclass
class Finding:
    axis: str
    rule: str
    severity: str  # WARN or FAIL
    epistemic_basis: str  # Code-Observed
    file: str
    line: int
    message: str
    remediation: str


def line_at(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def strip_comments(source: str) -> tuple[str, str]:
    """Strip Swift comments (including nested /* */) returning (code_only, code_with_strings)."""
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

        if ch == "/" and nxt == "/":
            while i < n and source[i] != "\n":
                code_only.append(" ")
                code_with_strings.append(" ")
                i += 1
            continue

        if ch == "/" and nxt == "*":
            block_depth = 1
            code_only.extend([" ", " "])
            code_with_strings.extend([" ", " "])
            i += 2
            continue

        if ch == '"':
            if source[i : i + 3] == '"""':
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


def find_matching_brace(text: str, open_idx: int) -> int:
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
    results: list[tuple[int, int, int]] = []
    for m in re.finditer(pattern, text):
        pos = m.end()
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


def collect_swift_files(root: Path) -> list[Path]:
    if root.is_file():
        return [root] if root.suffix == ".swift" else []
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            d for d in dirnames
            if d not in IGNORE_DIRS and not d.endswith(".app") and not d.endswith(".xcodeproj")
        ]
        for fname in sorted(filenames):
            if fname.endswith(".swift") and fname != "Package.swift":
                p = Path(dirpath) / fname
                if not (fname.endswith("Tests.swift") or fname.endswith("UITests.swift")):
                    files.append(p)
    return files


def scan_file(
    path: Path,
    rel: str,
    findings: list[Finding],
    project_actions: dict[str, list[tuple[str, int]]],
) -> None:
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return

    code_only, code_with_strings = strip_comments(raw)

    # --- C1: Default-open trailing .inspector --------------------------------
    for m in re.finditer(r"\.inspector\s*\(\s*isPresented\s*:\s*\$([A-Za-z_][A-Za-z0-9_.]*)", code_only):
        binding_var = m.group(1).split(".")[-1]
        init_true = re.search(
            rf"\b(?:var)\s+{re.escape(binding_var)}\b(?:\s*:\s*Bool)?\s*=\s*true\b",
            code_only,
        )
        if init_true:
            findings.append(
                Finding(
                    axis="C1",
                    rule="C1-INSPECTOR",
                    severity="WARN",
                    epistemic_basis="Code-Observed",
                    file=rel,
                    line=line_at(code_only, init_true.start()),
                    message=f"Trailing `.inspector(isPresented: ${binding_var})` initializes `{binding_var} = true` (default-open).",
                    remediation="Default trailing inspectors closed (`= false`) unless selection properties are the primary canvas task, so the center pane retains >= 50% width on launch.",
                )
            )

    # --- C1: Primary WindowGroup minWidth > 800pt (blocks half-screen tile) --
    for _, open_i, close_i in find_call_blocks(code_only, r"\bWindowGroup\b"):
        body = code_only[open_i:close_i]
        for mw in re.finditer(r"\bminWidth\s*:\s*([0-9]+(?:\.[0-9]+)?)", body):
            val = float(mw.group(1))
            if val > 800.0:
                findings.append(
                    Finding(
                        axis="C1",
                        rule="C1-MINWIDTH",
                        severity="WARN",
                        epistemic_basis="Code-Observed",
                        file=rel,
                        line=line_at(code_only, open_i + mw.start()),
                        message=f"Primary WindowGroup declares `minWidth: {mw.group(1)}` (> 800pt), blocking macOS half-screen Window Tiling on 13–16in displays.",
                        remediation="Keep primary window `minWidth` <= 720–800pt (use `.defaultSize(width:height:)` for spacious initial opening geometry).",
                    )
                )

    # --- C1: 3-column NavigationSplitView column widths summing > 950pt ------
    if "NavigationSplitView" in code_only:
        col_widths: list[tuple[int, float]] = []
        for cw in re.finditer(
            r"\.navigationSplitViewColumnWidth\s*\([^)]*(?:min\s*:\s*([0-9]+(?:\.[0-9]+)?)|ideal\s*:\s*([0-9]+(?:\.[0-9]+)?))",
            code_only,
        ):
            raw_num = cw.group(1) or cw.group(2)
            if raw_num:
                col_widths.append((cw.start(), float(raw_num)))
        if len(col_widths) >= 3:
            total = sum(v for _, v in col_widths[:3])
            if total > 950.0:
                findings.append(
                    Finding(
                        axis="C1",
                        rule="C1-COLUMNS",
                        severity="WARN",
                        epistemic_basis="Code-Observed",
                        file=rel,
                        line=line_at(code_only, col_widths[0][0]),
                        message=f"3-column NavigationSplitView minimum/ideal column widths sum to {total:.0f}pt (> 950pt).",
                        remediation="Reduce sidebar/list minimum widths so the primary detail canvas stays >= 50% of default width and survives half-screen tiling.",
                    )
                )

    # --- C2: Multiple .borderedProminent primary CTAs in one View ------------
    prominent = list(re.finditer(r"\.buttonStyle\s*\(\s*\.borderedProminent\s*\)", code_only))
    if len(prominent) >= 2:
        findings.append(
            Finding(
                axis="C2",
                rule="C2-PRIMARY-CTA",
                severity="WARN",
                epistemic_basis="Code-Observed",
                file=rel,
                line=line_at(code_only, prominent[1].start()),
                message=f"{len(prominent)} `.buttonStyle(.borderedProminent)` primary CTAs declared in `{rel}`; multiple competing prominent buttons dilute visual hierarchy.",
                remediation="Keep at most one `.borderedProminent` primary action visible per pane/scene; demote secondary actions to `.bordered` or `.borderless`.",
            )
        )

    # Track explicit Picker/Button labels across files for C2 cross-pane duplication
    for bm in re.finditer(r'\b(?:Button|Picker)\s*\(\s*"([^"]{4,40})"', code_with_strings):
        label = bm.group(1).strip()
        if label.lower() in GENERIC_BUTTON_LABELS or "\\" in label:
            continue
        project_actions[label].append((rel, line_at(code_with_strings, bm.start())))

    # --- C3: Stroked / bordered overlays boxing TextEditor -------------------
    for tm in re.finditer(r"\bTextEditor\s*\(", code_only):
        tail = code_only[tm.start() : tm.start() + 360]
        if re.search(r"\.overlay\s*\([\s\S]{0,160}\.stroke|\.(?:border)\s*\(", tail):
            findings.append(
                Finding(
                    axis="C3",
                    rule="C3-BOXED-EDITOR",
                    severity="WARN",
                    epistemic_basis="Code-Observed",
                    file=rel,
                    line=line_at(code_only, tm.start()),
                    message="TextEditor is wrapped in a stroked/bordered box overlay rather than a seamless document surface.",
                    remediation="Remove the outer border box on primary document editors and let pane margins and subtle surface elevation frame the canvas.",
                )
            )

    # --- C5: Destructive button sharing HStack with .borderedProminent -------
    for _, h_open, h_close in find_call_blocks(code_with_strings, r"\bHStack\b"):
        h_body = code_with_strings[h_open:h_close]
        if ".borderedProminent" not in h_body:
            continue
        dest_m = re.search(
            r'\bButton\s*\(\s*"[^"]*(?:Delete|Remove|Trash|Clear|Reset|Destroy)[^"]*"|systemImage\s*:\s*"trash|Image\s*\(\s*systemName\s*:\s*"trash',
            h_body,
            re.IGNORECASE,
        )
        if dest_m and "Spacer(" not in h_body and "role: .destructive" not in h_body:
            findings.append(
                Finding(
                    axis="C5",
                    rule="C5-DESTRUCTIVE",
                    severity="WARN",
                    epistemic_basis="Code-Observed",
                    file=rel,
                    line=line_at(code_with_strings, h_open + dest_m.start()),
                    message="Destructive action shares an HStack with a `.borderedProminent` CTA without a `Spacer()` or explicit `role: .destructive`.",
                    remediation="Spatially isolate destructive actions (with `Spacer()` or a separate trailing group) and mark them `role: .destructive`.",
                )
            )

    # --- C7: Capsule() status pills missing .lineLimit(1) or .fixedSize ------
    for cm in re.finditer(r"(?:\.clipShape\s*\(\s*Capsule\s*\(\s*\)\s*\)|in\s*:\s*Capsule\s*\(\s*\))", code_only):
        window_start = max(0, cm.start() - 260)
        window_end = min(len(code_only), cm.end() + 220)
        ctx = code_only[window_start:window_end]
        if ".lineLimit(1)" not in ctx and ".fixedSize(" not in ctx:
            findings.append(
                Finding(
                    axis="C7",
                    rule="C7-PILL",
                    severity="WARN",
                    epistemic_basis="Code-Observed",
                    file=rel,
                    line=line_at(code_only, cm.start()),
                    message="`Capsule()` pill/badge lacks `.lineLimit(1)` or `.fixedSize(horizontal: true, vertical: false)`, risking vertical letter wrapping in narrow panes.",
                    remediation="Add `.lineLimit(1)` and `.fixedSize(horizontal: true, vertical: false)` to compact status pills so labels never collapse vertically.",
                )
            )

    # --- C8: Mixed GroupBox+ScrollView vs .formStyle(.grouped) in Settings ---
    is_settings_file = "Settings" in path.name or bool(re.search(r"\bSettings\s*\{", code_only))
    if is_settings_file and "TabView" in code_only:
        has_grouped_form = ".formStyle(.grouped)" in code_only
        has_groupbox_scroll = ("GroupBox" in code_only and "ScrollView" in code_only)
        if has_grouped_form and has_groupbox_scroll:
            gb_m = re.search(r"\bGroupBox\b", code_only)
            findings.append(
                Finding(
                    axis="C8",
                    rule="C8-SETTINGS-MIX",
                    severity="WARN",
                    epistemic_basis="Code-Observed",
                    file=rel,
                    line=line_at(code_only, gb_m.start()) if gb_m else 1,
                    message="Settings TabView mixes `GroupBox`+`ScrollView` with `.formStyle(.grouped)` across sibling tabs.",
                    remediation="Standardize all Settings tabs on `Form { Section(...) { ... } }.formStyle(.grouped)` for cohesive native surface rhythm.",
                )
            )


def run_audit(target: Path, only_axes: list[str] | None = None) -> tuple[list[Finding], int]:
    findings: list[Finding] = []
    swift_files = collect_swift_files(target)
    base = target if target.is_dir() else target.parent
    project_actions: dict[str, list[tuple[str, int]]] = defaultdict(list)

    for sf in swift_files:
        try:
            rel = sf.relative_to(base).as_posix()
        except ValueError:
            rel = sf.as_posix()
        scan_file(sf, rel, findings, project_actions)

    # Project-level C2 check: identical non-generic action/filter label across >= 3 distinct view files
    for label, locs in sorted(project_actions.items()):
        distinct_files = sorted({f for f, _ in locs})
        if len(distinct_files) >= 3:
            first_file, first_line = locs[0]
            findings.append(
                Finding(
                    axis="C2",
                    rule="C2-DUP-CONTROL",
                    severity="WARN",
                    epistemic_basis="Code-Observed",
                    file=first_file,
                    line=first_line,
                    message=f"Control label `\"{label}\"` is duplicated across {len(distinct_files)} separate Swift files ({', '.join(distinct_files[:4])}).",
                    remediation="Consolidate duplicated filters/actions into one canonical UI home (sidebar, unified toolbar, OR inspector — never all three).",
                )
            )

    if only_axes:
        allowed = {a.upper() for a in only_axes}
        findings = [f for f in findings if f.axis in allowed or f.rule.upper() in allowed]

    findings.sort(key=lambda f: (f.axis, f.rule, f.file, f.line))
    return findings, len(swift_files)


def format_text(findings: list[Finding], files_scanned: int) -> str:
    warns = sum(1 for f in findings if f.severity == "WARN")
    fails = sum(1 for f in findings if f.severity == "FAIL")
    lines = [
        f"Visual Composition Tier-1 Lead Audit ({TOOL_NAME} v{TOOL_VERSION})",
        f"Scanned: {files_scanned} Swift file(s) | Epistemic Basis: Code-Observed",
        f"Summary: {fails} FAIL, {warns} WARN",
        "",
    ]
    if not findings:
        lines.append("[PASS] Zero static Tier-1 visual composition leads found.")
        return "\n".join(lines)
    for f in findings:
        lines.append(f"[{f.severity}] {f.rule} ({f.axis}, {f.epistemic_basis}) {f.file}:{f.line}")
        lines.append(f"  {f.message}")
        lines.append(f"  Fix: {f.remediation}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tier-1 static visual composition lead-finder (C1-C8)")
    parser.add_argument("target", nargs="?", default=".", help="Swift file or project directory to scan")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="Output format")
    parser.add_argument("--fail-on", choices=("fail", "warn", "none"), default="none", help="Exit non-zero threshold")
    parser.add_argument("--only", default=None, help="Comma-separated axes or rule IDs (e.g. C1,C2,C7)")
    args = parser.parse_args(argv)

    target = Path(args.target)
    if not target.exists():
        print(f"Error: path does not exist: {target}", file=sys.stderr)
        return 2

    only = [x.strip() for x in args.only.split(",") if x.strip()] if args.only else None
    findings, files_scanned = run_audit(target, only)

    if args.format == "json":
        payload: dict[str, Any] = {
            "tool": TOOL_NAME,
            "version": TOOL_VERSION,
            "files_scanned": files_scanned,
            "summary": {
                "fail": sum(1 for f in findings if f.severity == "FAIL"),
                "warn": sum(1 for f in findings if f.severity == "WARN"),
            },
            "findings": [asdict(f) for f in findings],
        }
        print(json.dumps(payload, indent=2))
    else:
        print(format_text(findings, files_scanned))

    has_fail = any(f.severity == "FAIL" for f in findings)
    has_warn = any(f.severity == "WARN" for f in findings)
    if args.fail_on == "fail" and has_fail:
        return 1
    if args.fail_on == "warn" and (has_fail or has_warn):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
