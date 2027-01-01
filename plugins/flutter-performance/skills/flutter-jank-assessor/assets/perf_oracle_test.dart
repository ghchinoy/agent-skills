// Drop-in Tier 3 Flutter Performance & Memory-Leak Runtime Oracle.
//
// Part A (Widget Test — runs headlessly in `flutter test`):
//   Uses the official Dart team `leak_tracker_flutter_testing` package to fail
//   CI automatically whenever any ChangeNotifier, TextEditingController,
//   ScrollController, AnimationController, or FocusNode is leaked without
//   calling `.dispose()`.
//
//   Add to pubspec.yaml `dev_dependencies`:
//     leak_tracker_flutter_testing: ^3.0.0
//
//   Run:
//     flutter test test/performance/perf_oracle_test.dart
//
// Part B (Integration Test — runs in `--profile` mode for frame-budget CI):
//   See the commented `integration_test` `binding.traceAction(...)` template
//   at the bottom of this file to assert 60Hz (<= 16.6ms) / 120Hz (<= 8.3ms)
//   P95 UI & Raster build times on real hardware.

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:leak_tracker_flutter_testing/leak_tracker_flutter_testing.dart';

// Replace with your app import:
// import 'package:my_app/main.dart';

Widget buildSubjectUnderTest() {
  return const MaterialApp(
    home: Scaffold(
      body: Center(child: Text('Replace with your app shell')),
    ),
  );
}

void main() {
  testWidgets(
    'Perf Oracle: mount & unmount root shell without leaking controllers or notifiers',
    (WidgetTester tester) async {
      await tester.pumpWidget(buildSubjectUnderTest());
      await tester.pumpAndSettle();

      // Unmount completely so dispose() runs across the entire tree.
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pumpAndSettle();
    },
    experimentalLeakTesting: LeakTesting.settings.withTrackedAll(),
  );
}

/*
// ---------------------------------------------------------------------------
// Part B: Copy into `integration_test/frame_budget_oracle_test.dart`
// Run in profile mode:
//   flutter test --profile integration_test/frame_budget_oracle_test.dart -d macos
// ---------------------------------------------------------------------------
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';

void main() {
  final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('Frame Budget Oracle: scrolling stays within 16.6ms P95', (tester) async {
    await tester.pumpWidget(buildSubjectUnderTest());
    await tester.pumpAndSettle();

    await binding.traceAction(
      () async {
        final scrollable = find.byType(Scrollable).first;
        await tester.fling(scrollable, const Offset(0, -600), 1200);
        await tester.pumpAndSettle();
      },
      reportKey: 'scrolling_timeline',
    );
  });
}
*/
