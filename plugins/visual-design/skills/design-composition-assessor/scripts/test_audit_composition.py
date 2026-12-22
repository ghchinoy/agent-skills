#!/usr/bin/env python3
"""Unit tests for audit_composition.py (Tier-1 C1-C8 static lead-finder)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPT_DIR))

import audit_composition as auditor  # noqa: E402


class TestAuditComposition(unittest.TestCase):
    def _audit(self, files: dict[str, str]) -> list[auditor.Finding]:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for rel, content in files.items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
            findings, _ = auditor.run_audit(root)
            return findings

    def test_clean_composed_app_passes(self) -> None:
        findings = self._audit(
            {
                "App.swift": """
import SwiftUI

@main
struct CleanApp: App {
    var body: some Scene {
        WindowGroup {
            MainView()
                .frame(minWidth: 720, minHeight: 500)
        }
        Settings {
            TabView {
                Form { Section("General") { Text("Option") } }.formStyle(.grouped)
                Form { Section("Display") { Text("Theme") } }.formStyle(.grouped)
            }
        }
    }
}

struct MainView: View {
    @State private var showInspector = false
    @State private var note = ""
    var body: some View {
        NavigationSplitView {
            List { Text("A") }.navigationSplitViewColumnWidth(min: 180, ideal: 210)
        } content: {
            List { Text("B") }.navigationSplitViewColumnWidth(min: 240, ideal: 280)
        } detail: {
            VStack {
                Text("Active")
                    .lineLimit(1)
                    .fixedSize(horizontal: true, vertical: false)
                    .clipShape(Capsule())
                TextEditor(text: $note)
                HStack {
                    Button("Delete", role: .destructive) {}
                    Spacer()
                    Button("Publish") {}.buttonStyle(.borderedProminent)
                }
            }.navigationSplitViewColumnWidth(min: 360, ideal: 460)
        }
        .inspector(isPresented: $showInspector) { Text("Details") }
    }
}
"""
            }
        )
        self.assertEqual(findings, [])

    def test_c1_c2_c3_c5_c7_c8_defects_flagged(self) -> None:
        findings = self._audit(
            {
                "App.swift": """
import SwiftUI

@main
struct CrowdedApp: App {
    var body: some Scene {
        WindowGroup {
            CrowdedView()
                .frame(minWidth: 960, minHeight: 600)
        }
    }
}

struct CrowdedView: View {
    @State private var showInspector = true
    @State private var bodyText = ""
    var body: some View {
        NavigationSplitView {
            List { Text("A") }.navigationSplitViewColumnWidth(min: 260, ideal: 280)
        } content: {
            List { Text("B") }.navigationSplitViewColumnWidth(min: 320, ideal: 340)
        } detail: {
            VStack {
                Text("Error").clipShape(Capsule())
                TextEditor(text: $bodyText)
                    .overlay(RoundedRectangle(cornerRadius: 8).stroke(Color.gray))
                HStack {
                    Button("Delete Stream") {}
                    Button("Run Analysis") {}.buttonStyle(.borderedProminent)
                    Button("Export Report") {}.buttonStyle(.borderedProminent)
                }
            }.navigationSplitViewColumnWidth(min: 440, ideal: 480)
        }
        .inspector(isPresented: $showInspector) { Text("Inspector") }
    }
}
""",
                "AppSettingsView.swift": """
import SwiftUI

struct AppSettingsView: View {
    var body: some View {
        TabView {
            Form { Section("General") { Text("A") } }.formStyle(.grouped)
            ScrollView { GroupBox("Advanced") { Text("B") } }
        }
    }
}
""",
                "Pane1.swift": 'import SwiftUI\nstruct P1: View { var body: some View { Picker("Severity Filter", selection: .constant(0)) { Text("All") } } }\n',
                "Pane2.swift": 'import SwiftUI\nstruct P2: View { var body: some View { Picker("Severity Filter", selection: .constant(0)) { Text("All") } } }\n',
                "Pane3.swift": 'import SwiftUI\nstruct P3: View { var body: some View { Picker("Severity Filter", selection: .constant(0)) { Text("All") } } }\n',
            }
        )
        rules = {f.rule for f in findings}
        for expected in (
            "C1-INSPECTOR",
            "C1-MINWIDTH",
            "C1-COLUMNS",
            "C2-PRIMARY-CTA",
            "C2-DUP-CONTROL",
            "C3-BOXED-EDITOR",
            "C5-DESTRUCTIVE",
            "C7-PILL",
            "C8-SETTINGS-MIX",
        ):
            self.assertIn(expected, rules, f"Expected {expected} in {rules}")


if __name__ == "__main__":
    unittest.main()
