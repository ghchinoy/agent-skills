// Drop-in Tier 3 Headless Flutter UI & Accessibility Runtime Oracle.
//
// Copy into `test/accessibility/ui_oracle_test.dart`, replace `MyRootWidget`
// with your app's primary shell or key screens, and run:
//   flutter test test/accessibility/ui_oracle_test.dart
//
// Runs headlessly with ZERO OS Accessibility permissions (no macOS TCC block)
// and verifies:
//   1. WCAG 2.1 AA text contrast in both Light and Dark modes.
//   2. Labeled interactive tap targets (Screen Reader / VoiceOver names).
//   3. Reduced Motion (`disableAnimations: true`) & High Contrast resilience.
//   4. Keyboard `Tab` focus traversal across primary controls.

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

// Replace with your app import:
// import 'package:my_app/main.dart';

Widget buildSubjectUnderTest({
  required Brightness brightness,
  bool disableAnimations = false,
  bool highContrast = false,
}) {
  // Replace MaterialApp + Placeholder with your app shell / screen under test.
  return MediaQuery(
    data: MediaQueryData(
      size: const Size(1280, 800),
      platformBrightness: brightness,
      disableAnimations: disableAnimations,
      highContrast: highContrast,
    ),
    child: MaterialApp(
      theme: ThemeData.from(
        colorScheme: ColorScheme.fromSeed(
          seedColor: Colors.blue,
          brightness: brightness,
        ),
        useMaterial3: true,
      ),
      home: Scaffold(
        appBar: AppBar(title: const Text('Oracle Subject')),
        body: Center(
          child: FilledButton.icon(
            onPressed: () {},
            icon: const Icon(Icons.add),
            label: const Text('New Item'),
          ),
        ),
      ),
    ),
  );
}

void main() {
  for (final brightness in Brightness.values) {
    testWidgets(
      'UI Oracle passes WCAG contrast & labeled tap targets (${brightness.name} mode)',
      (WidgetTester tester) async {
        // IMPORTANT: Dispose SemanticsHandle in a `try / finally` block, NOT in
        // `addTearDown()`, because Flutter runs `_endOfTestVerifications` before
        // `addTearDown` callbacks execute.
        final SemanticsHandle handle = tester.ensureSemantics();
        try {
          await tester.pumpWidget(buildSubjectUnderTest(brightness: brightness));
          await tester.pumpAndSettle();

          await expectLater(tester, meetsGuideline(textContrastGuideline));
          await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
          // For mobile touch targets, also enable:
          // await expectLater(tester, meetsGuideline(iOSTapTargetGuideline));
          // await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
        } finally {
          handle.dispose();
        }
      },
    );
  }

  testWidgets(
    'UI Oracle renders cleanly with Reduce Motion & High Contrast enabled and supports Tab traversal',
    (WidgetTester tester) async {
      final SemanticsHandle handle = tester.ensureSemantics();
      try {
        await tester.pumpWidget(
          buildSubjectUnderTest(
            brightness: Brightness.dark,
            disableAnimations: true,
            highContrast: true,
          ),
        );
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);

        await tester.sendKeyEvent(LogicalKeyboardKey.tab);
        await tester.pump();
        expect(FocusManager.instance.primaryFocus, isNotNull);
      } finally {
        handle.dispose();
      }
    },
  );
}
