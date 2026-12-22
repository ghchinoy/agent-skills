# macOS / SwiftUI Performance Catalog

Anti-pattern → detection → fix reference for `quick-bounce-assessor` (macOS 15–27+, Swift 6 / 6.2+).
"Quick bounce" = cold launch time from process start to first rendered, responsive frame.

---

## 1. Launch Path & Main-Actor Blocking (`LCH-*`)

### `LCH-01` — Synchronous I/O in `init` reached from `@StateObject` / `@State` / `App`
- **Why it hurts:** View-model and `App` initializers run synchronously on `@MainActor` before the first frame renders. Disk reads, directory enumeration, or JSON decoding stall the Dock bounce.
- **Detect:** Inside `init(` bodies — `Data(contentsOf:)`, `String(contentsOf:)`, `contentsOfDirectory`, `JSONDecoder().decode`, `FileManager` reads, or `load*`/`scan*`/`decode*` helpers.
- **Fix:** Initialize with cheap empty/placeholder state; trigger async loading from `.task` after the first frame renders, run parsing off-main, and assign results back on `@MainActor`.

### `LCH-02` — Blocking IPC, Subprocesses, Semaphores, or Sleeps on Main Thread
- **Why it hurts:** `Process.waitUntilExit()`, `DispatchSemaphore.wait()`, `Thread.sleep`, `DispatchQueue.main.sync`, or synchronous Keychain (`SecItemCopyMatching`) calls freeze the main run loop and trigger macOS App Hang diagnostics.
- **Detect:** `waitUntilExit()`, `.wait()` on `DispatchSemaphore`, `Thread.sleep`, `usleep(`, `sleep(`, `SecItemCopyMatching(` called in UI/init paths.
- **Fix:** Use async process termination handlers (`terminationHandler` + `withCheckedContinuation`), `async`/`await` tasks, or offload Keychain/subprocess probes to a background executor (`@concurrent` / `Task.detached`).

### `LCH-03` — Singletons Performing I/O in Initializers
- **Why it hurts:** `static let shared = Type()` executes `init()` synchronously on whichever thread first accesses it — usually `@MainActor` during launch.
- **Detect:** `static let shared =` whose `init` reads `.zshrc`, `.env`, config files, or Keychain items.
- **Fix:** Keep `init()` side-effect-free; expose an explicit `async func load()` awaited off the first-frame path.

### `LCH-04` — Heavy Work in `applicationDidFinishLaunching` / Scene Setup
- **Detect:** Synchronous I/O, network calls, or large allocations inside `applicationDidFinishLaunching`, `applicationWillFinishLaunching`, or `App.init()`.
- **Fix:** Defer non-essential startup work to an unstructured `Task(priority: .utility)` kicked off after the primary window displays.

---

## 2. Blocking & Allocating in SwiftUI `body` (`BDY-*`)

### `BDY-01` — Per-Render Formatter / Codec Allocations
- **Why it hurts:** SwiftUI evaluates `body` frequently; instantiating `DateFormatter`, `NumberFormatter`, `ISO8601DateFormatter`, `JSONEncoder`, or `JSONDecoder` inside `body` wastes CPU and heap allocations every frame.
- **Detect:** `DateFormatter(`, `NumberFormatter(`, `ISO8601DateFormatter(`, `JSONEncoder(`, `JSONDecoder(` inside view files or computed properties read by `body`.
- **Fix:** Hoist to a `private static let` instance (or `FormatStyle` / `.formatted(...)` on macOS 12+).

### `BDY-02` — Unstable `ForEach` Identity (`UUID()` in `body`)
- **Why it hurts:** Generating fresh `UUID()` values or unstable identities inside `body` destroys SwiftUI diffing, forcing full subtree teardown/recreation and breaking animations/focus.
- **Detect:** `ForEach(..., id: \.self)` over mutable/computed values or `UUID()` generated inside `body` / view structs.
- **Fix:** Conform model items to `Identifiable` with stable stored IDs created at model construction time.

