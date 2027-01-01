---
name: flutter-macos-release
description: "macOS release, inside-out Developer ID code signing, Apple notarization, DMG packaging, portable helper/daemon dylib bundling (Contents/Helpers + otool -L gate), local AMFI-safe symlink installation, and Release Please automation for Flutter macOS desktop apps. Includes a static and compiled .app bundle release auditor (scripts/audit_macos_release.py)."
license: Apache-2.0
compatibility: Requires python3; macOS codesign/otool/notarytool/stapler/spctl required for live signing and bundle verification.
metadata:
  author: ghchinoy
  version: "1.0.0"
---

# Flutter macOS Release, Signing & Notarization

Build, sign, notarize, staple, and distribute Gatekeeper-clean Flutter macOS `.app` bundles and `.dmg` installers — including apps that embed native Go/Rust/CGO helper binaries and non-system dynamic libraries (e.g., Homebrew `icu4c`).

## Official & Companion Alignment

- **Official Tooling:** Pair with **`dart mcp-server`** (`analyze_files`, `run_tests`) before cutting releases and Apple's `codesign`, `otool`, `install_name_tool`, `xcrun notarytool`, `xcrun stapler`, and `spctl`.
- **Sibling & Companion Skills:**
  - Audit UI/a11y/XIB hygiene first with [`flutter-ui-reviewer`](../flutter-ui-reviewer/SKILL.md) and [`flutter-desktop-hig`](../flutter-desktop-hig/SKILL.md).
  - Verify cold-launch & frame budgets with `flutter-jank-assessor` (`flutter-performance`).
  - Use `macos-hig-reviewer` (`macos-hig`) for deep compiled `.app` icon/localization/Info.plist checks.

## Bundled Auditors & References

- [`references/INSIDE_OUT_SIGNING_AND_NOTARIZATION.md`](references/INSIDE_OUT_SIGNING_AND_NOTARIZATION.md) — Complete engineering playbook: `Contents/Helpers/` layout, `@loader_path` / `@executable_path/../Frameworks` dylib bundling + `otool -L` portability gate, 5-stage inside-out signing order, ephemeral CI Keychain setup, `notarytool` + `stapler` + `spctl`, DMG creation, AMFI-safe local symlink dev installs, surgical `prune`, and Release Please (`release-type: dart`).
- [`scripts/audit_macos_release.py`](scripts/audit_macos_release.py) — Tier 1 static & Tier 2 compiled `.app` bundle auditor (`FLREL-*`, supports `text`, `json`, `sarif`); verified by [`scripts/test_audit_macos_release.py`](scripts/test_audit_macos_release.py).

---

## Core Invariants (Non-Negotiable)

1. **Helper Executables Live in `Contents/Helpers/`, Never `Contents/Resources/` (`FLREL-HELP-01`):**
   - Placing loose Mach-O binaries inside `Contents/Resources/` violates Apple bundle layout rules and breaks notarization / strict code signing.
2. **Mandatory `otool -L` Portability Gate (`FLREL-BND-01`):**
   - If a bundled Go/Rust/CGO helper links against `/opt/homebrew/` or `/usr/local/` (e.g., `icu4c`), copy those `.dylib`s recursively into `Contents/Frameworks/`, rewrite install names to `@loader_path/<lib>` and `@executable_path/../Frameworks/<lib>`, and fail the build if `otool -L` reports any `/opt/homebrew/`, `/usr/local/`, or `/Users/` path.
3. **Sign Inside-Out — NEVER `codesign --deep` (`FLREL-SIGN-01`):**
   - Strip extended attributes (`xattr -cr App.app`), then sign strictly innermost-to-outermost with `--force --options runtime --timestamp`:
     1. Loose `Contents/Frameworks/*.dylib`
     2. Nested `.dylib`s inside `Contents/Frameworks/*.framework`, then each `.framework`
     3. Helper binaries in `Contents/Helpers/*` (with dedicated `helper.entitlements`)
     4. `Contents/PlugIns/*` (if any)
     5. Outer `App.app` LAST (with `macos/Runner/Release.entitlements`)
   - Note: `codesign --verify --deep --strict` is valid for *verification*; `--deep` is forbidden only for *signing*.
4. **Hardened Runtime & Entitlements (`FLREL-ENT-01`):**
   - Never leave `com.apple.security.get-task-allow: true` in `Release.entitlements` (Apple notarization rejects it).
   - If the app wraps local developer CLIs (`bd`, `git`, `tmux`, etc.), `com.apple.security.app-sandbox` must be `<false/>`, and outbound HTTPS APIs require `com.apple.security.network.client: <true/>` under Hardened Runtime.
5. **Use `xcrun notarytool` + `stapler` (`FLREL-NOTAR-01`):**
   - Submit `.app` (zipped via `ditto -c -k --keepParent`) with `xcrun notarytool submit --wait`, staple with `xcrun stapler staple`, validate with `spctl --assess --type execute`, then build/sign/notarize/staple the drag-and-drop `.dmg` (`spctl --assess --type open --context context:primary-signature`). Never use retired `xcrun altool`.
6. **Local Dev Deployment Without AMFI Crashes:**
   - Copying an ad-hoc-signed, unsandboxed `.app` into `/Applications/` triggers macOS AMFI (`com.apple.provenance`) instant launch kill. For local dev installs, **symlink** (`ln -s "$PWD/build/macos/Build/Products/Release/MyApp.app" /Applications/MyApp.app`) and use surgical build cache pruning instead of `flutter clean` so the symlink stays valid.
7. **Bundle Identifier Stability & Release Please (`FLREL-VER-01`):**
   - Never leave `PRODUCT_BUNDLE_IDENTIFIER` as `com.example.*` — and never change it after shipping (macOS keys `NSUserDefaults` / `shared_preferences` to it).
   - Let Google Release Please (`release-type: dart` in `release-please-config.json`) own `pubspec.yaml` version bumps and `CHANGELOG.md` via Conventional Commits.

---

## Audit Workflow

### Step 1: Static Release Pipeline Audit
```bash
./scripts/audit_macos_release.py /path/to/flutter_app
./scripts/audit_macos_release.py /path/to/flutter_app --format json --fail-on fail
```

### Step 2: Compiled `.app` Bundle Verification (macOS)
After `flutter build macos --release` and packaging/signing:
```bash
./scripts/audit_macos_release.py /path/to/flutter_app \
  --bundle /path/to/flutter_app/build/macos/Build/Products/Release/MyApp.app
```
Checks `codesign --verify --deep --strict`, scans `Contents/Resources/` for misplaced Mach-O binaries, and runs the `otool -L` non-system dylib portability gate across `Contents/Helpers/` and `Contents/Frameworks/`.

### Step 3: Gatekeeper & Notarization Acceptance (Developer ID Builds)
```bash
xcrun stapler validate /path/to/MyApp.app
spctl --assess --type execute --verbose=4 /path/to/MyApp.app
xcrun stapler validate dist/MyApp-macOS.dmg
spctl --assess --type open --context context:primary-signature --verbose=4 dist/MyApp-macOS.dmg
```

---

## Report Format

Report findings grouped by `FAIL` / `WARN` / `PASS` with `file:line` or bundle path evidence, **Basis** (`Deterministic / Verified` for plist/codesign/otool checks; `Heuristic` for workflow/script regex scans), concrete fixes, and a **`Not Checked`** list (e.g., live Developer ID notarization ticket if only ad-hoc signed locally).
