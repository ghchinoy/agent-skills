---
name: flutter-jank-assessor
description: "Assesses Flutter and Dart application launch latency, steady-state frame budgets (60Hz/120Hz), widget rebuild blast radius, and memory leaks. Finds synchronous I/O in main()/build(), root ListenableBuilder rebuild storms, eager scroll lists, Impeller/saveLayer hot loops, undisposed controllers, and missing strict analysis. Pairs zero-dep Python static scanning and dart analyze/DCM with official dart mcp-server inspection, profile traces, leak_tracker_flutter_testing, and integration_test frame-budget oracles."
license: Apache-2.0
compatibility: Requires python3; works best with Dart SDK 3.9+ (dart mcp-server) and Flutter CLI.
metadata:
  author: ghchinoy
  version: "1.1.0"
---

# Flutter Jank & Performance Assessor

A launch-time, frame-budget, and memory-leak performance reviewer for Flutter applications (mobile, web, and desktop; Impeller / Skia). Targets **zero-jank cold launch** (render the first frame immediately, hydrate asynchronously) and **consistent 60Hz (`<= 16.6ms`) / 120Hz ProMotion (`<= 8.3ms`) steady-state frames**.

## Guiding Principle

> Keep `main()` and `Widget.build()` pure, non-blocking, and narrowly scoped. Never run synchronous disk/process I/O before `runApp()` or during `build()`, never wrap `MaterialApp`/`MacosApp` in a global `ListenableBuilder`, offload heavy JSON/parsing to `Isolate.run()`, and always dispose controllers and subscriptions deterministically.

## Official Ecosystem Alignment (Use Together)

- **Official MCP Servers:**
  - **`dart mcp-server`** (Dart SDK 3.9+, `command: "dart", args: ["mcp-server"]`): Use `analyze_files`, `launch_app`, `dtd`, `vm_service`, `widget_inspector` (`get_widget_tree`), `get_runtime_errors`, `get_app_logs`, and `run_tests`.
  - **Developer Knowledge MCP:** Use for live `docs.flutter.dev/perf/best-practices` and `docs.flutter.dev/app-architecture` verification.
- **Official Skills (complement, do not duplicate):**
  - **`flutter/agent-plugins`** (`npx skills add flutter/agent-plugins --skill '*' --agent universal --yes`) — Use for widget/integration test authoring, state-management scaffolding, and `flutter-fix-layout-issues`.
  - **`dart-lang/skills`** (`npx skills add dart-lang/skills --skill '*' --agent universal --yes`) — Use for static analysis remediation and Dart language idioms.
- **Layered Static Analysis & Leak Detection:**
  - **Always-on Tier 1:** `scripts/audit_flutter_perf.py` + `dart analyze` (via `dart mcp-server` `analyze_files` or `flutter analyze`).
  - **Native Dart Analyzer Plugins (Dart 3.10+):** Prefer native analyzer plugins (e.g., open-source **`saropa_lints`**) over legacy two-process `custom_lint` for in-IDE leak/performance lints.
  - **Optional Enterprise Linter:** If **DCM (`dcm.dev`)** is installed (`command -v dcm`), run `dcm analyze lib` for 450+ rebuild/complexity/unused-code rules.
  - **Official Leak Oracle:** Use **`leak_tracker_flutter_testing`** (from the Dart team) in Tier 3 tests to fail CI on undisposed `ChangeNotifier` / `TextEditingController` / `ScrollController` / `FocusNode` / `AnimationController` instances.
- **Companion Plugins in `agent-skills`:**
  - Pair with **`flutter-ui-reviewer`** (`flutter-ui-craft`) for accessibility, contrast, and desktop HIG compliance.
  - Pair with **`quick-bounce-assessor`** (`macos-performance`) when auditing the native Swift host runner in `macos/Runner/` (`SWIFT_STRICT_CONCURRENCY`, native launch path).

---

## Bundled Auditors, Oracles & References

- [`references/FLUTTER_PERF_CATALOG.md`](references/FLUTTER_PERF_CATALOG.md) — Complete `FLPF-*` anti-pattern → detection → fix catalog grounded in `docs.flutter.dev/perf/best-practices`.
- [`references/StartupTimeline.dart`](references/StartupTimeline.dart) — Drop-in `dart:developer` `Timeline.startSync`/`finishSync` + deferred post-first-frame bootstrap helper.
- [`scripts/audit_flutter_perf.py`](scripts/audit_flutter_perf.py) — Tier 1 zero-dependency Python 3 Dart lexical scanner + `analysis_options.yaml` strictness checker (`text`, `json`, `sarif`); verified by [`scripts/test_audit_flutter_perf.py`](scripts/test_audit_flutter_perf.py).
- [`scripts/profile_flutter_trace.sh`](scripts/profile_flutter_trace.sh) — Tier 2 headless `flutter run --profile --trace-startup` / `flutter drive` runner and `start_up_info.json` + `timeline_summary.json` budget parser (`60Hz`/`120Hz`, `text`/`json`); verified by [`scripts/test_profile_flutter_trace.py`](scripts/test_profile_flutter_trace.py).
- [`assets/analysis_options_perf.yaml`](assets/analysis_options_perf.yaml) — Strict performance & resource-lifecycle `analysis_options.yaml` template.
- [`assets/perf_oracle_test.dart`](assets/perf_oracle_test.dart) — Tier 3 drop-in runtime oracle combining **`leak_tracker_flutter_testing`** (widget tests) and **`integration_test` `binding.traceAction()`** (frame-budget profiling).

---

## What It Assesses