### `BDY-03` — Eager `VStack` / `HStack` Over `ForEach` Inside `ScrollView`
- **Why it hurts:** `ScrollView { VStack { ForEach(...) } }` eagerly materializes every row upfront, inflating memory and blocking first-frame layout on large datasets.
- **Detect:** `ScrollView` containing `VStack` or `HStack` wrapping `ForEach` without `LazyVStack` / `LazyHStack` / `List` / `Table`.
- **Fix:** Switch to `LazyVStack` / `LazyHStack` (or native macOS `List` / `Table` for virtualized selection, keyboard navigation, and accessibility).

---

## 3. Swift 6 / 6.2+ Strict Concurrency Posture (`CNC-*`)

### `CNC-01` — Strict Concurrency Not Enabled
- **Why it hurts:** Data races and unintended main-actor hops go unverified by the compiler.
- **Detect:** Neither Swift 6 language mode (`swift-tools-version: 6.x`, `swiftLanguageModes: [.v6]`, `SWIFT_VERSION = 6`) nor `StrictConcurrency` (`SWIFT_STRICT_CONCURRENCY = targeted|complete`) configured in `Package.swift`, `.xcodeproj`, or `.xcconfig`.
- **Fix:** Enable `SWIFT_STRICT_CONCURRENCY = targeted` → `complete` per module, then adopt Swift 6 language mode.

### `CNC-02` — Swift 6.2+ `nonisolated async` Main-Actor Trap (`@concurrent`)
- **Why it hurts:** Under Swift 6.2+ Approachable Concurrency (`NonisolatedNonsendingByDefault`), a plain `nonisolated async func` **inherits the caller's actor**. Calling it from a `@MainActor` `.task` or view model keeps heavy CPU/disk work **on the main thread**, silently breaking quick-bounce!
- **Detect:** `nonisolated func ... async` or heavy synchronous helpers awaited from `@MainActor` views/VMs in Swift 6.2+ targets without `@concurrent` (or `Task.detached`).
- **Fix:** Annotate intentionally background-bound async functions with `@concurrent` (Swift 6.2+) or dispatch onto a dedicated background executor / `Task.detached(priority: .userInitiated)` and hop back to `@MainActor` only to assign state.

### `CNC-03` — Unverified `@unchecked Sendable`
- **Why it hurts:** `@unchecked Sendable` silences compiler verification; unsynchronized mutable properties cause subtle crashes.
- **Detect:** `@unchecked Sendable` declarations.
- **Fix:** Replace with compiler-verified `Sendable` structs/actors or `Mutex` (Synchronization framework, macOS 15+); document the locking invariant whenever `@unchecked` is genuinely required.

---

## 4. View-Model & Observation Architecture (`ARC-*`)

### `ARC-01` — God-Object View Model (`ObservableObject` or `@Observable`)
- **Detect:** Files over ~400 lines declaring `ObservableObject` or `@Observable` classes that mix UI state, persistence, networking, subprocess orchestration, and inline `print()` logging.
- **Fix:** Keep the VM a thin `@MainActor` state holder (`@Observable` on macOS 14+ for property-level invalidation); extract plain `Sendable` domain services and replace `print()` with `os.Logger`.

### `ARC-02` — Misuse of `actor` vs. Plain `Sendable` Services
- **Rule:** Use `actor` strictly for shared mutable state accessed concurrently across threads (e.g., transport/cache/connection pool). Wrapping UI orchestration in extra actors adds unnecessary `await` hops and reentrancy bugs.

### `ARC-03` — Growing Combine Pipelines Instead of `AsyncStream`
- **Detect:** `.sink(`, `PassthroughSubject`, `CurrentValueSubject` used for new async coordination in Swift 6 codebases.
- **Fix:** Prefer `async`/`await` + `AsyncStream` for event feeds; reserve Combine only for legacy `@Published` bridges.

---

## 5. Steady-State Render Budget & Liquid Glass (`RND-*`)

