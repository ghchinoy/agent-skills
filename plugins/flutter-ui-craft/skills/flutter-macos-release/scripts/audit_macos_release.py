#!/usr/bin/env python3
"""Zero-dependency Flutter macOS release, signing & notarization auditor.

Audits macOS entitlements, AppInfo.xcconfig bundle identity, packaging scripts,
GitHub Actions release workflows, and optional compiled `.app` bundles against
Apple notarization & inside-out signing invariants (`FLREL-*`).

Supports human-readable text, JSON, and SARIF 2.1.0 output formats.
"""

from __future__ import annotations

import argparse
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

TOOL_NAME = "audit_macos_release"
TOOL_VERSION = "1.0.0"

MACHO_MAGICS = {
    b"\xfe\xed\xfa\xce",  # MH_MAGIC
    b"\xce\xfa\xed\xfe",  # MH_CIGAM
    b"\xfe\xed\xfa\xcf",  # MH_MAGIC_64
    b"\xcf\xfa\xed\xfe",  # MH_CIGAM_64
    b"\xca\xfe\xba\xbe",  # FAT_MAGIC
    b"\xbe\xba\xfe\xca",  # FAT_CIGAM
}

RULE_DOCS: dict[str, tuple[str, str]] = {
    "FLREL-ENT-01": (
        "FAIL",
        "macos/Runner/Release.entitlements missing, invalid XML plist, or enables debug-only get-task-allow.",
    ),
    "FLREL-SIGN-01": (
        "FAIL",
        "Packaging script or workflow invokes `codesign --deep` for signing (Apple anti-pattern that breaks notarization).",
    ),
    "FLREL-SIGN-02": (
        "WARN",
        "Developer ID codesign invocation omits `--options runtime` (Hardened Runtime) or `--timestamp`.",
    ),
    "FLREL-NOTAR-01": (
        "FAIL",
        "Workflow or script uses retired `xcrun altool` instead of `xcrun notarytool`.",
    ),
    "FLREL-VER-01": (
        "WARN",
        "macos/Runner/Configs/AppInfo.xcconfig uses template `com.example.*` or missing PRODUCT_BUNDLE_IDENTIFIER.",
    ),
    "FLREL-HELP-01": (
        "WARN",
        "Packaging script copies helper executables into Contents/Resources instead of Contents/Helpers.",
    ),
    "FLREL-BND-01": (
        "FAIL",
        "Compiled .app bundle fails codesign verification, has Mach-O binaries in Contents/Resources, or links non-portable Homebrew/local dylibs.",
    ),
}


@dataclass
class Finding:
    rule: str
    severity: str  # FAIL or WARN
    file: str
    line: int
    message: str
    remediation: str


