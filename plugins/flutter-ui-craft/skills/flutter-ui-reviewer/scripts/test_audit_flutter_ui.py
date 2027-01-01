#!/usr/bin/env python3
"""Unit tests for audit_flutter_ui.py and check_contrast.py."""

from __future__ import annotations

import json
import plistlib
import tempfile
import unittest
from pathlib import Path

import audit_flutter_ui as auditor
import check_contrast as contrast


class CheckContrastTests(unittest.TestCase):
    def test_dart_hex_literals(self) -> None:
        res = contrast.evaluate_contrast("Color(0xFF1A1A1A)", "0xFFF4F5F6", font_size_pt=13.0)
        self.assertEqual(res["compliance"], "known")
        self.assertGreater(res["ratio"], 15.0)
        self.assertTrue(res["wcag"]["aa_normal"])

    def test_translucent_badge_over_backdrop(self) -> None:
        # Low-contrast bright green text on light green badge over white
        res = contrast.evaluate_contrast("0xFF4CAF50", "0x264CAF50", backdrop="#FFFFFF", font_size_pt=11.0)
        self.assertFalse(res["wcag"]["aa_normal"])
        self.assertLess(res["ratio"], 4.5)


class AuditFlutterUiTests(unittest.TestCase):
    def _write(self, root: Path, rel: str, content: str) -> None:
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def test_flags_unlabeled_icon_gesture_and_desktop_focus(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "macos").mkdir()
            self._write(
                root,
                "lib/widgets/chip.dart",
                """
                import 'package:flutter/widgets.dart';
                class BadChip extends StatelessWidget {
                  Widget build(BuildContext context) {
                    return GestureDetector(
                      onTap: () {},
                      child: const Icon(Icons.close, size: 12),
                    );
                  }
                }
                """,
            )
            findings = auditor.audit_project(root)
            rules = {f.rule for f in findings}
            self.assertIn("FLUI-A11Y-01", rules)
            self.assertIn("FLUI-INP-01", rules)

    def test_clean_accessible_chip_passes_a11y_and_focus(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "macos").mkdir()
            self._write(
                root,
                "lib/main.dart",
                """
                Widget buildApp() => PlatformMenuBar(
                  menus: [
                    PlatformMenu(label: 'File', menus: []),
                    PlatformMenu(label: 'Edit', menus: [
                      PlatformMenuItem(label: 'Copy', onSelected: () {}),
                    ]),
                  ],
                  child: const SizedBox(),
                );
                """,
            )
            self._write(
                root,
                "lib/widgets/good_chip.dart",
                """
                Widget buildGood() => Semantics(
                  button: true,
                  label: 'Remove label',
                  excludeSemantics: true,
                  child: FocusableActionDetector(
                    mouseCursor: SystemMouseCursors.click,
                    onShowFocusHighlight: (focused) {
                      if (focused) {
                        // intentionally verbose body > 450 chars to test exact enclosing span matching
                        final padding = 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';
                        final more = 'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb';
                      }
                    },
                    actions: <Type, Action<Intent>>{
                      ActivateIntent: CallbackAction<ActivateIntent>(
                        onInvoke: (_) => null,
                      ),
                    },
                    child: GestureDetector(
                      onTap: () {},
                      child: const Icon(Icons.close, size: 12),
                    ),
                  ),
                );
                """,
            )
            findings = auditor.audit_project(root)
            self.assertEqual(findings, [])

    def test_flags_icon_button_missing_tooltip_and_small_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(
                root,
                "lib/widgets/btn.dart",
                """
                Widget bad() => MacosIconButton(
                  icon: const MacosIcon(CupertinoIcons.refresh),
                  boxConstraints: const BoxConstraints(minWidth: 12, minHeight: 12),
                  onPressed: () {},
                );
                """,
            )
            findings = auditor.audit_project(root)
            a11y02 = [f for f in findings if f.rule == "FLUI-A11Y-02"]
            self.assertEqual(len(a11y02), 2)

    def test_flags_static_contrast_failure_and_hardcoded_color(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(
                root,
                "lib/widgets/alert.dart",
                """
                Widget badAlert() => Container(
                  color: const Color(0xFFEEEEEE),
                  child: const Text('Low', style: TextStyle(color: Color(0xFFCCCCCC), fontSize: 12)),
                );
                """,
            )
            findings = auditor.audit_project(root)
            rules = {f.rule for f in findings}
            self.assertIn("FLUI-CLR-01", rules)
            self.assertIn("FLUI-CLR-02", rules)

    def test_dynamic_color_is_not_flagged_as_hardcoded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(
                root,
                "lib/widgets/adaptive.dart",
                """
                const bg = CupertinoDynamicColor.withBrightness(
                  color: Color(0xFFF4F5F6),
                  darkColor: Color(0xFF28282B),
                );
                """,
            )
            findings = auditor.audit_project(root)
            self.assertEqual([f for f in findings if f.rule.startswith("FLUI-CLR")], [])

    def test_flags_macos_menu_bar_xib_and_todo_callback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(
                root,
                "lib/main.dart",
                """
                Widget buildApp() => PlatformMenuBar(
                  menus: [
                    PlatformMenu(label: 'Edit', menus: [
                      PlatformMenuItem(label: 'Copy', onSelected: null),
                    ]),
                  ],
                  child: ElevatedButton(
                    onPressed: () {
                      // TODO: implement voice mode
                    },
                    child: const Text('Voice'),
                  ),
                );
                """,
            )
            self._write(
                root,
                "macos/Runner/Base.lproj/MainMenu.xib",
                '<document><menuItem title="Preferences…"/><window title="APP_NAME"/></document>',
            )
            findings = auditor.audit_project(root)
            rules = [f.rule for f in findings]
            self.assertEqual(rules.count("FLUI-DESK-01"), 2)  # missing File + null Edit
            self.assertEqual(rules.count("FLUI-DESK-02"), 3)  # Preferences + APP_NAME + missing minSize
            self.assertIn("FLUI-DESK-03", rules)

    def test_flags_animations_without_reduce_motion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(
                root,
                "lib/widgets/card.dart",
                "Widget f() => AnimatedContainer(duration: const Duration(milliseconds: 200));",
            )
            findings = auditor.audit_project(root)
            self.assertIn("FLUI-A11Y-03", {f.rule for f in findings})

    def test_bundle_validation_and_sarif_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = root / "Demo.app"
            plist = app / "Contents/Info.plist"
            plist.parent.mkdir(parents=True)
            with plist.open("wb") as fh:
                plistlib.dump({"CFBundleName": "Demo"}, fh)
            findings = auditor.audit_project(root, bundle=app)
            self.assertEqual([f.rule for f in findings], ["FLUI-BND-01"])
            sarif = auditor.to_sarif(findings)
            self.assertEqual(sarif["version"], "2.1.0")
            self.assertEqual(len(json.loads(json.dumps(sarif))["runs"][0]["results"]), 1)


if __name__ == "__main__":
    unittest.main()
