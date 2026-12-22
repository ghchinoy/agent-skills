---
name: quick-bounce-assessor
description: "Assesses macOS/SwiftUI app launch and runtime performance. Evaluates first-frame ('quick bounce') readiness by finding synchronous main-actor I/O and blocking IPC on the launch path, Swift 6 / 6.2+ concurrency posture (including @concurrent off-main rules), view-model vs business-logic separation, and steady-state render budgets (high-frequency timers, eager scroll stacks, Liquid Glass/shadow hot loops, per-body allocations). Pairs static scanning with headless xctrace Instruments profiling and XCTMetric runtime oracles."
license: Apache-2.0
metadata:
  author: ghchinoy
  version: "2.2.0"
---

# Quick Bounce Assessor

A launch-time and runtime performance reviewer for macOS applications (SwiftUI and AppKit, macOS 15–27+ / Swift 6–6.2+). The **"quick bounce"** is cold launch latency to the first rendered, responsive frame — a clean bounce off the Dock icon.

## Guiding Principle

> At the earliest point in the lifecycle, move all non-main-actor-necessary work **off** `@MainActor` so a single SwiftUI/AppKit frame renders immediately. Publish results back to `@MainActor` when ready — and on Swift 6.2+ (`NonisolatedNonsendingByDefault`), explicitly mark background async work `@concurrent` (or run inside `Task.detached`) so it does not inherit `@MainActor`.

## Bundled Auditors, Oracles & References

- `references/PERF_CATALOG.md` — Complete anti-pattern → detection → fix catalog (`LCH-*`, `BDY-*`, `CNC-*`, `ARC-*`, `RND-*`, `OBS-*`) updated for Swift 6.2+ concurrency, `@Observable` internals, AppKit `Equatable` bridging, and macOS 26+ Liquid Glass render budgets.
- `references/LaunchSignpost.swift` — Drop-in `OSSignposter` + `@Observable` off-main async bootstrap pattern for measuring cold-start to first frame (`FirstFrame` and `HydrateWorkspace` intervals).
- `scripts/audit_macos_perf.py` — Tier 1 zero-dependency Python 3 Swift lexical scanner + `Package.swift`/`.xcodeproj`/`.xcconfig` concurrency checker (supports `text`, `json`, and `sarif` output); verified by `scripts/test_audit_macos_perf.py` and also reachable via the backward-compatible wrapper `scripts/scan_launch_path.sh`.
- `scripts/profile_xctrace.sh` — Tier 2 headless `xcrun xctrace` CLI wrapper for recording `App Launch`, `Time Profiler`, `SwiftUI`, and `Animation Hitches` Instruments traces and exporting TOC XML summaries.
- `assets/PerfOracleUITests.swift` — Tier 3 drop-in `XCTMetric` runtime oracle (`XCTApplicationLaunchMetric(waitUntilResponsive: true)`, `XCTClockMetric`, `XCTCPUMetric`, `XCTMemoryMetric`, and `XCTOSSignpostMetric`).

*Companion plugin:* Pair with `macos-hig` (`macos-hig-foundations`, `macos-hig-reviewer`) when auditing Liquid Glass layers, layout chrome, and accessibility alongside performance.

---

## What It Assesses

