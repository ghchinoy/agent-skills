# macOS HIG Review Rule Catalog

Structured rule reference used by `scripts/audit_macos_hig.py` (Tier 1 static + `.app` bundle), `scripts/hig-inspect.swift` (Tier 2 live AX/window inspector), and `assets/HIGOracleUITests.swift` (Tier 3 XCTest runtime oracle).

## Tier 1: Static Swift & Compiled `.app` Bundle Rules (`audit_macos_hig.py`)

| Rule ID | Severity | Category | Check & Remediation |
| :--- | :--- | :--- | :--- |
| `GLS-01` | **FAIL** | Liquid Glass | `.glassEffect()` used inside content-layer containers (`List`, `ScrollView`, `Table`, `ForEach`). Reserve Liquid Glass for navigation/control chrome; use standard materials or semantic backgrounds in the content layer. |
| `GLS-02` | **FAIL / WARN** | Liquid Glass | Nested glass-on-glass (`FAIL`) or multiple sibling `.glassEffect()` calls lacking a wrapping `GlassEffectContainer` (`WARN`). |
| `GLS-03` | **WARN** | Liquid Glass | Explicit `.toolbarBackground(.visible)` overriding automatic Liquid Glass toolbar & scroll edge effects. |
| `SCN-01` | **FAIL** | App Anatomy | Unguarded iOS-only APIs (`import UIKit`, `.navigationBarTitleDisplayMode`, `.navigationBarTitle`, `.navigationBarItems`, `.tabViewStyle(.page)`, `UIScreen.main`, `UIApplication.shared`) outside `#if os(iOS)` / `#if !os(macOS)`. |
| `SCN-02` | **WARN** | App Anatomy | Deprecated `NavigationView` — migrate to `NavigationSplitView` or `NavigationStack`. |
| `SCN-03` | **WARN** | App Anatomy | Project uses `@AppStorage` without declaring a standard macOS `Settings { ... }` scene (`⌘,`). |
| `SCN-04` | **WARN** | App Anatomy | Standalone SwiftPM macOS App combines `WindowGroup` + `UtilityWindow` without `@NSApplicationDelegateAdaptor` calling `NSApp.setActivationPolicy(.regular)` + `NSApp.activate()`. |
| `MEN-01` | **FAIL** | Menu Bar | SwiftUI `@main ... App` defines no `.commands`, `CommandGroup`, `CommandMenu`, `SidebarCommands`, `ToolbarCommands`, `InspectorCommands`, and has no AppKit `NSMenu`/`MainMenu.xib`/`Main.storyboard`. |
| `MEN-02` | **WARN** | Menu Bar | Legacy `"Preferences"` copy in UI controls/menus instead of macOS 13+ `"Settings"`. |
| `WIN-01` | **WARN** | Windowing | Primary `WindowGroup` combines fixed `.frame(width:height:)` with `.fixedSize()`, preventing user resizing. |
| `A11Y-01` | **FAIL** | Accessibility | Icon-only `Button` (`Image(systemName:)` without `Text`/`Label`) missing `.accessibilityLabel(...)`. |
| `A11Y-02` | **WARN** | Accessibility / Input | `.onTapGesture` without `.accessibilityAddTraits(.isButton)` (prefer `Button`), or `NSCursor.*.push()` inside `.onHover` (stuck-cursor hazard). |
| `A11Y-03` | **WARN** | Motion | Project uses `withAnimation` / `.animation(` without referencing `accessibilityReduceMotion`. |
| `CLR-01` | **WARN** | Color / Dark Mode | Hardcoded `Color.white`, `Color.black`, `.foregroundStyle(.white/.black)`, `Color(red:)`, or `NSColor(srgbRed:)` instead of semantic system colors. Verify suspicious pairs deterministically with `scripts/check_contrast.py`. |
| `TYP-01` | **WARN** | Typography | Fixed `.font(.system(size: ...))` or `NSFont.systemFont(ofSize:)` / `NSFont.monospacedSystemFont(ofSize:)` bypassing semantic text styles (`.body`, `.headline`, etc.). |
| `INP-01` | **WARN** | Modern APIs | Deprecated `.cornerRadius(...)` — migrate to `.clipShape(.rect(cornerRadius:))` or `RoundedRectangle(style: .continuous)`. |
| `BND-01` | **FAIL** | `.app` Bundle | Missing/invalid `Contents/Info.plist` or missing core identity keys (`CFBundleIdentifier`, `CFBundleName`/`CFBundleDisplayName`, `CFBundleShortVersionString`). |
| `BND-02` | **WARN** | `.app` Bundle | Missing recommended macOS metadata (`LSApplicationCategoryType`, `NSHumanReadableCopyright`, `LSMinimumSystemVersion`, `NSPrincipalClass`). |
| `BND-03` | **WARN** | `.app` Bundle | Missing `CFBundleIconName`/`CFBundleIconFile` or missing `Assets.car`/`.icns`/Icon Composer `.icon` in `Contents/Resources/`. |
| `BND-04` | **WARN** | `.app` Bundle | Empty `Contents/Resources/*.lproj` localization directories. |

## Tier 2: Live Window & Accessibility Tree Rules (`hig-inspect.swift`)

| Rule ID | Severity | Check & Remediation |
| :--- | :--- | :--- |
| `LIVE-01` | **WARN** | Window frame extends outside `NSScreen.visibleFrame`, or window screenshot capture failed. |
| `LIVE-02` | **WARN** | Standard window exposes no minimize, zoom, or full-screen buttons. |
| `LIVE-03` | **WARN** | Live `AXMenuBar` missing expected top-level menus, exposes legacy `"Preferences..."`, or contains duplicate command shortcuts in the same menu. |
| `LIVE-04` | **FAIL** | Live interactive control (`AXButton`, `AXCheckBox`, `AXPopUpButton`, `AXTextField`, `AXSlider`, `AXRadioButton`, `AXMenuButton`, `AXSegmentedControl`) has empty `AXTitle`, `AXDescription`, and `AXHelp`. |
| `LIVE-05` | **FAIL / WARN** | Interactive control target `< 16pt` (`FAIL`) or standard button `< 20pt` (`WARN`). |
| `LIVE-06` | **WARN** | Visible enabled peer interactive controls overlap by `> 25%` of the smaller control's area. |

## Tier 3: XCTest Runtime Oracle (`HIGOracleUITests.swift`)

Uses Apple's native `XCUIApplication.performAccessibilityAudit(for: .all)` (macOS 14+) to check authoritative contrast ratios, hit regions, text clipping, element descriptions, and parent-child accessibility integrity, plus `⌘,` Settings, `⌘W` window close, and Full Keyboard Access `Tab` traversal.
