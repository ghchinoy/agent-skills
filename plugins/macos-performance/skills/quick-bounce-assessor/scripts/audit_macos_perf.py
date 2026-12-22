#!/usr/bin/env python3
"""Zero-dependency macOS / SwiftUI performance static scanner (quick-bounce-assessor).

Audits SwiftUI/AppKit codebases and SwiftPM/Xcode build configurations for:
  LCH-*  Launch-path / main-actor synchronous I/O, blocking IPC, heavy init
  BDY-*  Per-render allocations, unstable ForEach identity, eager ScrollView stacks
  CNC-*  Swift 6 / strict concurrency posture, @unchecked Sendable, Swift 6.2 @concurrent
  ARC-*  God-object VMs (ObservableObject / @Observable), Combine sprawl, inline print()
  RND-*  High-frequency Timers mutating observed state, heavy effects in hot loops

Supports text, JSON, and SARIF 2.1.0 outputs.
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

TOOL_NAME = "audit_macos_perf"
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
    "LCH-01": ("FAIL", "Synchronous disk/decode I/O inside init() or App/View startup blocks first-frame ('quick bounce')."),
    "LCH-02": ("FAIL", "Blocking Process.waitUntilExit(), DispatchSemaphore.wait(), Thread.sleep, or synchronous Keychain IPC risks main-thread hangs."),
    "LCH-03": ("WARN", "static let shared singleton may perform synchronous I/O on first main-actor access."),
    "LCH-04": ("WARN", "applicationDidFinishLaunching / applicationWillFinishLaunching found; confirm no blocking work runs before first frame."),
    "BDY-01": ("WARN", "Formatter/encoder/decoder constructed inside a View file; hoist to static let or use FormatStyle."),
    "BDY-02": ("WARN", "Fresh UUID() generated inside SwiftUI body destabilizes view identity and forces subtree recreation."),
    "BDY-03": ("WARN", "Eager VStack/HStack wrapping ForEach inside ScrollView; prefer LazyVStack/LazyHStack, List, or Table."),
    "CNC-01": ("WARN", "Strict concurrency / Swift 6 language mode not detected in Package.swift, .xcodeproj, or .xcconfig."),
    "CNC-02": ("WARN", "nonisolated async func performing I/O without @concurrent or Task.detached stays on @MainActor under Swift 6.2+ Approachable Concurrency."),
    "CNC-03": ("WARN", "@unchecked Sendable bypasses compiler concurrency verification; confirm locking invariant or use Mutex/actor."),
    "ARC-01": ("WARN", "Large ObservableObject/@Observable file (>400 lines) is a candidate god-object ViewModel."),
    "ARC-02": ("WARN", "Combine sink/subject coordination detected; prefer structured async/await + AsyncStream for new pipelines."),
    "ARC-03": ("WARN", "Inline print() found in app code; prefer os.Logger for structured low-overhead diagnostics."),
    "RND-01": ("WARN", "Timer/DispatchSourceTimer detected; verify it does not mutate @Published/@Observable state at high frequency (use TimelineView/Canvas)."),
    "RND-02": ("WARN", "Expensive visual effect (.shadow/.blur/.glassEffect) inside ForEach/List/TimelineView hot loop degrades scroll/frame budget."),
    "OBS-01": ("WARN", "Reading an @Observable store/model selection property inside a ForEach closure registers N redundant observation dependencies; capture once before ForEach."),
    "OBS-02": ("WARN", "Non-Equatable struct stored as a property on an @Observable class fires observation notifications on every assignment even when unchanged; conform the struct to Equatable."),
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


def strip_swift(source: str) -> str:
    """Strip Swift comments (including nested /* */) and string literals, preserving line numbers."""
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

        if ch == "#":
            j = i
            while j < n and source[j] == "#":
                j += 1
            if j < n and source[j] == '"':
                hashes = j - i
                is_multiline = source[j : j + 3] == '"""'
                delim_len = 3 if is_multiline else 1
                end_marker = ('"""' if is_multiline else '"') + ("#" * hashes)
                out.append('"' + " " * (j + delim_len - i - 1))
                i = j + delim_len
                while i < n:
                    if source.startswith(end_marker, i):
                        out.append(" " * (len(end_marker) - 1) + '"')
                        i += len(end_marker)
                        break
                    out.append("\n" if source[i] == "\n" else " ")
                    i += 1
                continue

        if ch == '"':
            if source[i : i + 3] == '"""':
                out.append('"  ')
                i += 3
                while i < n:
                    if source[i] == "\\" and i + 1 < n:
                        out.append("\n" if source[i] == "\n" else " ")
                        out.append("\n" if source[i + 1] == "\n" else " ")
                        i += 2
                        continue
                    if source[i : i + 3] == '"""':
                        out.append('  "')
                        i += 3
                        break
                    out.append("\n" if source[i] == "\n" else " ")
                    i += 1
            else:
                out.append('"')
                i += 1
                while i < n:
                    c = source[i]
                    if c == "\\" and i + 1 < n:
                        out.append(" ")
                        out.append("\n" if source[i + 1] == "\n" else " ")
                        i += 2
                        continue
                    if c == '"':
                        out.append('"')
                        i += 1
                        break
                    out.append("\n" if c == "\n" else " ")
                    i += 1
            continue

        out.append(ch)
        i += 1

    return "".join(out)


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