1. **Cold Launch & Main-Isolate I/O (`FLPF-LCH-01..02`)** — Synchronous filesystem/process I/O (`existsSync`, `statSync`, `lastModifiedSync`, `readAsStringSync`, `Process.runSync`) in `main()` or `build()`, and multiple sequential blocking `await` calls before `runApp()`.
2. **Rebuild Blast Radius & Per-Build Allocations (`FLPF-RBLD-01..02`)** — Root `ListenableBuilder`/`AnimatedBuilder`/`Consumer` wrapping `MaterialApp`/`CupertinoApp`/`MacosApp`, and `TextEditingController`/`ScrollController`/`FocusNode`/`RegExp`/`DateFormat` allocated inside `build()`.
3. **Eager Scroll Views (`FLPF-LIST-01`)** — `SingleChildScrollView` + `Column(children: items.map(...))` over unbounded collections instead of lazy `ListView.builder` / `SliverList`.
4. **Impeller & Raster Hot Loops (`FLPF-RND-01..02`)** — `BackdropFilter`, `ImageFilter.blur`, `Opacity` (`saveLayer()`), `IntrinsicWidth`/`IntrinsicHeight` inside `itemBuilder` loops, and sub-100ms `Timer.periodic` driving UI updates instead of `Ticker`/`AnimationController`.
5. **Memory Leaks (`FLPF-LEAK-01`)** — `State<...>` classes owning controllers or `StreamSubscription`s without `.dispose()` / `.cancel()` in `dispose()`.
6. **Isolate Offloading & Architecture (`FLPF-ISO-01`, `FLPF-ARC-01`)** — Heavy `jsonDecode` in `build()`/loops without `Isolate.run()`, god-object `ChangeNotifier`/`State` classes (> 500 lines), and missing strict Dart analyzer flags (`strict-casts`, `strict-inference`).

---

## How to Run

### Step 1: Tier 1 Static Source & Analyzer Audit
1. Run the zero-dependency Python scanner against the Flutter project root:
   ```bash
   ./scripts/audit_flutter_perf.py /path/to/flutter_app
   ./scripts/audit_flutter_perf.py /path/to/flutter_app --format json --fail-on fail
   ./scripts/audit_flutter_perf.py /path/to/flutter_app --format sarif
   ```
2. Run `dart analyze` (prefer **`dart mcp-server`'s `analyze_files`** if attached; otherwise `flutter analyze`).
3. If **DCM** is installed (`command -v dcm`), run `dcm analyze lib` and include any performance/memory findings.
4. Confirm every static lead by reading the flagged `file:line` and verifying whether it runs on the first-frame path or inside a hot rebuild loop.

### Step 2: Tier 2 Live Profiling (`dart mcp-server` + Profile Mode)
> Always measure frame timings and cold launch in **`--profile`** (or `--release`) mode on a real device — debug mode JIT/assertions distort performance metrics.

1. Use **`dart mcp-server`** (`launch_app`, `dtd`, `vm_service`, `widget_inspector`, `get_runtime_errors`) to inspect widget rebuild scopes and catch runtime exceptions.
2. Measure cold launch to first frame headlessly using the bundled tracer script:
   ```bash
   ./scripts/profile_flutter_trace.sh --mode startup --project /path/to/flutter_app --device macos --startup-budget-ms 1500
   # Or summarize an existing start_up_info.json / timeline_summary.json offline:
   ./scripts/profile_flutter_trace.sh --mode summarize --file build/timeline_summary.json --refresh-hz 120 --format json
   ```
3. Open **Flutter DevTools** (Performance & Memory tabs) to inspect `Timeline` spans (instrumented with `references/StartupTimeline.dart`), UI vs Raster thread frame times, and heap retention.

### Step 3: Tier 3 Automated Leak & Frame-Budget Oracles
1. Add `leak_tracker_flutter_testing` to `dev_dependencies` and adapt [`assets/perf_oracle_test.dart`](assets/perf_oracle_test.dart) so `flutter test` deterministically fails on any undisposed controller, `FocusNode`, or `ChangeNotifier`.
2. For CI frame-budget gating, run the `integration_test` `binding.traceAction(...)` harness in `--profile` mode and assert P90/P99 UI & raster build durations stay within `16.6ms` (60Hz) or `8.3ms` (120Hz).

---

## Report Format

Produce a structured report with:
- **One-line verdict** on cold-launch readiness, frame-budget safety, and leak hygiene.
- **Per finding:** `FAIL` / `WARN`, rule ID (`FLPF-*`), `file:line` (or trace metric), **Basis** (`Deterministic / Verified` vs `Heuristic`), explanation, and concrete Dart fix.
- **Phased remediation summary ordered by ROI:**
  1. Clear the first-frame and `build()` path (eliminate sync I/O, defer non-critical `main()` awaits, hoist allocations out of `build()`).
  2. Shrink rebuild blast radius (remove root `ListenableBuilder` around `*App`, switch to `ValueListenableBuilder` / `Selector` / scoped sub-notifiers).
  3. Protect steady-state 60/120Hz raster budgets (lazy `ListView.builder`/`SliverList`, remove `Opacity`/`BackdropFilter`/`Intrinsic*` from item builders, offload heavy `jsonDecode` to `Isolate.run()`).
  4. Lock in leak & type safety (`dispose()` all controllers, enable `leak_tracker_flutter_testing`, turn on `strict-casts` / `strict-inference`).
- **`Not Checked` section** clearly noting any skipped tiers (e.g., `--profile` hardware run, DCM, or `leak_tracker` integration).
