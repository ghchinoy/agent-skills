#!/usr/bin/env python3
"""Unit tests for audit_macos_hig.py covering Swift lexical checks and .app bundles."""

from __future__ import annotations

import json
import plistlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPT_DIR))

import audit_macos_hig as auditor  # noqa: E402


class TestAuditMacOSHIG(unittest.TestCase):
    def _audit_source(self, files: dict[str, str], only: list[str] | None = None) -> list[auditor.Finding]:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for rel, content in files.items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
            findings, _, _ = auditor.run_audit(root, None, only)
            return findings

    def test_clean_modern_macos_app_passes(self) -> None:
        findings = self._audit_source(
            {
                "App.swift": """
import SwiftUI

@main
struct CleanApp: App {
    @AppStorage("compact") private var compact = false
    var body: some Scene {
        WindowGroup {
            ContentView()
                .frame(minWidth: 640, minHeight: 420)
        }
        .commands {
            SidebarCommands()
            ToolbarCommands()
        }
        Settings {
            Text("Settings")
        }
    }
}

struct ContentView: View {
    @Environment(\\.accessibilityReduceMotion) private var reduceMotion
    @State private var active = false
    var body: some View {
        NavigationSplitView {
            List { Text("Row") }
        } detail: {
            VStack {
                GlassEffectContainer {
                    Button {
                        if reduceMotion { active.toggle() } else { withAnimation { active.toggle() } }
                    } label: {
                        Image(systemName: "play.fill")
                    }
                    .accessibilityLabel("Play")
                    .glassEffect()
                }
            }
            .background(Color(nsColor: .windowBackgroundColor))
        }
    }
}
"""
            }
        )
        self.assertEqual(findings, [])

    def test_liquid_glass_content_layer_and_nesting_flagged(self) -> None:
        findings = self._audit_source(
            {
                "GlassBad.swift": """
import SwiftUI

struct BadGlassView: View {
    var body: some View {
        List {
            Text("Item")
                .glassEffect()
        }
        VStack {
            Text("Inner").glassEffect()
        }
        .glassEffect()
    }
}
"""
            }
        )
        rules = {f.rule for f in findings}
        self.assertIn("GLS-01", rules)
        self.assertIn("GLS-02", rules)

    def test_ios_only_code_flagged_unless_guarded(self) -> None:
        unguarded = self._audit_source(
            {
                "IOSLeak.swift": """
import UIKit
struct V: View {
    var body: some View {
        NavigationView {
            Text("Hi").navigationBarTitleDisplayMode(.inline)
        }
    }
}
"""
            }
        )
        self.assertIn("SCN-01", {f.rule for f in unguarded})
        self.assertIn("SCN-02", {f.rule for f in unguarded})

        guarded = self._audit_source(
            {
                "CrossPlatform.swift": """
#if os(iOS)
import UIKit
struct IOSOnly: View {
    var body: some View {
        Text("Hi").navigationBarTitleDisplayMode(.inline)
    }
}
#endif
"""
            }
        )
        self.assertEqual(guarded, [])

    def test_comments_and_strings_do_not_trigger_false_positives(self) -> None:
        findings = self._audit_source(
            {
                "CommentsOnly.swift": """
// import UIKit
/* nested /* .glassEffect() NavigationView { */ Color.white */
let doc = "Do not use .cornerRadius(8) or Color.black"
"""
            }
        )
        self.assertEqual(findings, [])

    def test_accessibility_and_menubar_checks(self) -> None:
        findings = self._audit_source(
            {
                "BadApp.swift": """
import SwiftUI

@main
struct MissingMenuApp: App {
    @AppStorage("theme") private var theme = "auto"
    var body: some Scene {
        WindowGroup {
            VStack {
                Button { } label: {
                    Image(systemName: "trash")
                }
                Button("Preferences...") { }
                Text("Tap")
                    .onTapGesture { }
                    .onHover { _ in NSCursor.pointingHand.push() }
                    .font(.system(size: 13))
                    .foregroundStyle(Color.black)
                    .cornerRadius(6)
            }
        }
    }
}
"""
            }
        )
        rules = {f.rule for f in findings}
        for expected in ("MEN-01", "MEN-02", "SCN-03", "A11Y-01", "A11Y-02", "CLR-01", "TYP-01", "INP-01"):
            self.assertIn(expected, rules, f"Expected rule {expected} in {rules}")

    def test_compiled_app_bundle_inspection(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            app = Path(td) / "Demo.app"
            contents = app / "Contents"
            resources = contents / "Resources"
            (resources / "en.lproj").mkdir(parents=True)
            (resources / "fr.lproj").mkdir(parents=True)
            (resources / "en.lproj" / "Localizable.strings").write_text('"ok" = "OK";\n', encoding="utf-8")

            with (contents / "Info.plist").open("wb") as fh:
                plistlib.dump({"CFBundleIdentifier": "com.example.demo"}, fh)

            findings, _, bundles = auditor.run_audit(None, app)
            self.assertEqual(bundles, 1)
            rules = {f.rule for f in findings}
            self.assertIn("BND-01", rules)
            self.assertIn("BND-02", rules)
            self.assertIn("BND-03", rules)
            self.assertIn("BND-04", rules)

            # Now populate a valid bundle and re-check
            (resources / "fr.lproj" / "Localizable.strings").write_text('"ok" = "OK";\n', encoding="utf-8")
            (resources / "AppIcon.icns").write_bytes(b"icns")
            with (contents / "Info.plist").open("wb") as fh:
                plistlib.dump(
                    {
                        "CFBundleIdentifier": "com.example.demo",
                        "CFBundleName": "Demo",
                        "CFBundleShortVersionString": "1.0.0",
                        "LSApplicationCategoryType": "public.app-category.productivity",
                        "NSHumanReadableCopyright": "Copyright 2026 Example",
                        "LSMinimumSystemVersion": "15.0",
                        "NSPrincipalClass": "NSApplication",
                        "CFBundleIconFile": "AppIcon",
                    },
                    fh,
                )
            clean_findings, _, _ = auditor.run_audit(None, app)
            self.assertEqual(clean_findings, [])

    def test_cli_json_and_sarif_output(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "Leak.swift"
            src.write_text("import UIKit\n", encoding="utf-8")

            proc_json = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "audit_macos_hig.py"), td, "--format", "json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_json.returncode, 1)
            data = json.loads(proc_json.stdout)
            self.assertEqual(data["summary"]["fail"], 1)

            proc_sarif = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "audit_macos_hig.py"), td, "--format", "sarif", "--fail-on", "none"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_sarif.returncode, 0)
            sarif = json.loads(proc_sarif.stdout)
            self.assertEqual(sarif["version"], "2.1.0")
            self.assertEqual(sarif["runs"][0]["results"][0]["ruleId"], "SCN-01")

    def test_v21_shorthand_color_nsfont_scn04_and_contrast_cli(self) -> None:
        findings = self._audit_source(
            {
                "Package.swift": "// swift-tools-version: 6.2\nimport PackageDescription\nlet package = Package(name: \"Demo\")\n",
                "Sources/DemoApp.swift": """
import AppKit
import SwiftUI

@main
struct DemoApp: App {
    var body: some Scene {
        WindowGroup("Demo") {
            Text("Hi")
                .foregroundStyle(.white)
                .font(Font(NSFont.systemFont(ofSize: 13)))
        }
        .commands { SidebarCommands() }

        UtilityWindow("Metrics", id: "metrics") {
            Text("Stats")
        }
    }
}
""",
            }
        )
        rules = {f.rule for f in findings}
        for expected in ("CLR-01", "TYP-01", "SCN-06"):
            self.assertIn(expected, rules, f"Expected {expected} in {rules}")

        # Verify offline check_contrast.py calculator
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_DIR / "check_contrast.py"),
                "--fg", "#9A9A9A",
                "--bg", "#DCDCDC",
                "--size", "11",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        res = json.loads(proc.stdout)
        self.assertEqual(res["ratio"], 2.05)
        self.assertFalse(res["hig"]["pass"])

        # Translucent background with opaque backdrop compositing
        proc_alpha = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_DIR / "check_contrast.py"),
                "--fg", "#FFFFFF",
                "--bg", "rgba(40,205,65,0.85)",
                "--backdrop", "#FFFFFF",
                "--size", "11",
                "--bold",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        res_a = json.loads(proc_alpha.stdout)
        self.assertLess(res_a["ratio"], 3.0)
        self.assertFalse(res_a["hig"]["pass"])

    def test_v22_promoted_rules_and_apple_system_color_presets(self) -> None:
        findings = self._audit_source(
            {
                "Package.swift": """
// swift-tools-version: 6.2
import PackageDescription
let package = Package(
    name: "Demo",
    targets: [.executableTarget(name: "Demo")]
)
""",
                "Sources/DemoApp.swift": """
import SwiftUI

@main
struct DemoApp: App {
    @State private var loaded = false
    @State private var showInspector = false
    var body: some Scene {
        WindowGroup {
            NavigationSplitView {
                List { Text("Nav") }
            } detail: {
                Text("Warning")
                    .foregroundStyle(.white)
                    .background(.orange)
            }
            .inspector(isPresented: $showInspector) { Text("Info") }
            .frame(minWidth: 960, minHeight: 600)
        }
        .commands {
            CommandMenu("Model") {
                if loaded {
                    Button("Unload Model") { loaded = false }
                } else {
                    Button("Load Model") { loaded = true }
                }
            }
        }
        Settings {
            TabView {
                Text("General")
                Text("Advanced")
            }
        }
    }
}
""",
            }
        )
        rules = {f.rule for f in findings}
        for expected in ("WIN-02", "MEN-03", "SCN-04", "SCN-05", "SCN-06", "CLR-01"):
            self.assertIn(expected, rules, f"Expected {expected} in {rules}")

        clr_findings = [f for f in findings if f.rule == "CLR-01"]
        self.assertTrue(
            any("2.20:1" in f.remediation for f in clr_findings),
            f"Expected Apple system-color contrast note in CLR-01 remediation: {clr_findings}",
        )

        # Verify Apple system-color presets in check_contrast.py
        for preset, expected_ratio in (("apple-orange", 2.2), ("apple-green", 2.22)):
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "check_contrast.py"), "--fg", "white", "--bg", preset],
                capture_output=True,
                text=True,
                check=True,
            )
            res = json.loads(proc.stdout)
            self.assertAlmostEqual(res["ratio"], expected_ratio, places=1)
            self.assertFalse(res["wcag"]["aa_normal"])


if __name__ == "__main__":
    unittest.main()