def is_test_file(path: Path) -> bool:
    name = path.name
    return name.endswith("Tests.swift") or name.endswith("UITests.swift") or name.endswith("Benchmarks.swift")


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
            if fname.endswith(".swift") and fname != "Package.swift":
                p = Path(dirpath) / fname
                if not is_test_file(p):
                    files.append(p)
    return files


def check_concurrency_posture(root: Path, findings: list[Finding]) -> None:
    """Check Package.swift, .xcodeproj/project.pbxproj, and *.xcconfig for Swift 6 / StrictConcurrency."""
    if not root.is_dir():
        return

    config_files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS and not d.endswith(".app")]
        for fname in sorted(filenames):
            if fname == "Package.swift" or fname == "project.pbxproj" or fname.endswith(".xcconfig"):
                config_files.append(Path(dirpath) / fname)

    if not config_files:
        return

    enabled = False
    for cf in config_files:
        try:
            text = cf.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if cf.name == "Package.swift":
            if (
                re.search(r"swift-tools-version:\s*6\.", text)
                or re.search(r"swiftLanguageModes\s*:\s*\[[^\]]*\.v6", text)
                or "StrictConcurrency" in text
            ):
                enabled = True
                break
        else:
            if (
                re.search(r"SWIFT_STRICT_CONCURRENCY\s*=\s*(?:targeted|complete)\b", text)
                or re.search(r"SWIFT_VERSION\s*=\s*\"?6(?:\.\d+)?\"?", text)
            ):
                enabled = True
                break

    if not enabled:
        try:
            rel = config_files[0].relative_to(root).as_posix()
        except ValueError:
            rel = config_files[0].as_posix()
        findings.append(
            Finding(
                rule="CNC-01",
                severity="WARN",
                file=rel,
                line=1,
                message="Neither Swift 6 language mode nor StrictConcurrency (targeted/complete) was found in build configuration.",
                remediation="Enable SWIFT_STRICT_CONCURRENCY = targeted -> complete (or adopt Swift 6 language mode) per target so concurrency invariants are compiler-checked.",
            )
        )


