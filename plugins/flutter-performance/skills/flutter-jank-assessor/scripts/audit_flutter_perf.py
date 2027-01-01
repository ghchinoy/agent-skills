#!/usr/bin/env python3
"""Zero-dependency Flutter & Dart performance / jank static auditor.

Audits Dart source trees (`lib/**/*.dart`) and `analysis_options.yaml` against
launch-path, rebuild blast-radius, lazy-list, Impeller raster, memory-leak,
and isolate-offloading rules (`FLPF-*`).

Supports human-readable text, JSON, and SARIF 2.1.0 output formats.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

TOOL_NAME = "audit_flutter_perf"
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

RULE_DOCS: dict[str, tuple[str, str]] = {
    "FLPF-LCH-01": (
        "FAIL",
        "Synchronous disk or process I/O detected inside main() or Widget.build().",
    ),
    "FLPF-LCH-02": (
        "WARN",
        "Multiple blocking await calls in main() before runApp() delay first rendered frame.",
    ),
    "FLPF-RBLD-01": (
        "WARN",
        "Broad ListenableBuilder/AnimatedBuilder/Consumer wraps root *App, causing full-app rebuild storms.",
    ),
    "FLPF-RBLD-02": (
        "WARN",
        "Heavy or disposable object (Controller/FocusNode/RegExp/DateFormat) allocated inside Widget.build().",
    ),
    "FLPF-LIST-01": (
        "FAIL",
        "Eager SingleChildScrollView + Column(children: items.map(...)) builds all rows up front instead of ListView.builder/SliverList.",
    ),
    "FLPF-RND-01": (
        "WARN",
        "Expensive raster/layout widget (BackdropFilter/ImageFilter.blur/Opacity/Intrinsic*) inside scrolling itemBuilder hot loop.",
    ),
    "FLPF-RND-02": (
        "WARN",
        "High-frequency Timer.periodic (< 100ms) drives UI updates out of sync with vsync instead of Ticker/AnimationController.",
    ),
    "FLPF-LEAK-01": (
        "WARN",
        "State class owns a controller or StreamSubscription field without disposing/canceling it in dispose().",
    ),
    "FLPF-ISO-01": (
        "WARN",
        "Synchronous jsonDecode executed inside Widget.build() on the root UI isolate.",
    ),
    "FLPF-ARC-01": (
        "WARN",
        "God-object ChangeNotifier/State (> 500 lines) or analysis_options.yaml missing strict-casts/strict-inference.",
    ),
}

SYNC_IO_PAT = re.compile(
    r"\b(?:existsSync|statSync|lastModifiedSync|readAsStringSync|readAsLinesSync|"
    r"readAsBytesSync|writeAsStringSync|writeAsBytesSync|listSync|createSync|deleteSync|"
    r"lengthSync|copySync|renameSync)\s*\(|\bProcess\s*\.\s*runSync\s*\("
)

BUILD_ALLOC_PAT = re.compile(
    r"\b(?:TextEditingController|ScrollController|FocusNode|AnimationController|"
    r"TabController|RegExp|DateFormat)\s*\("
)

HOT_RASTER_PAT = re.compile(
    r"\b(?:BackdropFilter|IntrinsicWidth|IntrinsicHeight|Opacity)\s*\(|\bImageFilter\s*\.\s*blur\s*\("
)

DISPOSABLE_TYPES = (
    "TextEditingController",
    "ScrollController",
    "AnimationController",
    "FocusNode",
    "TabController",
    "StreamSubscription",
)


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


def strip_dart(source: str) -> str:
    """Lexically strip Dart comments and string literals while preserving exact line numbers."""
    n = len(source)
    i = 0
    out: list[str] = []
    block_depth = 0

    while i < n:
        ch = source[i]
        nxt = source[i + 1] if i + 1 < n else ""

        if block_depth > 0:
            if ch == "/" and nxt == "*":
                block_depth += 1
                out.extend([" ", " "])
                i += 2
            elif ch == "*" and nxt == "/":
                block_depth -= 1
                out.extend([" ", " "])
                i += 2
            else:
                out.append("\n" if ch == "\n" else " ")
                i += 1
            continue

        if ch == "/" and nxt == "/":
            while i < n and source[i] != "\n":
                out.append(" ")
                i += 1
            continue

        if ch == "/" and nxt == "*":
            block_depth = 1
            out.extend([" ", " "])
            i += 2
            continue

        is_raw = ch == "r" and nxt in ("'", '"') and (i == 0 or not (source[i - 1].isalnum() or source[i - 1] == "_"))
        if is_raw or ch in ("'", '"'):
            raw_prefix = is_raw
            if raw_prefix:
                out.append(" ")
                i += 1
                ch = source[i]
            quote = ch
            triple = source[i : i + 3] == quote * 3
            delim = quote * 3 if triple else quote
            dlen = len(delim)
            out.extend([" "] * dlen)
            i += dlen
            while i < n:
                if not raw_prefix and source[i] == "\\" and i + 1 < n:
                    esc = source[i : i + 2]
                    out.extend(["\n" if c == "\n" else " " for c in esc])
                    i += 2
                    continue
                if source[i : i + dlen] == delim:
                    out.extend([" "] * dlen)
                    i += dlen
                    break
                c = source[i]
                out.append("\n" if c == "\n" else " ")
                i += 1
            continue

        out.append(ch)
        i += 1

    return "".join(out)


def extract_balanced(text: str, open_pos: int, open_ch: str = "(", close_ch: str = ")") -> tuple[int, int]:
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


def iter_method_bodies(code: str, sig_pattern: re.Pattern[str]) -> list[tuple[int, int, str]]:
    """Yield (start_offset, end_offset, body_text) for block or arrow method bodies."""
    bodies: list[tuple[int, int, str]] = []
    for m in sig_pattern.finditer(code):
        tail = code[m.end() :]
        m_open = re.match(r"\s*(?:async\s*\*?\s*)?(\{|=>)", tail)
        if not m_open:
            continue
        op_pos = m.end() + m_open.start(1)
        if m_open.group(1) == "{":
            _, close_pos = extract_balanced(code, op_pos, "{", "}")
            bodies.append((op_pos, close_pos, code[op_pos : close_pos + 1]))
        else:
            # Arrow expression body terminated by top-level ';'
            depth_p = depth_b = depth_s = 0
            end_pos = len(code) - 1
            for idx in range(op_pos + 2, len(code)):
                c = code[idx]
                if c == "(":
                    depth_p += 1
                elif c == ")":
                    depth_p = max(0, depth_p - 1)
                elif c == "{":
                    depth_b += 1
                elif c == "}":
                    depth_b = max(0, depth_b - 1)
                elif c == "[":
                    depth_s += 1
                elif c == "]":
                    depth_s = max(0, depth_s - 1)
                elif c == ";" and depth_p == 0 and depth_b == 0 and depth_s == 0:
                    end_pos = idx
                    break
            bodies.append((op_pos, end_pos, code[op_pos : end_pos + 1]))
    return bodies


def check_main_launch_path(rel_path: str, code: str, findings: list[Finding]) -> None:
    main_sig = re.compile(r"\b(?:Future\s*<\s*void\s*>|void)?\s*main\s*\([^)]*\)")
    for body_start, _, body in iter_method_bodies(code, main_sig):
        # FLPF-LCH-01: sync I/O inside main()
        for m_io in SYNC_IO_PAT.finditer(body):
            findings.append(
                Finding(
                    rule="FLPF-LCH-01",
                    severity="FAIL",
                    file=rel_path,
                    line=line_at(code, body_start + m_io.start()),
                    message=f"Synchronous I/O `{m_io.group(0).strip()}` executed in main() before/during launch.",
                    remediation="Move I/O to async hydration after runApp() or offload via Isolate.run().",
                )
            )

        # FLPF-LCH-02: multiple blocking awaits before runApp()
        m_run = re.search(r"\brunApp\s*\(", body)
        if m_run:
            before_run = body[: m_run.start()]
            awaits = list(re.finditer(r"\bawait\b", before_run))
            if len(awaits) >= 2:
                findings.append(
                    Finding(
                        rule="FLPF-LCH-02",
                        severity="WARN",
                        file=rel_path,
                        line=line_at(code, body_start + awaits[0].start()),
                        message=f"main() blocks on {len(awaits)} await call(s) before runApp(), delaying first rendered frame.",
                        remediation="Render the first frame immediately and hydrate state asynchronously via unawaited(bootstrap()) + StartupTimeline.",
                    )
                )


def check_build_methods(rel_path: str, code: str, findings: list[Finding]) -> None:
    build_sig = re.compile(r"\bWidget\s+build\s*\(\s*BuildContext\s+\w+\s*\)")
    for body_start, _, body in iter_method_bodies(code, build_sig):
        # FLPF-LCH-01: sync I/O inside build()
        for m_io in SYNC_IO_PAT.finditer(body):
            findings.append(
                Finding(
                    rule="FLPF-LCH-01",
                    severity="FAIL",
                    file=rel_path,
                    line=line_at(code, body_start + m_io.start()),
                    message=f"Synchronous I/O `{m_io.group(0).strip()}` inside Widget.build() stalls the UI thread.",
                    remediation="Populate an async in-memory cache outside build() and read only cached values during build().",
                )
            )

        # FLPF-RBLD-02: disposable / heavy allocations inside build()
        for m_alloc in BUILD_ALLOC_PAT.finditer(body):
            findings.append(
                Finding(
                    rule="FLPF-RBLD-02",
                    severity="WARN",
                    file=rel_path,
                    line=line_at(code, body_start + m_alloc.start()),
                    message=f"`{m_alloc.group(0).strip()})` allocated inside Widget.build() on every rebuild.",
                    remediation="Move controllers/FocusNodes to initState() + dispose(), and hoist RegExp/DateFormat to static final fields.",
                )
            )

        # FLPF-ISO-01: jsonDecode inside build()
        for m_json in re.finditer(r"\b(?:jsonDecode|json\s*\.\s*decode)\s*\(", body):
            findings.append(
                Finding(
                    rule="FLPF-ISO-01",
                    severity="WARN",
                    file=rel_path,
                    line=line_at(code, body_start + m_json.start()),
                    message="Synchronous JSON decoding inside Widget.build() blocks frame layout.",
                    remediation="Decode JSON in a repository/service layer and use Isolate.run() for large payloads.",
                )
            )


def check_rebuild_and_lists(rel_path: str, code: str, findings: list[Finding]) -> None:
    # FLPF-RBLD-01: Root ListenableBuilder/AnimatedBuilder/Consumer wrapping *App
    for m in re.finditer(r"\b(ListenableBuilder|AnimatedBuilder|Consumer)\s*\(", code):
        open_pos = m.end() - 1
        _, close_pos = extract_balanced(code, open_pos)
        block = code[open_pos : close_pos + 1]
        if re.search(r"\b(?:MaterialApp|CupertinoApp|MacosApp)(?:\s*\.\s*router)?\s*\(", block):
            findings.append(
                Finding(
                    rule="FLPF-RBLD-01",
                    severity="WARN",
                    file=rel_path,
                    line=line_at(code, m.start()),
                    message=f"{m.group(1)} wraps the root *App widget, rebuilding the entire app shell on every notification.",
                    remediation="Keep *App stable outside broad listeners; scope ListenableBuilder/ValueListenableBuilder to narrow subtrees.",
                )
            )

    # FLPF-LIST-01: Eager SingleChildScrollView + Column whose direct children: maps a collection
    for m in re.finditer(r"\bSingleChildScrollView\s*\(", code):
        open_pos = m.end() - 1
        _, close_pos = extract_balanced(code, open_pos)
        sv_block = code[open_pos : close_pos + 1]
        for m_col in re.finditer(r"\bColumn\s*\(", sv_block):
            col_open = m_col.end() - 1
            _, col_close = extract_balanced(sv_block, col_open)
            col_block = sv_block[col_open : col_close + 1]
            # Locate direct `children:` argument inside Column(...) at paren depth 1
            depth = 0
            children_expr = ""
            idx = 0
            while idx < len(col_block):
                c = col_block[idx]
                if c == "(":
                    depth += 1
                elif c == ")":
                    depth -= 1
                elif depth == 1 and col_block[idx:].startswith("children"):
                    mc = re.match(r"children\s*:\s*", col_block[idx:])
                    if mc:
                        val_start = idx + mc.end()
                        if val_start < len(col_block) and col_block[val_start] == "[":
                            _, br_close = extract_balanced(col_block, val_start, "[", "]")
                            # Keep only depth-1 tokens inside `[...]` so nested PopupMenu/Row .map() is ignored
                            inner = col_block[val_start : br_close + 1]
                            d_p = d_b = d_s = 0
                            top_chars: list[str] = []
                            for ic in inner:
                                if ic == "[":
                                    d_s += 1
                                    top_chars.append(ic if d_s == 1 and d_p == 0 and d_b == 0 else " ")
                                elif ic == "]":
                                    d_s -= 1
                                    top_chars.append(ic if d_s == 0 and d_p == 0 and d_b == 0 else " ")
                                elif ic == "(":
                                    d_p += 1
                                    top_chars.append(ic if d_s == 1 and d_p == 1 and d_b == 0 else " ")
                                elif ic == ")":
                                    d_p = max(0, d_p - 1)
                                    top_chars.append(" ")
                                elif ic == "{":
                                    d_b += 1
                                    top_chars.append(" ")
                                elif ic == "}":
                                    d_b = max(0, d_b - 1)
                                    top_chars.append(" ")
                                else:
                                    top_chars.append(ic if (d_s == 1 and d_p == 0 and d_b == 0) else " ")
                            children_expr = "".join(top_chars)
                        else:
                            # e.g. children: items.map((e) => ...).toList()
                            d_p = d_b = 0
                            end_v = len(col_block) - 1
                            for vi in range(val_start, len(col_block)):
                                vc = col_block[vi]
                                if vc == "(":
                                    d_p += 1
                                elif vc == ")":
                                    if d_p == 0:
                                        end_v = vi
                                        break
                                    d_p -= 1
                                elif vc == "{":
                                    d_b += 1
                                elif vc == "}":
                                    d_b = max(0, d_b - 1)
                                elif vc == "," and d_p == 0 and d_b == 0:
                                    end_v = vi
                                    break
                            children_expr = col_block[val_start:end_v]
                        break
                idx += 1

            if re.search(r"\.\s*map\s*(?:<[^>]+>)?\s*\(", children_expr):
                findings.append(
                    Finding(
                        rule="FLPF-LIST-01",
                        severity="FAIL",
                        file=rel_path,
                        line=line_at(code, open_pos + m_col.start()),
                        message="SingleChildScrollView + Column maps over a collection eagerly instead of lazy virtualization.",
                        remediation="Replace with ListView.builder, ListView.separated, or CustomScrollView + SliverList.builder.",
                    )
                )
                break


def check_hot_loops_and_timers(rel_path: str, code: str, findings: list[Finding]) -> None:
    # FLPF-RND-01: Expensive raster/layout widgets inside itemBuilder
    for m in re.finditer(r"\bitemBuilder\s*:\s*\([^)]*\)\s*(\{|=>)", code):
        op_pos = m.start(1)
        if m.group(1) == "{":
            _, close_pos = extract_balanced(code, op_pos, "{", "}")
            body = code[op_pos : close_pos + 1]
        else:
            # Capture arrow expression until enclosing delimiter at depth 0
            depth_p = depth_b = 0
            close_pos = min(len(code) - 1, op_pos + 600)
            for idx in range(op_pos + 2, len(code)):
                c = code[idx]
                if c == "(":
                    depth_p += 1
                elif c == ")":
                    if depth_p == 0:
                        close_pos = idx
                        break
                    depth_p -= 1
                elif c == "{":
                    depth_b += 1
                elif c == "}":
                    depth_b = max(0, depth_b - 1)
                elif c == "," and depth_p == 0 and depth_b == 0:
                    close_pos = idx
                    break
            body = code[op_pos : close_pos + 1]

        for m_hot in HOT_RASTER_PAT.finditer(body):
            findings.append(
                Finding(
                    rule="FLPF-RND-01",
                    severity="WARN",
                    file=rel_path,
                    line=line_at(code, op_pos + m_hot.start()),
                    message=f"Expensive `{m_hot.group(0).strip()})` inside scrolling itemBuilder hot loop.",
                    remediation="Avoid saveLayer() (BackdropFilter/Opacity) and O(N²) Intrinsic* inside list items; use Color alpha or fixed constraints.",
                )
            )

    # FLPF-RND-02: High-frequency Timer.periodic (< 100ms)
    for m in re.finditer(r"\bTimer\s*\.\s*periodic\s*\(\s*(?:const\s+)?Duration\s*\(([^)]*)\)", code):
        dur_args = m.group(1)
        if re.search(r"\b(?:seconds|minutes|hours|days)\s*:", dur_args):
            continue
        is_fast = False
        if re.search(r"\bmicroseconds\s*:", dur_args):
            is_fast = True
        else:
            m_ms = re.search(r"\bmilliseconds\s*:\s*([0-9]+)", dur_args)
            if m_ms and int(m_ms.group(1)) < 100:
                is_fast = True
        if is_fast:
            findings.append(
                Finding(
                    rule="FLPF-RND-02",
                    severity="WARN",
                    file=rel_path,
                    line=line_at(code, m.start()),
                    message=f"High-frequency Timer.periodic(Duration({dur_args.strip()})) runs out of phase with vsync.",
                    remediation="Use AnimationController or Ticker (SingleTickerProviderStateMixin) synchronized to display vsync.",
                )
            )


def check_state_leaks_and_god_objects(rel_path: str, code: str, findings: list[Finding]) -> None:
    class_pat = re.compile(
        r"\bclass\s+(\w+)(?:<[^>]+>)?\s+extends\s+(ChangeNotifier|State\s*<[^>]+>)[^{]*\{"
    )
    type_union = "|".join(DISPOSABLE_TYPES)
    field_pat = re.compile(
        rf"(?:^|[;\n])\s*(?:late\s+)?(?:final\s+)?(?:{type_union})(?:<[^>]+>)?\??\s+(_?[A-Za-z]\w*)\b([^;\n]*);"
    )

    for m in class_pat.finditer(code):
        cls_name = m.group(1)
        base_name = m.group(2)
        open_pos = m.end() - 1
        _, close_pos = extract_balanced(code, open_pos, "{", "}")
        cls_body = code[open_pos : close_pos + 1]
        start_line = line_at(code, m.start())
        end_line = line_at(code, close_pos)
        span_lines = end_line - start_line + 1

        # FLPF-ARC-01: God-object State / ChangeNotifier (> 500 lines)
        if span_lines > 500:
            findings.append(
                Finding(
                    rule="FLPF-ARC-01",
                    severity="WARN",
                    file=rel_path,
                    line=start_line,
                    message=f"Class `{cls_name}` ({base_name.split('<')[0].strip()}) spans {span_lines} lines (> 500), risking coarse rebuild fan-out.",
                    remediation="Split into cohesive repositories/services and narrower ValueNotifier/ChangeNotifier slices.",
                )
            )

        # FLPF-LEAK-01: Undisposed controller / StreamSubscription in State<...>
        if base_name.startswith("State"):
            m_disp = re.search(r"\bvoid\s+dispose\s*\(\s*\)\s*\{", cls_body)
            disp_body = ""
            if m_disp:
                d_open = m_disp.end() - 1
                _, d_close = extract_balanced(cls_body, d_open, "{", "}")
                disp_body = cls_body[d_open : d_close + 1]

            # Inspect class-level field declarations (depth == 1 inside cls_body)
            top_level_chars: list[str] = []
            depth = 0
            for ch in cls_body:
                if ch == "{":
                    depth += 1
                    top_level_chars.append("{" if depth == 1 else " ")
                elif ch == "}":
                    depth -= 1
                    top_level_chars.append("}" if depth == 0 else " ")
                else:
                    top_level_chars.append(ch if depth == 1 else ("\n" if ch == "\n" else " "))
            top_level = "".join(top_level_chars)

            for fm in field_pat.finditer(top_level):
                fname = fm.group(1)
                init_tail = fm.group(2)
                if "widget." in init_tail:
                    continue  # Parent-owned controller
                disposed = bool(
                    re.search(rf"\b{re.escape(fname)}\s*\??\.\s*(?:dispose|cancel)\s*\(", disp_body)
                )
                if not disposed:
                    findings.append(
                        Finding(
                            rule="FLPF-LEAK-01",
                            severity="WARN",
                            file=rel_path,
                            line=line_at(code, open_pos + fm.start()),
                            message=f"State `{cls_name}` declares `{fname}` without calling `{fname}.dispose()` / `.cancel()` in dispose().",
                            remediation="Override dispose() to dispose/cancel all owned controllers and subscriptions, and enforce with leak_tracker_flutter_testing.",
                        )
                    )


def check_analysis_options(root: Path, findings: list[Finding]) -> None:
    opts = root / "analysis_options.yaml"
    if not opts.is_file():
        return
    text = opts.read_text(encoding="utf-8", errors="replace")
    missing = [k for k in ("strict-casts", "strict-inference") if not re.search(rf"^\s*{k}\s*:\s*true\b", text, re.MULTILINE)]
    if missing:
        findings.append(
            Finding(
                rule="FLPF-ARC-01",
                severity="WARN",
                file="analysis_options.yaml",
                line=1,
                message=f"analysis_options.yaml does not enable strict language checks: {', '.join(missing)}.",
                remediation="Enable analyzer.language strict-casts: true and strict-inference: true (see assets/analysis_options_perf.yaml).",
            )
        )


def audit_project(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for path in collect_dart_files(root):
        raw = path.read_text(encoding="utf-8", errors="replace")
        rel = str(path.relative_to(root))
        code = strip_dart(raw)
        check_main_launch_path(rel, code, findings)
        check_build_methods(rel, code, findings)
        check_rebuild_and_lists(rel, code, findings)
        check_hot_loops_and_timers(rel, code, findings)
        check_state_leaks_and_god_objects(rel, code, findings)

    check_analysis_options(root, findings)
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
        f"Flutter Performance & Jank Audit: {root}",
        f"Summary: {fails} FAIL, {warns} WARN",
    ]
    if not findings:
        lines.append("PASS: No static Flutter performance or leak issues detected.")
        return "\n".join(lines)
    lines.append("")
    for f in findings:
        lines.append(f"[{f.severity}] {f.rule} {f.file}:{f.line}")
        lines.append(f"  {f.message}")
        lines.append(f"  Fix: {f.remediation}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Static Flutter launch, rebuild, raster & leak performance auditor")
    parser.add_argument("path", help="Path to Flutter project root")
    parser.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    parser.add_argument("--fail-on", choices=("none", "fail", "warn"), default="fail")
    args = parser.parse_args(argv)

    root = Path(args.path).resolve()
    if not root.exists():
        print(f"Error: path does not exist: {root}", file=sys.stderr)
        return 2

    findings = audit_project(root)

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
