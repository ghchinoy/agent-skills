#!/usr/bin/env python3
"""Unit tests for audit_macos_perf.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPT_DIR))

import audit_macos_perf as auditor  # noqa: E402


class TestAuditMacOSPerf(unittest.TestCase):
    def _audit(self, files: dict[str, str], only: list[str] | None = None) -> list[auditor.Finding]:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for rel, content in files.items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
            findings, _ = auditor.run_audit(root, only)
            return findings

    def test_clean_swift6_app_passes(self) -> None:
        findings = self._audit(
            {
                "Package.swift": """
// swift-tools-version: 6.2
import PackageDescription
let package = Package(name: "FastApp")
""",
                "Sources/FastView.swift": """
import SwiftUI
import OSLog

@MainActor
@Observable
final class FastModel {
    private(set) var items: [String] = []
    init() {}
    @concurrent
    nonisolated func load(url: URL) async throws -> Data {
        try Data(contentsOf: url)
    }
}

struct FastView: View {
    private static let formatter = DateFormatter()
    @State private var model = FastModel()
    var body: some View {
        ScrollView {
            LazyVStack {
                ForEach(model.items, id: \\.self) { item in
                    Text(item)
                }
            }
        }
    }
}
""",
            }
        )
        self.assertEqual(findings, [])

    def test_launch_and_blocking_ipc_flagged(self) -> None:
        findings = self._audit(
            {
                "Sources/SlowLaunch.swift": """
import Foundation
import Security

final class SlowVM: ObservableObject {
    static let shared = SlowVM()
    init() {
        let _ = try? Data(contentsOf: URL(fileURLWithPath: "/tmp/a.json"))
    }
    func runTool() {
        let p = Process()
        p.waitUntilExit()
        var out: CFTypeRef?
        _ = SecItemCopyMatching([:] as CFDictionary, &out)
    }
}
"""
            }
        )
        rules = {f.rule for f in findings}
        self.assertIn("LCH-01", rules)
        self.assertIn("LCH-02", rules)
        self.assertIn("LCH-03", rules)

    def test_body_render_and_swift62_concurrency_traps_flagged(self) -> None:
        findings = self._audit(
            {
                "Package.swift": """
// swift-tools-version: 5.9
import PackageDescription
let package = Package(name: "OldApp")
""",
                "Sources/HeavyView.swift": """
import SwiftUI
import Combine

struct HeavyView: View {
    let items: [String]
    var body: some View {
        let _ = DateFormatter()
        let _ = UUID()
        ScrollView {
            VStack {
                ForEach(items, id: \\.self) { item in
                    Text(item)
                        .shadow(radius: 6)
                }
            }
        }
    }
}

final class Loader: @unchecked Sendable {
    var timer = Timer.scheduledTimer(withTimeInterval: 0.016, repeats: true) { _ in }
    let subject = PassthroughSubject<Void, Never>()
    nonisolated func fetch(url: URL) async throws -> Data {
        print("loading")
        return try Data(contentsOf: url)
    }
}
""",
            }
        )
        rules = {f.rule for f in findings}
        for expected in ("CNC-01", "CNC-02", "CNC-03", "BDY-01", "BDY-02", "BDY-03", "ARC-02", "ARC-03", "RND-01", "RND-02"):
            self.assertIn(expected, rules, f"Expected {expected} in {rules}")

    def test_god_object_observable_flagged(self) -> None:
        padding = "\n".join(f"    var prop{i}: Int = {i}" for i in range(410))
        findings = self._audit(
            {
                "Sources/HugeVM.swift": f"""
import Observation
@Observable
final class HugeVM {{
{padding}
}}
"""
            }
        )
        self.assertIn("ARC-01", {f.rule for f in findings})

    def test_comments_do_not_trigger_false_positives(self) -> None:
        findings = self._audit(
            {
                "Sources/CleanComments.swift": """