def find_action_closure_ranges(body: str) -> list[tuple[int, int]]:
    """Locate SwiftUI event/action closure brace ranges inside a view body.

    Reads of @Observable properties inside tap/submit/lifecycle closures execute on
    user interaction rather than during SwiftUI body evaluation and should not be
    flagged by OBS-01, while reads inside `label: { ... }` view builders are kept.
    """
    ranges: list[tuple[int, int]] = []

    # 1. Event-handler & imperative task closures
    for _, open_i, close_i in find_call_blocks(
        body,
        r"(?:\.(?:onTapGesture|onSubmit|onAppear|onDisappear|onChange|onHover|onDelete|onMove)\b|\bTask(?:\.detached)?\b)",
    ):
        ranges.append((open_i, close_i))

    # 2. Explicit `action: { ... }` parameters
    for m in re.finditer(r"\baction\s*:\s*\{", body):
        open_i = m.end() - 1
        close_i = find_matching_brace(body, open_i)
        if close_i != -1:
            ranges.append((open_i, close_i))

    # 3. Button(...) { <action> } or Button { <action> } label: { <view> }
    for m in re.finditer(r"\bButton\b", body):
        pos = m.end()
        while pos < len(body) and body[pos] in " \t\r\n":
            pos += 1
        has_args = False
        if pos < len(body) and body[pos] == "(":
            has_args = True
            pdepth = 0
            arg_start = pos
            while pos < len(body):
                if body[pos] == "(":
                    pdepth += 1
                elif body[pos] == ")":
                    pdepth -= 1
                    if pdepth == 0:
                        pos += 1
                        break
                pos += 1
            # If Button(action: ...) already had an explicit action: arg, trailing `{ ... }` is the label!
            if re.search(r"\baction\s*:", body[arg_start:pos]):
                continue
            while pos < len(body) and body[pos] in " \t\r\n":
                pos += 1
        if pos < len(body) and body[pos] == "{":
            close_i = find_matching_brace(body, pos)
            if close_i != -1:
                after = body[close_i + 1 : close_i + 40].lstrip()
                if has_args or after.startswith("label:"):
                    ranges.append((pos, close_i))

    return ranges


