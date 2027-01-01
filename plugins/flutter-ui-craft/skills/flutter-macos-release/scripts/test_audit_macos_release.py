#!/usr/bin/env python3
"""Unit tests for audit_macos_release.py."""

from __future__ import annotations

import json
import plistlib
import tempfile
import unittest
from pathlib import Path

import audit_macos_release as auditor


class AuditMacosReleaseTests(unittest.TestCase):
    def _write(self, root: Path, rel: str, content: str) -> None:
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def test_flags_get_task_allow_and_example_bundle_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ent = root / "macos/Runner/Release.entitlements"
            ent.parent.mkdir(parents=True)
            with ent.open("wb") as fh:
                plistlib.dump({"com.apple.security.get-task-allow": True}, fh)
            self._write(
                root,
                "macos/Runner/Configs/AppInfo.xcconfig",
                "PRODUCT_BUNDLE_IDENTIFIER = com.example.demo\n",
            )
            findings = auditor.audit_project(root)
            rules = {f.rule for f in findings}
            self.assertIn("FLREL-ENT-01", rules)
            self.assertIn("FLREL-VER-01", rules)

    def test_flags_deep_signing_altool_missing_runtime_and_resources_helper(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ent = root / "macos/Runner/Release.entitlements"
            ent.parent.mkdir(parents=True)
            with ent.open("wb") as fh:
                plistlib.dump({"com.apple.security.app-sandbox": False}, fh)
            self._write(
                root,
                "packaging/sign.sh",
                """#!/usr/bin/env bash
cp -f daemon/my-daemon MyApp.app/Contents/Resources/my-daemon
codesign --force --deep --sign "Developer ID Application: Test" MyApp.app
xcrun altool --notarize-app -f MyApp.zip
""",
            )
            findings = auditor.audit_project(root)
            rules = {f.rule for f in findings}
            self.assertIn("FLREL-HELP-01", rules)
            self.assertIn("FLREL-SIGN-01", rules)
            self.assertIn("FLREL-SIGN-02", rules)
            self.assertIn("FLREL-NOTAR-01", rules)

    def test_allows_codesign_verify_deep_and_clean_inside_out_script(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ent = root / "macos/Runner/Release.entitlements"
            ent.parent.mkdir(parents=True)
            with ent.open("wb") as fh:
                plistlib.dump(
                    {
                        "com.apple.security.app-sandbox": False,
                        "com.apple.security.network.client": True,
                    },
                    fh,
                )
            self._write(
                root,
                "macos/Runner/Configs/AppInfo.xcconfig",
                "PRODUCT_BUNDLE_IDENTIFIER = wtf.ghc.watcher\n",
            )
            self._write(
                root,
                "packaging/package_macos.sh",
                """#!/usr/bin/env bash
cp -f daemon/watcher-daemon App.app/Contents/Helpers/watcher-daemon
codesign --force --options runtime --timestamp --sign "Developer ID Application: Test" App.app
codesign --verify --deep --strict App.app
xcrun notarytool submit App.zip --wait
""",
            )
            findings = auditor.audit_project(root)
            self.assertEqual(findings, [])

    def test_flags_macho_in_contents_resources_and_valid_sarif(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = root / "Demo.app"
            res = app / "Contents/Resources"
            res.mkdir(parents=True)
            (res / "rogue-daemon").write_bytes(b"\xcf\xfa\xed\xfe" + b"\x00" * 32)
            findings = auditor.audit_project(root, bundle=app)
            self.assertTrue(any(f.rule == "FLREL-BND-01" and "rogue-daemon" in f.message for f in findings))
            sarif = auditor.to_sarif(findings)
            self.assertEqual(sarif["version"], "2.1.0")
            self.assertGreaterEqual(len(json.loads(json.dumps(sarif))["runs"][0]["results"]), 1)


if __name__ == "__main__":
    unittest.main()
