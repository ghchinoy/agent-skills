// Drop-in Cold-Start Timeline Instrumentation & Off-First-Frame Hydration Pattern.
//
// Parallel to LaunchSignpost.swift (macos-performance), using Dart's built-in
// `dart:developer` Timeline API so spans show up directly in Flutter DevTools
// Performance traces and `flutter run --profile --trace-startup`.

import 'dart:async';
import 'dart:developer' as developer;
import 'package:flutter/widgets.dart';

/// Lightweight cold-start tracer for Flutter DevTools Timeline.
abstract final class StartupTimeline {
  static final developer.TimelineTask _launchTask = developer.TimelineTask();

  /// Call at the very top of `main()` before `WidgetsFlutterBinding`.
  static void beginLaunch() {
    _launchTask.start('AppLaunch');
  }

  /// Call immediately after `runApp(...)` to mark when the first frame is scheduled.
  static void markFirstFrameScheduled() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      developer.Timeline.instantSync('FirstFrameRendered');
      _launchTask.finish();
    });
  }

  /// Measure an async hydration phase (settings, DB daemon, caches) in DevTools.
  static Future<T> traceAsync<T>(String phaseName, Future<T> Function() work) async {
    final task = developer.TimelineTask();
    task.start(phaseName);
    try {
      return await work();
    } finally {
      task.finish();
    }
  }
}

/// Example non-blocking `main()` pattern:
///
/// ```dart
/// void main() {
///   StartupTimeline.beginLaunch();
///   WidgetsFlutterBinding.ensureInitialized();
///
///   final appState = AppState();
///   // Start heavy hydration AFTER scheduling first frame — do NOT await here.
///   unawaited(
///     StartupTimeline.traceAsync('HydrateWorkspace', appState.initialize),
///   );
///
///   runApp(MyApp(appState: appState));
///   StartupTimeline.markFirstFrameScheduled();
/// }
/// ```
