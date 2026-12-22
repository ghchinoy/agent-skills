---
name: macos-hig-reviewer
description: "A comprehensive macOS Human Interface Guidelines code, bundle, and live-UI compliance reviewer. Audits SwiftUI/AppKit codebases, compiled .app bundles, and running macOS windows against Apple's macOS HIG (Liquid Glass, scenes, Menu Bar, Accessibility, Color/Typography) using static validators, SwiftLint, a live AXUIElement inspector, and an XCTest oracle."
license: Apache-2.0
metadata:
  author: ghchinoy
  version: "2.2.0"
---

# macOS HIG: Compliance Reviewer

Orchestrate an end-to-end Apple macOS Human Interface Guidelines audit across **source code**, **compiled `.app` bundles**, and **live rendered macOS windows** (macOS 26 Tahoe / macOS 27+).

## Bundled Auditors, Oracles & References

- `references/HIG_RULE_CATALOG.md` — Complete rule catalog (`GLS-*`, `SCN-*`, `MEN-*`, `WIN-*`, `A11Y-*`, `CLR-*`, `TYP-*`, `INP-*`, `BND-*`, `LIVE-*`) with severity definitions and remediations.
- `scripts/audit_macos_hig.py` — Tier 1 zero-dependency Python 3 Swift lexical scanner + compiled `.app` bundle `Info.plist`/assets/`*.lproj` auditor (supports `text`, `json`, and `sarif` output); verified by `scripts/test_audit_macos_hig.py`.
- `scripts/check_contrast.py` — Tier 1 zero-dependency offline WCAG 2.1 & Apple HIG color contrast calculator (supports `#RGB`/`#RRGGBB`/`#RRGGBBAA`/`rgb()`/`rgba()` and opaque `--backdrop` alpha compositing against Apple's `4.5:1` / `3.0:1` / `7.0:1` thresholds).
- `scripts/hig-inspect.swift` — Tier 2 native Swift live-app inspector (`AppKit` + `ApplicationServices` `AXUIElement` + `CGWindowListCopyWindowInfo` + `/usr/sbin/screencapture`) for auditing running macOS windows, live Menu Bars, VoiceOver labels, target sizes, control overlaps, and capturing window screenshots for multimodal visual review.
- `assets/swiftlint.yml` — Tier 3 low-noise macOS HIG SwiftLint configuration.
- `assets/HIGOracleUITests.swift` — Tier 3 drop-in macOS 14+ `XCTestCase` oracle running Apple's native `XCUIApplication.performAccessibilityAudit(for: .all)`, Menu Bar checks, `⌘,` Settings, and Full Keyboard Access traversal.

*Companion skills:* Pair with `macos-hig-foundations` (Liquid Glass, accessibility, color/typography), `macos-hig-layout` (scenes, windows, split views, inspectors), `macos-hig-interaction` (menus, shortcuts, pointer/touch), and `quick-bounce-assessor` (launch/render performance).

---

## Review Workflow

### Step 1: Tier 1 Static Source & `.app` Bundle Audit
Run the deterministic Python validator against the Swift project root (and optionally a built `.app` bundle):

```bash
./scripts/audit_macos_hig.py /path/to/MacApp
./scripts/audit_macos_hig.py /path/to/MacApp --bundle /path/to/Build/MacApp.app --format json
./scripts/audit_macos_hig.py /path/to/MacApp --format sarif --fail-on fail
./scripts/check_contrast.py --fg "#9A9A9A" --bg "#DCDCDC" --size 11
```

If `swiftlint` is installed (`brew install swiftlint`), optionally run it with the bundled configuration:

```bash
swiftlint lint --config <path-to-plugin-swiftlint-yml> /path/to/MacApp
```

### Step 2: Tier 2 Live Running-App & Visual Inspection (macOS)
When a compiled macOS app can be launched locally (and Accessibility permission is granted to your runner), run the native Swift live inspector to verify actual rendered output:

```bash
./scripts/hig-inspect.swift --app "MyApp" --screenshot /tmp/hig-shots --json
./scripts/hig-inspect.swift --pid 12345 --fail-on fail
```

Inspect any captured window PNGs visually to verify Liquid Glass clarity, dark/light contrast, toolbar density, alignment, and absence of text clipping.

### Step 3: Tier 3 Authoritative `XCTest` Runtime Oracle
For CI-grade contrast, hit-region, clipping, and hierarchy verification, copy `assets/HIGOracleUITests.swift` into the project's macOS UI Test target and run it via `xcodebuild test`:

```bash
xcodebuild test -scheme MyMacApp -destination 'platform=macOS' -only-testing:MyMacAppUITests/HIGOracleUITests
```

### Step 4: Manual Semantic HIG Review
Confirm the behavioral dimensions no static rule can prove alone:
1. **Liquid Glass & Two-Layer Hierarchy:** Content stays in the content layer; Liquid Glass floats strictly in the navigation/control layer; Reduce Transparency & Increase Contrast remain legible.
2. **Desktop Ergonomics & Scenes:** Multi-pane density fits 1–3 ft desktop viewing; primary windows resize cleanly across tiling and Full-Screen; Settings live in a `Settings` scene (`⌘,`), never a modal sheet.
3. **Menu Bar Parity & Multi-Modal Input:** Every toolbar action is duplicated in the Menu Bar; workflows complete via keyboard-only (`Tab`, shortcuts, `Esc`), precision pointer, and touch disclosure without hover-only traps.
4. **Native Control Fidelity:** Flag custom scrollbars, fake window traffic lights, or iOS-style bottom tab bars unless explicitly justified (e.g., a game).

---

## Report Format

Produce a structured report grouped by severity with exact `file:line` or live `Window(...)` evidence, concrete fixes, an explicit **Basis** tag (`Deterministic / Verified` for tool-verified contrast/bundle/AX/XCTest checks, `Heuristic` for static scanner leads confirmed in source, or `Judgment Call` for semantic design critique), and a closing **`Not Checked`** section listing what could not be verified (e.g., Dark Mode rendering, live VoiceOver traversal, or compiled `.app` bundle if absent):

| Severity | Meaning |
| :--- | :--- |
| **FAIL (Blocker)** | Liquid Glass in content layer (`GLS-01`) or glass-on-glass (`GLS-02`), iOS-only API leak (`SCN-01`), missing Menu Bar commands (`MEN-01`), unlabeled interactive VoiceOver controls (`A11Y-01`, `LIVE-04`), `< 16pt` targets (`LIVE-05`), or broken `.app` `Info.plist` (`BND-01`). |
| **WARN (Actionable)** | Uncontained sibling glass (`GLS-02`), opaque toolbar overrides (`GLS-03`), missing `Settings` scene (`SCN-03`), legacy `"Preferences"` copy (`MEN-02`), non-resizable main window (`WIN-01`), missing Reduce Motion (`A11Y-03`), hardcoded colors/fonts (`CLR-01`, `TYP-01`), or live screen-fit/overlap warnings (`LIVE-01`, `LIVE-06`). |
| **PASS** | Zero blockers across static, bundle, and verified live/oracle checks. |
