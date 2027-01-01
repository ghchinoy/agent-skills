---
name: flutter-ui-reviewer
description: "Comprehensive Flutter UI craft, accessibility (WCAG 2.1 AA), and desktop HIG compliance reviewer. Audits Dart widget trees, macOS MainMenu.xib / .app bundles, color contrast, PlatformMenuBar parity, and keyboard focus using a 3-tier pipeline: zero-dep Python static scanning + strict dart analyze (and optional DCM), live runtime inspection via the official dart mcp-server, and headless WidgetTester Semantics/contrast oracles. Complements official flutter/agent-plugins and dart-lang/skills."
license: Apache-2.0
compatibility: Requires python3; works best with Dart SDK 3.9+ (dart mcp-server) and Flutter CLI.
metadata:
  author: ghchinoy
  version: "1.0.0"
---

# Flutter UI Craft & Compliance Reviewer

Orchestrate an end-to-end UI craft, accessibility, and desktop ergonomics audit for Flutter applications (mobile, web, and desktop) across **Dart source code**, **platform runner assets (`MainMenu.xib` / `.app` bundles)**, **live running apps via `dart mcp-server`**, and **headless `WidgetTester` runtime oracles**.

## Official Ecosystem Alignment (Use Together)

This skill focuses on **deterministic UI craft, accessibility, color contrast, and desktop HIG auditing**. It deliberately complements — and does not duplicate — Google's official Flutter/Dart AI tooling:

- **Official MCP Servers:**
  - **`dart mcp-server`** (bundled in Dart SDK 3.9+, `command: "dart", args: ["mcp-server"]`): Primary engine for `analyze_files`, `dart_fix`, `dart_format`, `lsp`, `launch_app`, `hot_reload`, `dtd`, `widget_inspector` (`get_widget_tree`), `get_runtime_errors`, `run_tests`, and `flutter_driver_command`.
  - **Developer Knowledge MCP:** Use when available to ground API/migration lookups against live `docs.flutter.dev` and `dart.dev`.
- **Official Skills (install alongside this plugin for feature scaffolding):**
  - **`flutter/agent-plugins`** (`npx skills add flutter/agent-plugins --skill '*' --agent universal --yes`) — Use for responsive layout scaffolding, `GoRouter` navigation, `BLoC` state management, `json_serializable`, widget test authoring, and `flutter-fix-layout-issues`.
  - **`dart-lang/skills`** (`npx skills add dart-lang/skills --skill '*' --agent universal --yes`) — Use for Dart unit test authoring, static analysis remediation, pattern matching, and package dependency resolution.
- **Sibling & Companion Skills in `agent-skills`:**
  - Pair with sibling [`flutter-foundations`](../flutter-foundations/SKILL.md) (theming, WCAG AA dynamic color tokens, `Semantics`, Reduce Motion, High Contrast) and [`flutter-desktop-hig`](../flutter-desktop-hig/SKILL.md) (`PlatformMenuBar` parity, `MainMenu.xib`, `macos_ui`/`fluent_ui`/`yaru`, keyboard focus).
  - Pair with **`flutter-jank-assessor`** (`flutter-performance`) for cold-start, rebuild blast radius, `build()` I/O, and memory leak audits.
  - Pair with **`macos-hig-reviewer`** (`macos-hig`) when auditing outer native macOS window chrome, Liquid Glass, or compiled `.app` bundles on macOS.
  - Pair with **`design-composition-assessor`** (`visual-design`) for pixel-grounded screenshot composition critiques.

## The 3-Layer Flutter Design Canon ("Apple HIG Equivalent")

Evaluate every Flutter app against the layer matching its target design system:
1. **Cross-Platform Design System — Material Design 3 (`m3.material.io`):** M3 Adaptive Design window size classes (Compact / Medium / Expanded / Large / Extra-Large), canonical layouts (List-Detail, Supporting Pane, Feed), pointer/keyboard density, tonal contrast, and motion.
2. **Official Flutter Engineering & UX Canon (`docs.flutter.dev`):**
   - Adaptive & Responsive Design (`docs.flutter.dev/ui/layout/adaptive`) — `LayoutBuilder` constraints and input-modality adaptation (touch vs hover vs keyboard) over device-type switches.
   - Accessibility (`docs.flutter.dev/ui/accessibility-and-internationalization/accessibility`) — `Semantics`, `ExcludeSemantics`, `MergeSemantics`, focus traversal, `highContrastOf`, `disableAnimationsOf`, and `meetsGuideline(...)`.