### `RND-01` — High-Frequency `Timer` Mutating Observed State
- **Why it hurts:** A 20–60 Hz `Timer` / `DispatchSourceTimer` mutating `@Published` or `@Observable` state invalidates large SwiftUI view subtrees every tick.
- **Detect:** `Timer(timeInterval:`, `Timer.scheduledTimer`, `DispatchSourceTimer` driving UI properties.
- **Fix:** Drive continuous meters/animations with `TimelineView(.animation)` + `Canvas` so ticks render directly without invalidating surrounding view trees; coalesce state updates.

### `RND-02` — Heavy Visual Effects (`.blur`, `.shadow`, `.glassEffect`) in Hot Loops
- **Why it hurts:** Per-row `.shadow(radius:)`, `.blur(radius:)`, or uncontained `.glassEffect()` inside scrolling `List`/`ForEach` or `TimelineView` triggers repeated offscreen GPU render passes and scroll hitches (and violates macOS 26+ Liquid Glass two-layer rules).
- **Detect:** `.blur(`, `.shadow(`, or `.glassEffect(` inside `ForEach` / `List` / `TimelineView`.
- **Fix:** Keep content rows flat using semantic backgrounds and hairline borders; reserve Liquid Glass for floating control chrome inside `GlassEffectContainer`; move dense vector effects into `Canvas`.

---

## 6. SwiftUI `@Observable` & AppKit Bridge Internals (`OBS-*`)

### `OBS-01` — Reading `@Observable` Store Properties Inside `ForEach` Closures
- **Why it hurts:** Accessing `store.selectedID` inside `ForEach(items)` registers N identical observation dependencies per body pass (e.g., 500 registrations for 500 rows) and prevents narrow per-row diffing.
- **Detect:** `store.selected*` / `viewModel.active*` / `manager.focused*` read directly inside `ForEach { ... }`.
- **Fix:** Capture once at the top of `body` (`let selectedID = store.selectedID`) and pass the captured value into an extracted row `View` struct.

### `OBS-02` — Non-`Equatable` Structs Stored on `@Observable` Classes
- **Why it hurts:** The `@Observable` macro resolves `shouldNotifyObservers` overloads at compile time. Non-`Equatable` value types fall back to unconditionally returning `true`, firing view invalidations on every assignment even when the value did not change.
- **Detect:** Value-type `struct` lacking `Equatable`/`Hashable` conformance stored on an `@Observable` class without `@ObservationIgnored`.
- **Fix:** Conform stored value types to `Equatable` (and mark internal caches, indices, or task handles `@ObservationIgnored`).

### `OBS-03` — High-Frequency Buffers & `NSViewRepresentable` Update Gating
- **Why it hurts:** Observing large mutable arrays/ring buffers directly at 20–60 Hz triggers O(N) diffing and repeated `updateNSView` buffer reloads whenever unrelated sibling UI state (e.g., sidebar toggles or sliders) changes.
- **Fix:** Mark large backing ring buffers and lookup indices `@ObservationIgnored`, expose narrow `Equatable` scalar version counters (`logGeneration: UInt64`) or coalesced snapshots, and conform bridged `NSViewRepresentable` types to `@MainActor Equatable` (with `.equatable()` and an isolated container view) so unrelated SwiftUI updates trigger zero `updateNSView` calls.

---

## Runtime Verification (Oracles)

Static scans locate candidates; always measure real wall-clock and GPU cost:
1. **`XCTMetric` Oracle (`assets/PerfOracleUITests.swift`):** Automated `XCTApplicationLaunchMetric(waitUntilResponsive: true)`, `XCTCPUMetric`, `XCTMemoryMetric`, and `XCTOSSignpostMetric` via `xcodebuild test`.
2. **Headless Instruments CLI (`scripts/profile_xctrace.sh`):** Captures `App Launch`, `Time Profiler`, `SwiftUI`, or `Animation Hitches` traces via `xcrun xctrace` and summarizes TOC/hang tables.
3. **`OSSignposter` (`references/LaunchSignpost.swift`):** Brackets cold launch → first frame intervals directly inside your app so Instruments and `XCTOSSignpostMetric` measure exact milliseconds.