def line_at(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def is_macho_file(path: Path) -> bool:
    try:
        if not path.is_file() or path.is_symlink():
            return False
        with path.open("rb") as fh:
            magic = fh.read(4)
        return magic in MACHO_MAGICS
    except OSError:
        return False


def check_entitlements(root: Path, findings: list[Finding]) -> None:
    ent_path = root / "macos/Runner/Release.entitlements"
    if not (root / "macos").is_dir():
        return
    if not ent_path.is_file():
        findings.append(
            Finding(
                rule="FLREL-ENT-01",
                severity="FAIL",
                file="macos/Runner/Release.entitlements",
                line=1,
                message="Missing macos/Runner/Release.entitlements for macOS release builds.",
                remediation="Create valid XML macos/Runner/Release.entitlements specifying sandbox and network posture.",
            )
        )
        return

    try:
        with ent_path.open("rb") as fh:
            plist = plistlib.load(fh)
    except Exception as exc:  # noqa: BLE001
        findings.append(
            Finding(
                rule="FLREL-ENT-01",
                severity="FAIL",
                file="macos/Runner/Release.entitlements",
                line=1,
                message=f"Invalid Release.entitlements plist XML: {exc}",
                remediation="Fix XML syntax in macos/Runner/Release.entitlements.",
            )
        )
        return

    if plist.get("com.apple.security.get-task-allow") is True:
        findings.append(
            Finding(
                rule="FLREL-ENT-01",
                severity="FAIL",
                file="macos/Runner/Release.entitlements",
                line=1,
                message="Release.entitlements enables debug-only `com.apple.security.get-task-allow`, which Apple notarization rejects.",
                remediation="Remove `com.apple.security.get-task-allow` from Release.entitlements (keep it only in DebugProfile.entitlements).",
            )
        )


def check_app_info(root: Path, findings: list[Finding]) -> None:
    cfg = root / "macos/Runner/Configs/AppInfo.xcconfig"
    if not cfg.is_file():
        return
    text = cfg.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^\s*PRODUCT_BUNDLE_IDENTIFIER\s*=\s*(\S+)", text, re.MULTILINE)
    if not m:
        findings.append(
            Finding(
                rule="FLREL-VER-01",
                severity="WARN",
                file="macos/Runner/Configs/AppInfo.xcconfig",
                line=1,
                message="AppInfo.xcconfig is missing PRODUCT_BUNDLE_IDENTIFIER.",
                remediation="Set a permanent reverse-DNS PRODUCT_BUNDLE_IDENTIFIER before shipping (changing it wipes NSUserDefaults).",
            )
        )
    elif m.group(1).startswith("com.example."):
        findings.append(
            Finding(
                rule="FLREL-VER-01",
                severity="WARN",
                file="macos/Runner/Configs/AppInfo.xcconfig",
                line=line_at(text, m.start()),
                message=f"AppInfo.xcconfig still uses template bundle ID `{m.group(1)}`.",
                remediation="Set a unique permanent reverse-DNS PRODUCT_BUNDLE_IDENTIFIER before distribution.",
            )
        )


def collect_release_scripts(root: Path) -> list[Path]:
    candidates: list[Path] = []
    for rel_dir in (".github/workflows", "packaging", "scripts"):
        d = root / rel_dir
        if not d.is_dir():
            continue
        for dirpath, _, filenames in os.walk(d):
            for fn in sorted(filenames):
                if fn.endswith((".sh", ".yml", ".yaml", ".bash", ".zsh")):
                    candidates.append(Path(dirpath) / fn)
    mk = root / "Makefile"
    if mk.is_file():
        candidates.append(mk)
    return candidates


def check_release_scripts(root: Path, findings: list[Finding]) -> None:
    for path in collect_release_scripts(root):
        raw = path.read_text(encoding="utf-8", errors="replace")
        rel = str(path.relative_to(root))

        for lineno, line in enumerate(raw.splitlines(), start=1):
            stripped = line.strip()
            if stripped.startswith("#"):
                continue

            # FLREL-NOTAR-01: retired xcrun altool
            if re.search(r"\baltool\b.*--notarize-app|\bxcrun\s+altool\b", line):
                findings.append(
                    Finding(
                        rule="FLREL-NOTAR-01",
                        severity="FAIL",
                        file=rel,
                        line=lineno,
                        message="Uses retired `xcrun altool` notarization command.",
                        remediation="Migrate to `xcrun notarytool submit <artifact> --wait` + `xcrun stapler staple`.",
                    )
                )

            # FLREL-SIGN-01: codesign --deep used for signing (NOT --verify)
            if re.search(r"\bcodesign\b", line) and "--deep" in line and "--verify" not in line and "-v" not in line.split():
                findings.append(
                    Finding(
                        rule="FLREL-SIGN-01",
                        severity="FAIL",
                        file=rel,
                        line=lineno,
                        message="`codesign --deep` used for signing; Apple deprecates --deep signing and it breaks nested helpers/notarization.",
                        remediation="Sign inside-out: loose dylibs -> nested frameworks -> Contents/Helpers/* -> outer .app last.",
                    )
                )

            # FLREL-SIGN-02: Developer ID signing without --options runtime / --timestamp
            if re.search(r"\bcodesign\b", line) and re.search(r"Developer ID Application", line):
                missing_flags = []
                if "--options runtime" not in line and "-o runtime" not in line:
                    missing_flags.append("--options runtime")
                if "--timestamp" not in line:
                    missing_flags.append("--timestamp")
                if missing_flags:
                    findings.append(
                        Finding(
                            rule="FLREL-SIGN-02",
                            severity="WARN",
                            file=rel,
                            line=lineno,
                            message=f"Developer ID codesign command omits {', '.join(missing_flags)}.",
                            remediation="Pass `--force --options runtime --timestamp` for Hardened Runtime and Apple notarization.",
                        )
                    )

            # FLREL-HELP-01: copying executable binary into Contents/Resources/
            if re.search(r"\b(?:cp|install|mv)\b.*Contents/Resources/(?!.*\.(?:png|icns|json|plist|lproj|txt|md|svg|yaml|yml)\b)", line):
                if re.search(r"(daemon|helper|cli|bin|server|agent)", line, re.IGNORECASE):
                    findings.append(
                        Finding(
                            rule="FLREL-HELP-01",
                            severity="WARN",
                            file=rel,
                            line=lineno,
                            message="Script appears to copy a helper/daemon executable into Contents/Resources/.",
                            remediation="Embed native helper executables inside Contents/Helpers/ and sign them inside-out before the outer .app.",
                        )
                    )


def check_compiled_bundle(bundle: Path, findings: list[Finding]) -> None:
    contents = bundle / "Contents"
    if not contents.is_dir():
        findings.append(
            Finding(
                rule="FLREL-BND-01",
                severity="FAIL",
                file=str(bundle),
                line=1,
                message="Bundle path does not contain a valid macOS Contents/ directory.",
                remediation="Pass the built `.app` directory (e.g., build/macos/Build/Products/Release/MyApp.app).",
            )
        )
        return

    # 1. Scan Contents/Resources for misplaced Mach-O binaries
    res_dir = contents / "Resources"
    if res_dir.is_dir():
        for dirpath, _, filenames in os.walk(res_dir):
            for fn in sorted(filenames):
                fp = Path(dirpath) / fn
                if is_macho_file(fp):
                    findings.append(
                        Finding(
                            rule="FLREL-BND-01",
                            severity="FAIL",
                            file=str(fp),
                            line=1,
                            message=f"Mach-O executable `{fn}` found inside Contents/Resources/.",
                            remediation="Move native helper executables into Contents/Helpers/ and sign inside-out.",
                        )
                    )

    # 2. Run codesign --verify --deep --strict if codesign is available
    if shutil.which("codesign"):
        proc = subprocess.run(
            ["codesign", "--verify", "--deep", "--strict", str(bundle)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout).strip().splitlines()[0] if (proc.stderr or proc.stdout).strip() else "verification failed"
            findings.append(
                Finding(
                    rule="FLREL-BND-01",
                    severity="FAIL",
                    file=str(bundle),
                    line=1,
                    message=f"`codesign --verify --deep --strict` failed: {err}",
                    remediation="Strip xattrs (`xattr -cr`) and sign inside-out (dylibs -> frameworks -> Helpers -> .app).",
                )
            )

    # 3. Run otool -L portability gate on Contents/Helpers/* and Contents/Frameworks/*.dylib
    if shutil.which("otool"):
        targets: list[Path] = []
        helpers_dir = contents / "Helpers"
        if helpers_dir.is_dir():
            targets.extend(p for p in sorted(helpers_dir.iterdir()) if is_macho_file(p))
        fw_dir = contents / "Frameworks"
        if fw_dir.is_dir():
            targets.extend(p for p in sorted(fw_dir.glob("*.dylib")) if is_macho_file(p))

        for bin_path in targets:
            proc = subprocess.run(["otool", "-L", str(bin_path)], capture_output=True, text=True, check=False)
            if proc.returncode != 0:
                continue
            bad = [
                ln.strip().split()[0]
                for ln in proc.stdout.splitlines()[1:]
                if re.search(r"(/opt/homebrew/|/usr/local/|/Users/)", ln)
            ]
            if bad:
                findings.append(
                    Finding(
                        rule="FLREL-BND-01",
                        severity="FAIL",
                        file=str(bin_path),
                        line=1,
                        message=f"Non-portable dylib link(s) detected via `otool -L`: {', '.join(bad)}",
                        remediation="Bundle dylibs into Contents/Frameworks/ and rewrite load paths with install_name_tool (@loader_path / @executable_path/../Frameworks).",
                    )
                )


def audit_project(root: Path, bundle: Path | None = None) -> list[Finding]:
    findings: list[Finding] = []
    check_entitlements(root, findings)
    check_app_info(root, findings)
    check_release_scripts(root, findings)
    if bundle is not None:
        check_compiled_bundle(bundle, findings)
    findings.sort(key=lambda f: (0 if f.severity == "FAIL" else 1, f.rule, f.file, f.line))
    return findings


def to_sarif(findings: list[Finding]) -> dict[str, Any]:
    rules = [
        {
            "id": rid,
            "shortDescription": {"text": desc},
            "defaultConfiguration": {"level": "error" if sev == "FAIL" else "warning"},
        }
        for rid, (sev, desc) in RULE_DOCS.items()
    ]
    results = [
        {
            "ruleId": f.rule,
            "level": "error" if f.severity == "FAIL" else "warning",
            "message": {"text": f"{f.message} Fix: {f.remediation}"},
            "locations": [
                {
                    "physicalLocation": {
                        "artifactLocation": {"uri": f.file},
                        "region": {"startLine": max(1, f.line)},
                    }
                }
            ],
        }
        for f in findings
    ]
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": TOOL_NAME,
                        "version": TOOL_VERSION,
                        "rules": rules,
                    }
                },
                "results": results,
            }
        ],
    }