3. **Platform-Native HIGs (when targeting native desktop/mobile fidelity):**
   - **macOS / iOS:** Apple HIG → `Cupertino` + `macos_ui` + `PlatformMenuBar` (`File`/`Edit`/`View` parity, `⌘,` Settings, `Settings` copy instead of `Preferences`).
   - **Windows:** Microsoft Fluent 2 (`fluent2.microsoft.design`) → `fluent_ui`.
   - **Linux / GNOME:** GNOME HIG (`developer.gnome.org/hig`) → `yaru` / `adwaita`.

---

## Bundled Auditors, Oracles & References

- [`references/FLUTTER_UI_RULE_CATALOG.md`](references/FLUTTER_UI_RULE_CATALOG.md) — Complete `FLUI-*` rule catalog with severities, false-positive guardrails, and idiomatic Dart fixes.
- [`scripts/audit_flutter_ui.py`](scripts/audit_flutter_ui.py) — Tier 1 zero-dependency Python 3 Dart lexical scanner + macOS `MainMenu.xib` + `.app` bundle auditor (`text`, `json`, `sarif`); verified by [`scripts/test_audit_flutter_ui.py`](scripts/test_audit_flutter_ui.py).
- [`scripts/check_contrast.py`](scripts/check_contrast.py) — Tier 1 zero-dependency offline WCAG 2.1, Material 3 & Apple HIG contrast calculator (supports Flutter `Color(0xAARRGGBB)` / `0xAARRGGBB`, `#RRGGBB`, `#RRGGBBAA`, `rgb()`, `rgba()`, `--backdrop` alpha compositing, and system presets).
- [`assets/analysis_options_strict.yaml`](assets/analysis_options_strict.yaml) — Strict Dart/Flutter `analysis_options.yaml` reference template (`strict-casts`, `strict-inference`, `strict-raw-types`, accessibility/const/async safety lints).
- [`assets/ui_oracle_test.dart`](assets/ui_oracle_test.dart) — Tier 3 drop-in headless `flutter test` runtime oracle (`SemanticsHandle`, `meetsGuideline(textContrastGuideline)`, `meetsGuideline(labeledTapTargetGuideline)`, Light + Dark `MediaQuery` pump, `disableAnimations`/`highContrast` smoke checks, and `Tab` focus traversal).

---

## Review Workflow

### Step 1: Tier 1 Static Source, Contrast & Analyzer Audit

1. Run the zero-dependency Python scanner against the Flutter project root (and optionally a compiled macOS `.app` bundle):
   ```bash
   ./scripts/audit_flutter_ui.py /path/to/flutter_app
   ./scripts/audit_flutter_ui.py /path/to/flutter_app --bundle /path/to/Build/App.app --format json
   ./scripts/audit_flutter_ui.py /path/to/flutter_app --format sarif --fail-on fail
   ```
2. Verify any suspect foreground/background color pairs deterministically (including Flutter `0xAARRGGBB` literals and translucent badges over light/dark backdrops):
   ```bash
   ./scripts/check_contrast.py --fg "0xFF2E7D32" --bg "0x264CAF50" --backdrop "#FFFFFF" --size 12
   ./scripts/check_contrast.py --fg "#9A9A9A" --bg "#DCDCDC" --size 11 --fail-below 4.5
   ```
3. Run the official Dart static analyzer — prefer **`dart mcp-server`'s `analyze_files`** tool if attached, otherwise run:
   ```bash
   flutter analyze
   ```
4. **Optional Enterprise Linter Auto-Detect:** If **DCM (Dart Code Metrics)** is installed (`command -v dcm`), run `dcm analyze lib` to catch additional widget/accessibility rules. Mention in `Not Checked` if DCM is not installed.

### Step 2: Tier 2 Live Running-App Inspection (`dart mcp-server`)