// print("debug") Thread.sleep(forTimeInterval: 1)
/* DateFormatter() @unchecked Sendable Timer.scheduledTimer */
let msg = "Data(contentsOf: foo) waitUntilExit()"
"""
            }
        )
        self.assertEqual(findings, [])

    def test_cli_json_and_sarif_output(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "Block.swift"
            src.write_text("import Foundation\nfunc f() { Thread.sleep(forTimeInterval: 1) }\n", encoding="utf-8")

            proc_json = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "audit_macos_perf.py"), td, "--format", "json", "--fail-on", "fail"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_json.returncode, 1)
            data = json.loads(proc_json.stdout)
            self.assertEqual(data["summary"]["fail"], 1)

            proc_sarif = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "audit_macos_perf.py"), td, "--format", "sarif", "--fail-on", "none"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_sarif.returncode, 0)
            sarif = json.loads(proc_sarif.stdout)
            self.assertEqual(sarif["version"], "2.1.0")
            self.assertEqual(sarif["runs"][0]["results"][0]["ruleId"], "LCH-02")

    def test_v21_observable_internals_and_multiline_decode(self) -> None:
        findings = self._audit(
            {
                "Package.swift": "// swift-tools-version: 6.2\nimport PackageDescription\nlet package = Package(name: \"Demo\")\n",
                "Sources/Store.swift": """
import Foundation
import Observation

struct UncomparedTheme {
    var accent: String
}

@Observable
final class DemoStore {
    var selectedItemID: UUID?
    var theme = UncomparedTheme(accent: "#0A84FF")

    nonisolated func parseBulk(_ data: Data) async -> [String] {
        let decoder = JSONDecoder()
        return (try? decoder.decode([String].self, from: data)) ?? []
    }
}
""",
                "Sources/ListView.swift": """
import SwiftUI

struct ListView: View {
    let store: DemoStore
    let items: [UUID]
    var body: some View {
        ForEach(items, id: \\.self) { id in
            Text(id == store.selectedItemID ? "Selected" : "Idle")
        }
    }
}
""",
            }
        )
        rules = {f.rule for f in findings}
        for expected in ("OBS-01", "OBS-02", "CNC-02"):
            self.assertIn(expected, rules, f"Expected {expected} in {rules}")

    def test_v22_obs01_ignores_button_tap_action_closures_but_flags_view_body(self) -> None:
        clean_action = self._audit(
            {
                "Package.swift": "// swift-tools-version: 6.2\nimport PackageDescription\nlet package = Package(name: \"Demo\")\n",
                "Sources/ActionOnlyView.swift": """
import SwiftUI

struct ActionOnlyView: View {
    let viewModel: AnyObject
    let items: [String]
    var body: some View {
        ForEach(items, id: \\.self) { item in
            Button {
                if viewModel.focusedItemID == item {
                    viewModel.focusedItemID = nil
                } else {
                    viewModel.focusedItemID = item
                }
            } label: {
                Text(item)
            }
            Button("Toggle") {
                if viewModel.selectedID == item {
                    viewModel.selectedID = nil
                }
            }
            Text(item).onTapGesture {
                if viewModel.activeKey == item {
                    viewModel.activeKey = ""
                }
            }
        }
    }
}
""",
            }
        )
        self.assertNotIn("OBS-01", {f.rule for f in clean_action})

        body_read = self._audit(
            {
                "Package.swift": "// swift-tools-version: 6.2\nimport PackageDescription\nlet package = Package(name: \"Demo\")\n",
                "Sources/LabelReadView.swift": """
import SwiftUI

struct LabelReadView: View {
    let viewModel: AnyObject
    let items: [String]
    var body: some View {
        ForEach(items, id: \\.self) { item in
            Button {
                viewModel.focusedItemID = item
            } label: {
                Text(viewModel.focusedItemID == item ? "Focused" : item)
            }
        }
    }
}
""",
            }
        )
        self.assertIn("OBS-01", {f.rule for f in body_read})


if __name__ == "__main__":
    unittest.main()
