# Flutter Performance & Jank Rule Catalog (`FLPF-*`)

Anti-pattern → detection → fix catalog grounded in [Flutter Performance Best Practices](https://docs.flutter.dev/perf/best-practices) and enforced by `scripts/audit_flutter_perf.py`.

---

## Cold Launch & Main-Isolate I/O (`FLPF-LCH-*`)

### `FLPF-LCH-01` — Synchronous I/O in `main()` or `Widget.build()` (**FAIL**)
- **What it detects:** `File`/`Directory` synchronous calls (`existsSync`, `statSync`, `lastModifiedSync`, `readAsStringSync`, `readAsLinesSync`, `readAsBytesSync`, `writeAsStringSync`, `listSync`, `createSync`) or `Process.runSync` inside `main()` or any `build(BuildContext ...)` method.
- **Why it matters:** Dart UI runs on a single root isolate. Synchronous disk or subprocess I/O inside `build()` stalls frame rasterization on every rebuild; inside `main()`, it stalls the first frame ("slow bounce").
- **Fix:** Maintain an in-memory async cache populated via `async`/`await` (or `Isolate.run()` for large directory scans) and read only the cached map inside `build()`.

### `FLPF-LCH-02` — Multiple Blocking `await` Calls Before `runApp()` (**WARN**)
- **What it detects:** `main()` executing `>= 2` `await` expressions prior to calling `runApp(...)`.
- **Why it matters:** Every sequential `await` before `runApp()` delays the first rendered frame.
- **Fix:** Keep only essential `WidgetsFlutterBinding.ensureInitialized()` (and truly synchronous/tiny config needed for first frame) before `runApp()`, then run heavy hydration (`SharedPreferences`, database boot, network/daemon startup) inside an async `initState` / `unawaited(bootstrap())` flow instrumented with `references/StartupTimeline.dart`.

---

## Widget Rebuild Blast Radius (`FLPF-RBLD-*`)

### `FLPF-RBLD-01` — Root `ListenableBuilder` / `Consumer` Wrapping `*App` (**WARN**)
- **What it detects:** `ListenableBuilder`, `AnimatedBuilder`, `ValueListenableBuilder`, or `Consumer` whose `builder:` directly constructs `MaterialApp`, `CupertinoApp`, or `MacosApp` (including `.router`).
- **Why it matters:** Every `notifyListeners()` call on the listened object rebuilds the entire root app widget, theme tree, and router shell—turning minor state changes (e.g., clock/selection/counter ticks) into full-app rebuild storms.
- **Fix:** Keep `*App.router` stable without a broad root listener. Scope listeners tightly to the specific leaf widgets or a dedicated narrow `ValueNotifier` (e.g., theme mode or menu-bar snapshot) that changes rarely.

### `FLPF-RBLD-02` — Heavy or Disposable Object Allocated Inside `build()` (**WARN**)
- **What it detects:** `TextEditingController(`, `ScrollController(`, `FocusNode(`, `AnimationController(`, `TabController(`, `RegExp(`, or `DateFormat(` constructed inside a `Widget build(...)` method.
- **Why it matters:** Controllers allocated in `build()` lose state on every rebuild and leak native/listener resources; `RegExp`/`DateFormat` recompile per frame.
- **Fix:** Move controllers into `State.initState()` (and dispose them in `dispose()`), and hoist `RegExp` / `DateFormat` to `static final` constants.

---

## Scroll & Collection Virtualization (`FLPF-LIST-*`)

### `FLPF-LIST-01` — Eager `SingleChildScrollView` + `Column(children: items.map(...))` (**FAIL**)
- **What it detects:** `SingleChildScrollView` wrapping a `Column` whose `children:` maps over a collection (`.map(`) instead of using lazy sliver virtualization.
- **Why it matters:** `Column` lays out and builds 100% of items up front regardless of viewport height, causing O(N) build/layout jank as lists grow.
- **Fix:** Replace with `ListView.builder`, `ListView.separated`, or `CustomScrollView` + `SliverList.builder`.

---

## Impeller & Raster Frame Budgets (`FLPF-RND-*`)

### `FLPF-RND-01` — Expensive Raster / Layout Widget Inside List `itemBuilder` (**WARN**)
- **What it detects:** `BackdropFilter(`, `ImageFilter.blur(`, `Opacity(`, `IntrinsicWidth(`, or `IntrinsicHeight(` inside `itemBuilder:` / `ListView.builder` / `GridView.builder` / `SliverChildBuilderDelegate`.
- **Why it matters:**
  - `Opacity` (when not `0.0` or `1.0`) and `BackdropFilter` trigger offscreen `saveLayer()` render-target passes on every visible row.
  - `IntrinsicWidth` / `IntrinsicHeight` trigger speculative O(N²) layout passes.
- **Fix:** Use `Color.withValues(alpha: ...)` or `AnimatedOpacity`/`FadeTransition` instead of `Opacity` where possible; keep `BackdropFilter` out of scrolling cells; replace `Intrinsic*` with explicit `Flex`/`Expanded`/`ConstrainedBox` constraints.

### `FLPF-RND-02` — High-Frequency `Timer.periodic` (`< 100ms`) in UI Code (**WARN**)
- **What it detects:** `Timer.periodic(Duration(milliseconds: <100) ...)` or `microseconds:` inside UI/state files.
- **Why it matters:** Unsynced timers drift out of phase with vsync, causing redundant rebuilds or missed frames.
- **Fix:** Use `AnimationController` or `Ticker` (`SingleTickerProviderStateMixin`) locked to vsync.

---

## Memory Leaks (`FLPF-LEAK-*`)

### `FLPF-LEAK-01` — Undisposed Controller or Subscription in `State` (**WARN**)
- **What it detects:** A `State<...>` class declaring a field of type `TextEditingController`, `ScrollController`, `AnimationController`, `FocusNode`, `TabController`, or `StreamSubscription` without calling `.dispose()` or `.cancel()` in `dispose()`.
- **Why it matters:** Leaked controllers retain listeners, ticker callbacks, and subtree references across route pushes/pops.
- **Fix:** Always override `dispose()` and call `.dispose()` / `.cancel()` before `super.dispose()`. Enforce automatically in CI with `leak_tracker_flutter_testing` (`assets/perf_oracle_test.dart`).

---

## Isolate Offloading & Architecture (`FLPF-ISO-*`, `FLPF-ARC-*`)

### `FLPF-ISO-01` — Synchronous `jsonDecode` in `build()` or Tight Loop (**WARN**)
- **What it detects:** `jsonDecode(` / `json.decode(` executed inside `build()` or inside a `for`/`while`/`.map(` loop without `Isolate.run(` or `compute(`.
- **Why it matters:** Parsing multi-hundred-KB JSON payloads on the root isolate easily blows a `16.6ms` / `8.3ms` frame budget.
- **Fix:** Offload bulk JSON parsing or graph sorting via `await Isolate.run(() => jsonDecode(raw))` (Dart 2.19+).

### `FLPF-ARC-01` — God-Object State Holder or Non-Strict Analyzer Config (**WARN**)
- **What it detects:**
  1. A `ChangeNotifier` or `State<...>` class exceeding 500 lines (high risk of coarse `notifyListeners()` / `setState()` fan-out).
  2. `analysis_options.yaml` missing `strict-casts: true` or `strict-inference: true`.
- **Fix:** Split large state classes into cohesive repositories + focused `ValueNotifier` / `ChangeNotifier` slices; enable strict language modes in `analysis_options.yaml` (`assets/analysis_options_perf.yaml`).