When `dart mcp-server` is connected and the app can launch locally:
1. Launch or attach to the running app (`launch_app` / `list_running_apps` → connect DTD).
2. Call **`get_runtime_errors`** and **`get_app_logs`** to catch `RenderFlex` overflows, missing `Overlay`/`Material` ancestors, or assertion failures (pair with `flutter-fix-layout-issues` from `flutter/agent-plugins` when overflows occur).
3. Call **`widget_inspector` (`get_widget_tree`)** to inspect live hierarchy depth, active `Semantics` nodes, and focusable widgets.
4. For macOS desktop targets, optionally run `macos-hig-reviewer`'s `hig-inspect.swift` to verify the outer native macOS window, `MainMenu` items, and capture PNG screenshots for multimodal visual review.

*CLI Fallback (without MCP):* Run `flutter run -d macos` (or target device) with `--print-dtd` or run `flutter test` golden/widget checks.

### Step 3: Tier 3 Headless `WidgetTester` Runtime Oracle (No OS Permissions Needed)

Unlike native OS Accessibility inspectors (which can hit macOS TCC blocks in headless CI), Flutter's `WidgetTester` executes a full headless layout + Semantics + contrast engine anywhere:
1. Adapt [`assets/ui_oracle_test.dart`](assets/ui_oracle_test.dart) into `test/accessibility/ui_oracle_test.dart` wrapping the app's key screens (or root shell).
2. Run via **`dart mcp-server`'s `run_tests`** or `flutter test test/accessibility/ui_oracle_test.dart`.
3. Note: Always dispose `SemanticsHandle` in a `try { ... } finally { handle.dispose(); }` block (never in `addTearDown`, which runs after `_endOfTestVerifications`).

### Step 4: Manual Semantic Craft Review

Verify the behavioral dimensions no static rule proves alone:
1. **Adaptive Input & Layout:** Desktop screens support hover cursors, right-click context menus, keyboard shortcuts (`⌘`/`Ctrl`), and `LayoutBuilder`-driven breakpoints rather than stretched phone layouts.
2. **Design Language Coherence:** Material 3 apps respect tonal surface hierarchy and M3 color roles; macOS apps using `macos_ui` maintain native two-layer sidebar/content separation, `PlatformMenuBar` parity (`File`/`Edit`/`View`), and macOS `Settings` (`⌘,`) conventions.
3. **Accessibility Ergonomics:** VoiceOver/TalkBack labels are concise and never duplicated (watch out for `Semantics(label: ...)` wrapping `Tooltip`/`MacosTooltip` — add `excludeSemantics: true` on the outer `Semantics`), and Dark Mode + High Contrast + Reduced Motion remain fully legible.

---

## Report Format

Produce a structured report grouped by severity with exact `file:line` evidence, concrete Dart fixes, an explicit **Basis** tag (`Deterministic / Verified` for `check_contrast.py`, `dart analyze`, `WidgetTester`, or `dart mcp-server` runtime checks; `Heuristic` for static scanner leads verified in source; `Judgment Call` for design critique), and a closing **`Not Checked`** section listing skipped tiers (e.g., live MCP run, DCM, Dark Mode screenshots, or `.app` bundle):

| Severity | Meaning |
| :--- | :--- |
| **FAIL (Blocker)** | Unlabeled interactive icon controls (`FLUI-A11Y-01`, `FLUI-A11Y-02`), verified WCAG AA contrast failure `< 4.5:1` (`FLUI-CLR-02`), missing/broken macOS `PlatformMenuBar` (`FLUI-DESK-01`), broken `.app` `Info.plist` (`FLUI-BND-01`), or failing `WidgetTester` `meetsGuideline(...)` oracle. |
| **WARN (Actionable)** | Missing `disableAnimationsOf`/`highContrastOf` support (`FLUI-A11Y-03`), unadapted raw color literals in widgets (`FLUI-CLR-01`), default `MainMenu.xib` artifacts (`FLUI-DESK-02`), exposed `TODO`/no-op interactive controls (`FLUI-DESK-03`), or non-keyboard-focusable desktop `GestureDetector` (`FLUI-INP-01`). |
| **PASS** | Zero blockers across static, analyzer, contrast, and verified live/oracle checks. |