def format_text(findings: list[Finding], root: Path) -> str:
    fails = sum(1 for f in findings if f.severity == "FAIL")
    warns = sum(1 for f in findings if f.severity == "WARN")
    lines = [
        f"Flutter macOS Release Audit: {root}",
        f"Summary: {fails} FAIL, {warns} WARN",
    ]
    if not findings:
        lines.append("PASS: No macOS release, signing, or portability issues detected.")
        return "\n".join(lines)
    lines.append("")
    for f in findings:
        lines.append(f"[{f.severity}] {f.rule} {f.file}:{f.line}")
        lines.append(f"  {f.message}")
        lines.append(f"  Fix: {f.remediation}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Flutter macOS release, signing, notarization & portability auditor")
    parser.add_argument("path", help="Path to Flutter project root")
    parser.add_argument("--bundle", help="Optional path to compiled macOS .app bundle")
    parser.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    parser.add_argument("--fail-on", choices=("none", "fail", "warn"), default="fail")
    args = parser.parse_args(argv)

    root = Path(args.path).resolve()
    if not root.exists():
        print(f"Error: path does not exist: {root}", file=sys.stderr)
        return 2

    bundle = Path(args.bundle).resolve() if args.bundle else None
    findings = audit_project(root, bundle=bundle)

    if args.format == "json":
        payload = {
            "tool": TOOL_NAME,
            "version": TOOL_VERSION,
            "root": str(root),
            "summary": {
                "fail": sum(1 for f in findings if f.severity == "FAIL"),
                "warn": sum(1 for f in findings if f.severity == "WARN"),
            },
            "findings": [asdict(f) for f in findings],
        }
        print(json.dumps(payload, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(findings), indent=2))
    else:
        print(format_text(findings, root))

    fails = sum(1 for f in findings if f.severity == "FAIL")
    warns = sum(1 for f in findings if f.severity == "WARN")
    if args.fail_on == "fail" and fails > 0:
        return 1
    if args.fail_on == "warn" and (fails > 0 or warns > 0):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