def scan_swift_file(path: Path, rel_path: str, findings: list[Finding]) -> None:
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return

    code = strip_swift(raw)
    line_count = raw.count("\n") + (0 if raw.endswith("\n") or raw == "" else 1)
    is_view_file = bool(re.search(r":\s*[^{]*\bView\b", code)) and bool(re.search(r"\bvar\s+body\s*:\s*some\s+View\b", code))

    # --- LCH-01: Synchronous I/O inside init() -------------------------------
    sync_io_re = re.compile(
        r"\b(?:Data\s*\(\s*contentsOf\s*:|String\s*\(\s*contentsOf\s*:|contentsOfDirectory\s*\(|JSONDecoder\s*\(\s*\)\s*\.decode\s*\(|PropertyListDecoder\s*\(\s*\)\s*\.decode\s*\()"
    )
    for m in re.finditer(r"\binit\s*[?!]?\s*\([^)]*\)\s*(?:throws\s*)?\{", code):
        open_i = m.end() - 1
        close_i = find_matching_brace(code, open_i)
        if close_i == -1:
            continue
        body = code[open_i:close_i]
        # Skip if the I/O is explicitly wrapped inside Task { ... } / Task.detached { ... }
        task_blocks = find_call_blocks(body, r"\bTask(?:\.detached)?\b")
        io_m = sync_io_re.search(body)
        if io_m and not any(o < io_m.start() < c for _, o, c in task_blocks):
            findings.append(
                Finding(
                    rule="LCH-01",
                    severity="FAIL",
                    file=rel_path,
                    line=line_at(code, open_i + io_m.start()),
                    message=f"Synchronous I/O `{io_m.group(0).strip()}` inside init() can block first-frame launch.",
                    remediation="Keep init() lightweight with placeholder state and move disk/decode work into an off-main async task triggered after first frame (.task).",
                )
            )

    # --- LCH-02: Blocking IPC / subprocess / semaphore / sleep ---------------
    blocking_patterns = [
        (r"\.waitUntilExit\s*\(\s*\)", "Process.waitUntilExit()"),
        (r"\bDispatchSemaphore\b[\s\S]{0,120}\.wait\s*\(", "DispatchSemaphore.wait()"),
        (r"\bThread\.sleep\s*\(", "Thread.sleep(...)"),
        (r"\bDispatchQueue\.main\.sync\s*\{", "DispatchQueue.main.sync"),
        (r"\bSecItemCopyMatching\s*\(", "SecItemCopyMatching(...)"),
    ]
    for pat, label in blocking_patterns:
        for m in re.finditer(pat, code):
            # Ignore if clearly inside Task.detached or @concurrent
            prefix = code[max(0, m.start() - 250) : m.start()]
            if "Task.detached" in prefix or "@concurrent" in prefix:
                continue
            findings.append(
                Finding(
                    rule="LCH-02",
                    severity="FAIL",
                    file=rel_path,
                    line=line_at(code, m.start()),
                    message=f"Blocking call `{label}` risks stalling @MainActor or causing macOS App Hangs.",
                    remediation="Use async terminationHandler continuations or offload blocking subprocess/Keychain IPC to a @concurrent / Task.detached background executor.",
                )
            )

    # --- LCH-03: static let shared singletons --------------------------------
    for m in re.finditer(r"\bstatic\s+let\s+shared\s*=", code):
        findings.append(
            Finding(
                rule="LCH-03",
                severity="WARN",
                file=rel_path,
                line=line_at(code, m.start()),
                message="Singleton `static let shared` detected; verify its initializer performs zero disk/env/Keychain I/O.",
                remediation="Keep singleton init cheap and expose an explicit async load() awaited off the launch path.",
            )
        )

    # --- LCH-04: AppDelegate launch hooks ------------------------------------
    for m in re.finditer(r"\bfunc\s+application(?:Will|Did)FinishLaunching\b", code):
        findings.append(
            Finding(
                rule="LCH-04",
                severity="WARN",
                file=rel_path,
                line=line_at(code, m.start()),
                message="AppDelegate launch hook detected; confirm heavy initialization is deferred past first frame.",
                remediation="Defer non-critical startup probes to an async Task(priority: .utility) after showing the primary window.",
            )
        )

    # --- BDY-01 & BDY-02: Per-render allocations & UUID() in body ------------
    if is_view_file:
        for _, open_i, close_i in find_call_blocks(code, r"\bvar\s+body\s*:\s*some\s+View\b"):
            body = code[open_i:close_i]
            for m in re.finditer(
                r"\b(?:DateFormatter|NumberFormatter|ISO8601DateFormatter|JSONEncoder|JSONDecoder)\s*\(\s*\)",
                body,
            ):
                findings.append(
                    Finding(
                        rule="BDY-01",
                        severity="WARN",
                        file=rel_path,
                        line=line_at(code, open_i + m.start()),
                        message=f"Per-render allocation `{m.group(0)}` inside SwiftUI body.",
                        remediation="Hoist formatters/codecs to `private static let` or use Swift's value-type FormatStyle / `.formatted(...)`.",
                    )
                )
            for m in re.finditer(r"\bUUID\s*\(\s*\)", body):
                findings.append(
                    Finding(
                        rule="BDY-02",
                        severity="WARN",
                        file=rel_path,
                        line=line_at(code, open_i + m.start()),
                        message="Fresh `UUID()` allocated inside SwiftUI body risks unstable view identity and excessive diff churn.",
                        remediation="Store stable IDs on your Identifiable model values at creation time rather than inside `body`.",
                    )
                )

    # --- BDY-03: Eager VStack/HStack over ForEach inside ScrollView ----------
    scroll_blocks = find_call_blocks(code, r"\bScrollView\b")
    for _, s_open, s_close in scroll_blocks:
        scroll_body = code[s_open:s_close]
        for _, st_open, st_close in find_call_blocks(scroll_body, r"\b(?:VStack|HStack)\b"):
            stack_body = scroll_body[st_open:st_close]
            if re.search(r"\bForEach\s*\(", stack_body):
                findings.append(
                    Finding(
                        rule="BDY-03",
                        severity="WARN",
                        file=rel_path,
                        line=line_at(code, s_open + st_open),
                        message="Eager VStack/HStack wrapping ForEach inside ScrollView materializes all rows upfront.",
                        remediation="Replace with LazyVStack/LazyHStack (or List/Table) if the collection can grow beyond a handful of static items.",
                    )
                )

    # --- CNC-02: Swift 6.2+ nonisolated async I/O without @concurrent --------
    for m in re.finditer(r"\bnonisolated\s+(?:private\s+|internal\s+|public\s+)?func\s+[A-Za-z_][A-Za-z0-9_]*[^{]*\basync\b[^{]*\{", code):
        sig_start = max(0, m.start() - 40)
        sig_context = code[sig_start : m.end()]
        if "@concurrent" in sig_context:
            continue
        open_i = m.end() - 1
        close_i = find_matching_brace(code, open_i)
        if close_i == -1:
            continue
        body = code[open_i:close_i]
        heavy_decode_re = re.compile(r"\b(?:JSONDecoder|JSONEncoder|PropertyListDecoder)\b[\s\S]{0,160}\.(?:decode|encode)\s*\(")
        if (sync_io_re.search(body) or heavy_decode_re.search(body)) and "Task.detached" not in body:
            findings.append(
                Finding(
                    rule="CNC-02",
                    severity="WARN",
                    file=rel_path,
                    line=line_at(code, m.start()),
                    message="nonisolated async func performs I/O without `@concurrent` or `Task.detached`.",
                    remediation="Under Swift 6.2+ (NonisolatedNonsendingByDefault), plain `nonisolated async` inherits @MainActor from callers. Mark with `@concurrent` or run I/O inside `Task.detached`.",
                )
            )

    # --- CNC-03: @unchecked Sendable -----------------------------------------
    for m in re.finditer(r"@unchecked\s+Sendable\b", code):
        findings.append(
            Finding(
                rule="CNC-03",
                severity="WARN",
                file=rel_path,
                line=line_at(code, m.start()),
                message="`@unchecked Sendable` bypasses compiler data-race verification.",
                remediation="Prefer compiler-checked Sendable types, actors, or Synchronization.Mutex (macOS 15+); document the lock invariant if @unchecked is required.",
            )
        )

    # --- ARC-01: God-object ViewModel (>400 lines, ObservableObject OR @Observable) ---
    if line_count > 400 and re.search(r"\bObservableObject\b|@Observable\b", code):
        findings.append(
            Finding(
                rule="ARC-01",
                severity="WARN",
                file=rel_path,
                line=1,
                message=f"Large observable model ({line_count} lines) is a candidate god-object ViewModel.",
                remediation="Keep the @MainActor ViewModel thin and extract plain Sendable domain/orchestration services.",
            )
        )

    # --- ARC-02: Combine coordination sprawl ---------------------------------
    for m in re.finditer(r"\.sink\s*\(|\bPassthroughSubject\b|\bCurrentValueSubject\b", code):
        findings.append(
            Finding(
                rule="ARC-02",
                severity="WARN",
                file=rel_path,
                line=line_at(code, m.start()),
                message=f"Combine primitive `{m.group(0).strip()}` used; prefer structured async/await + AsyncStream for new coordination.",
                remediation="Use AsyncStream or async methods on Sendable services/actors instead of expanding Combine pipelines.",
            )
        )

    # --- ARC-03: Inline print() ----------------------------------------------
    for m in re.finditer(r"(?<![A-Za-z0-9_.])print\s*\(", code):
        findings.append(
            Finding(
                rule="ARC-03",
                severity="WARN",
                file=rel_path,
                line=line_at(code, m.start()),
                message="Inline `print()` call found in app code.",
                remediation="Replace with `os.Logger` (structured, privacy-aware, near-zero overhead when filtered).",
            )
        )

    # --- RND-01: Timers driving UI invalidations -----------------------------
    for m in re.finditer(r"\b(?:Timer\s*\(\s*timeInterval\s*:|Timer\.scheduledTimer\s*\(|DispatchSourceTimer\b)", code):
        findings.append(
            Finding(
                rule="RND-01",
                severity="WARN",
                file=rel_path,
                line=line_at(code, m.start()),
                message=f"Timer `{m.group(0).strip()}` detected; verify it does not mutate @Published/@Observable state at 20–60 Hz.",
                remediation="Use `TimelineView` + `Canvas` for continuous visuals and coalesce state publications.",
            )
        )

    # --- RND-02: Expensive visual effects inside hot loops -------------------
    hot_blocks = find_call_blocks(code, r"\b(?:ForEach|TimelineView)\b")
    for _, open_i, close_i in hot_blocks:
        body = code[open_i:close_i]
        for m in re.finditer(r"\.(?:shadow|blur|glassEffect)\s*\(", body):
            findings.append(
                Finding(
                    rule="RND-02",
                    severity="WARN",
                    file=rel_path,
                    line=line_at(code, open_i + m.start()),
                    message=f"Expensive visual modifier `{m.group(0).strip()}` inside ForEach/TimelineView hot loop.",
                    remediation="Avoid per-row offscreen GPU passes (.shadow/.blur/.glassEffect) inside scrolling or animating loops; keep content rows flat or render in Canvas.",
                )
            )

    # --- OBS-01: Per-iteration store/model property read inside ForEach ------
    if is_view_file:
        for _, open_i, close_i in find_call_blocks(code, r"\bForEach\b"):
            body = code[open_i:close_i]
            action_ranges = find_action_closure_ranges(body)
            # Flag reads like `store.selectedIncidentID` / `viewModel.activeID` / `manager.selectedID` inside ForEach
            # view builders while ignoring mutations and imperative Button/tap action closures.
            for m in re.finditer(
                r"\b(?:store|viewModel|manager|model|session)\.(?:selected|active|focused|current)[A-Za-z0-9_]*\b(?!\s*=[^=])",
                body,
            ):
                # Skip if on the LHS of an assignment (`==` is a read and SHOULD be flagged!)
                after = body[m.end() : m.end() + 4].lstrip()
                if after.startswith("=") and not after.startswith("=="):
                    continue
                # Skip reads inside Button/tap/event action closures (executed on click, not during body eval)
                if any(a_open < m.start() < a_close for a_open, a_close in action_ranges):
                    continue
                findings.append(
                    Finding(
                        rule="OBS-01",
                        severity="WARN",
                        file=rel_path,
                        line=line_at(code, open_i + m.start()),
                        message=f"Reading `{m.group(0)}` directly inside ForEach registers N redundant @Observable dependencies per body pass.",
                        remediation="Capture the value once at the top of `body` (e.g., `let selectedID = store.selectedID`) and pass the captured value into the row.",
                    )
                )

    # --- OBS-02: Non-Equatable struct stored on @Observable class ------------
    non_eq_structs: set[str] = set()
    for sm in re.finditer(r"\bstruct\s+([A-Z][A-Za-z0-9_]*)(?:\s*:\s*([^{]+))?\s*\{", code):
        sname = sm.group(1)
        conformances = sm.group(2) or ""
        if not re.search(r"\b(?:Equatable|Hashable|View|App|Scene|Commands|FileDocument|Layout|ButtonStyle|LabelStyle|NSViewRepresentable)\b", conformances):
            non_eq_structs.add(sname)

    if non_eq_structs and "@Observable" in code:
        for om in re.finditer(r"@Observable\b[\s\S]{0,80}\bclass\s+[A-Z][A-Za-z0-9_]*[^{]*\{", code):
            open_i = om.end() - 1
            close_i = find_matching_brace(code, open_i)
            if close_i == -1:
                continue
            class_body = code[open_i:close_i]
            for sname in sorted(non_eq_structs):
                # Matches `var prop = StructName(` or `var prop: StructName`
                pm = re.search(rf"\bvar\s+[A-Za-z_][A-Za-z0-9_]*\s*(?::\s*{sname}\b|=\s*{sname}\s*\()", class_body)
                if pm:
                    prefix = class_body[max(0, pm.start() - 40) : pm.start()]
                    if "@ObservationIgnored" in prefix:
                        continue
                    findings.append(
                        Finding(
                            rule="OBS-02",
                            severity="WARN",
                            file=rel_path,
                            line=line_at(code, open_i + pm.start()),
                            message=f"Stored property uses non-Equatable struct `{sname}` on an @Observable class; every assignment unconditionally notifies observers.",
                            remediation=f"Conform `{sname}` to `Equatable` (or mark internal non-UI state `@ObservationIgnored`) so unchanged assignments skip redundant view updates.",
                        )
                    )