1. **Launch path & main-actor blocking (`LCH-01..04`)** — Synchronous disk/JSON reads inside `init()` reached from `@StateObject`/`@State`, blocking `Process.waitUntilExit()` / `DispatchSemaphore.wait()` / `Thread.sleep` / `SecItemCopyMatching` Keychain IPC, I/O inside `static let shared` singletons, and heavy work in `applicationDidFinishLaunching`.
2. **Blocking & allocating in `body` (`BDY-01..03`)** — Per-render `DateFormatter`/`JSONEncoder`/`JSONDecoder`/`NumberFormatter` allocations, fresh `UUID()` identity churn in `body`, and eager `VStack`/`HStack` wrapping `ForEach` inside `ScrollView`.
3. **Swift 6 / 6.2+ concurrency posture (`CNC-01..03`)** — Swift 6 language mode or `SWIFT_STRICT_CONCURRENCY` adoption across `Package.swift`/`.xcodeproj`/`.xcconfig`, Swift 6.2+ `nonisolated async` functions silently inheriting `@MainActor` without `@concurrent` / `Task.detached`, and unverified `@unchecked Sendable` promises.
4. **View-model & observation architecture (`ARC-01..03`)** — God-object `ObservableObject` or `@Observable` VMs (>400 lines), `actor` over-use vs. plain `Sendable` services, Combine coordination sprawl vs. `AsyncStream`, and inline `print()` vs. `os.Logger`.
5. **Steady-state render budget & Liquid Glass (`RND-01..02`)** — High-frequency `Timer`/`DispatchSourceTimer` mutating observed state instead of `TimelineView`/`Canvas`, and expensive `.shadow`/`.blur`/`.glassEffect` modifiers inside `ForEach`/`TimelineView` hot loops.
6. **SwiftUI `@Observable` & AppKit bridge internals (`OBS-01..03`)** — Per-iteration `@Observable` reads inside `ForEach` closures (capture once before `ForEach`), non-`Equatable` structs stored on `@Observable` classes (always notify on `set`), missing `@ObservationIgnored` on caches/indices/ring buffers (use scalar version counters for high-frequency streams), and `NSViewRepresentable` views missing `@MainActor Equatable` + `.equatable()` update gating.

---

## How to Run

### Step 1: Tier 1 Static Source & Build-Config Audit
Run the lexical scanner against the target macOS project root:

```bash
./scripts/audit_macos_perf.py /path/to/MacApp
./scripts/audit_macos_perf.py /path/to/MacApp --format json --fail-on fail
./scripts/audit_macos_perf.py /path/to/MacApp --format sarif
```

Confirm each lead by reading the flagged `file:line` and verifying whether the code executes on `@MainActor` before the first frame or inside a hot render loop.

### Step 2: Tier 2 Headless Instruments Trace (macOS)
When a built `.app` or running process is available locally, capture a real trace with `xcrun xctrace`:

```bash
./scripts/profile_xctrace.sh --template "App Launch" --launch ./Build/MyApp.app --duration 8s
./scripts/profile_xctrace.sh --template "Time Profiler" --attach MyApp --duration 15s
./scripts/profile_xctrace.sh --template "SwiftUI" --attach MyApp --duration 10s
```

### Step 3: Tier 3 Automated `XCTMetric` & `OSSignposter` Oracles
Instrument cold launch and hydration with `references/LaunchSignpost.swift`, add `assets/PerfOracleUITests.swift` to the macOS UI Test target, and run headlessly:

```bash
xcodebuild test -scheme MyMacApp -destination 'platform=macOS' -only-testing:MyMacAppUITests/PerfOracleUITests
```

---

## Report Format

Produce a structured report:
- **One-line verdict** on quick-bounce and steady-state render readiness.
- **Per finding:** `PASS` / `WARN` / `FAIL`, rule ID (`LCH-*`, `BDY-*`, `CNC-*`, `ARC-*`, `RND-*`), `file:line` (or trace metric evidence), explanation, and concrete fix.
- **Phased remediation summary ordered by ROI:**
  1. Clear the first-frame path (remove sync I/O & blocking IPC from `init`/launch; offload via `@concurrent` or `Task.detached`, publish back on `@MainActor`).
  2. Adopt Swift 6 / strict concurrency incrementally (`targeted` → `complete`) and audit `@unchecked Sendable`.
  3. Decouple thin `@MainActor @Observable` VMs from plain `Sendable` services and `AsyncStream` feeds.
  4. Protect steady-state frame budgets (`LazyVStack`/`List`, `TimelineView`/`Canvas`, static formatters, flat scrolling rows).