def filter_findings(findings: list[Finding], only_prefixes: list[str] | None) -> list[Finding]:
    if not only_prefixes:
        return findings
    prefixes = tuple(p.upper() for p in only_prefixes)
    return [f for f in findings if f.rule.startswith(prefixes)]


def format_sarif(findings: list[Finding]) -> dict[str, Any]:
    rules = []
    for rule_id in sorted({f.rule for f in findings}):
        default_sev, desc = RULE_DOCS.get(rule_id, ("WARN", rule_id))
        rules.append(
            {
                "id": rule_id,
                "shortDescription": {"text": desc},
                "defaultConfiguration": {"level": "error" if default_sev == "FAIL" else "warning"},
            }
        )
    results = [
        {
            "ruleId": f.rule,
            "level": "error" if f.severity == "FAIL" else "warning",
            "message": {"text": f"{f.message} Fix: {f.remediation}"},
            "locations": [
                {
                    "physicalLocation": {
                        "artifactLocation": {"uri": f.file},
                        "region": {"startLine": max(f.line, 1)},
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


def format_text(findings: list[Finding], files_scanned: int) -> str:
    fails = [f for f in findings if f.severity == "FAIL"]
    warns = [f for f in findings if f.severity == "WARN"]
    lines = [
        f"macOS Performance Audit ({TOOL_NAME} v{TOOL_VERSION})",
        f"Scanned: {files_scanned} Swift file(s)",
        f"Summary: {len(fails)} FAIL, {len(warns)} WARN",
        "",
    ]
    if not findings:
        lines.append("[PASS] Zero static quick-bounce / render-budget findings.")
        return "\n".join(lines)

    for f in findings:
        lines.append(f"[{f.severity}] {f.rule} {f.file}:{f.line}")
        lines.append(f"  {f.message}")
        lines.append(f"  Fix: {f.remediation}")
    return "\n".join(lines)


def run_audit(target: Path, only: list[str] | None = None) -> tuple[list[Finding], int]:
    findings: list[Finding] = []
    swift_files = collect_swift_files(target)
    base = target if target.is_dir() else target.parent

    check_concurrency_posture(target, findings)
    for sf in swift_files:
        try:
            rel = sf.relative_to(base).as_posix()
        except ValueError:
            rel = sf.as_posix()
        scan_swift_file(sf, rel, findings)

    filtered = filter_findings(findings, only)
    filtered.sort(key=lambda x: (0 if x.severity == "FAIL" else 1, x.rule, x.file, x.line))
    return filtered, len(swift_files)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Static quick-bounce launch, concurrency, and render-budget auditor for macOS SwiftUI/AppKit apps."
    )
    parser.add_argument("target", nargs="?", default=".", help="Swift file or project directory to scan (default: '.').")
    parser.add_argument("--format", choices=("text", "json", "sarif"), default="text", help="Output format.")
    parser.add_argument(
        "--fail-on",
        choices=("fail", "warn", "none"),
        default="none",
        help="Exit non-zero on severity threshold (default: none — advisory).",
    )
    parser.add_argument("--only", default=None, help="Comma-separated rule prefixes to filter (e.g. LCH,BDY,CNC,RND).")
    args = parser.parse_args(argv)

    target = Path(args.target)
    if not target.exists():
        print(f"Error: path does not exist: {target}", file=sys.stderr)
        return 2

    only_list = [p.strip() for p in args.only.split(",") if p.strip()] if args.only else None
    findings, files_scanned = run_audit(target, only_list)

    if args.format == "json":
        payload = {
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
    elif args.format == "sarif":
        print(json.dumps(format_sarif(findings), indent=2))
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
    sys.exit(main())
