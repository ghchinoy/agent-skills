---
name: macos-hig-layout
description: "Guidelines and assistance for creating macOS applications compliant with Apple's Human Interface Guidelines regarding App Anatomy, Scenes, Windows, Split Views, Inspectors, Toolbars, and Displays."
license: Apache-2.0
metadata:
  author: ghchinoy
  version: "2.1.0"
---

# macOS HIG: Layout, Scenes & Window Management

Design and implement native macOS app anatomy, desktop windowing, split-view navigation, inspectors, toolbars, and multi-display ergonomics aligned with Apple's macOS Human Interface Guidelines (macOS 26 Tahoe / macOS 27+).

## Bundled References

- `references/WindowManagement.swift` — Idiomatic SwiftUI macOS scenes (`WindowGroup`, `DocumentGroup` notes, `Window`, `UtilityWindow`, `Settings`, `MenuBarExtra`), `NavigationSplitView` + trailing `.inspector`, customizable toolbar, and sensible resize constraints.
- `references/LAYOUT_PATTERNS.md` — Decision matrix for macOS scenes, sidebar vs. inspector roles, anti-iOS-hallucination rules, toolbar design, and modality guidelines.

---

## 1. Core Desktop Ergonomics
1. **Large & Multi-Display Canvas:** Users run macOS on large, high-resolution, and multi-display setups at 1–3 feet viewing distance. Present rich, scannable multi-pane content with fewer nested navigation levels and minimal modality.
2. **Fluid Window Management:** Let people resize, tile, hide, show, move across displays, and take windows into Full-Screen mode without visual glitches or broken layouts.
3. **Active vs. Inactive States:** Users keep many windows open simultaneously. Let system controls, titlebars, and accent highlights dim naturally when a window moves to the background.
4. **Personalization:** Support customizable toolbars (`.toolbar(id:)`), collapsible sidebars and inspectors, and remembered window placement/sizing.

---

## 2. Standard macOS Scenes & App Anatomy

Avoid reinventing desktop chrome or importing iOS navigation habits into macOS:

| Purpose | Idiomatic macOS Scene / Pattern | Anti-Pattern to Avoid |
| :--- | :--- | :--- |
| Primary app window(s) | `WindowGroup` (or `DocumentGroup` for file-based apps) | Single fixed-size non-resizable window |
| Single-instance tool/palette | `Window("...", id:)` or `UtilityWindow("...", id:)` | Re-spawning duplicate tool windows |
| App preferences | Dedicated `Settings { ... }` scene (`⌘,`) + `SettingsLink` | In-app modal sheet, sidebar tab, or custom "Preferences" window |
| Persistent status utility | `MenuBarExtra` (use sparingly, only for status/utility workflows) | Hiding a full workspace app solely inside a menu bar popover |
| Primary app navigation | Leading sidebar via `NavigationSplitView` + `SidebarCommands` | iOS bottom tab bar, `.tabViewStyle(.page)`, or deprecated `NavigationView` |
| Contextual item properties | Trailing `.inspector(isPresented:)` + `InspectorCommands` | Stuffing inspector properties into a leading sidebar or modal sheet |

---

## 3. Toolbars, Sidebars & Inspectors

- **Unified Toolbar Chrome:** Place high-frequency window actions, sidebar/inspector toggles, and search in `.toolbar` integrated with the window titlebar. Avoid painting opaque custom backgrounds over toolbars or sidebars so Liquid Glass translucency and scroll edge effects work automatically.
- **Customizable Toolbars & Menu Bar Parity:** Use `.toolbar(id:)` + `ToolbarItem(id:)` where appropriate so users can customize or hide the toolbar. **Every toolbar command must also exist in the Menu Bar** (see `macos-hig-interaction`).
- **Sidebar vs. Inspector Separation:**
  - **Leading Sidebar** answers *"what am I navigating to?"* (collections, projects, workspaces).
  - **Trailing Inspector** answers *"what are the properties of my current selection?"* (metadata, formatting, attributes).
- **Modality Discipline:** Reserve sheets and alerts for focused, self-contained decisions that genuinely block progress on the parent window. Prefer popovers, inspectors, or inline panels when users need to reference underlying content.

---

## 4. Window Sizing, Tiling, SwiftPM Activation & Full-Screen
- **Three-part sizing contract:** Always pair `.frame(minWidth: ..., minHeight: ...)` on primary content with `.windowResizability(.contentMinSize)` and a comfortable `.defaultSize(width:height:)` on the scene (reserve `.contentSize` strictly for compact fixed-content utility/settings windows). Keep primary `minWidth <= 800pt` (ideally `680–760pt`) so users can tile the app cleanly in macOS half-screen Window Tiling on 13–16" MacBook and 1080p displays.
- **Standalone SwiftPM Executable Activation (Critical):** When shipping a macOS SwiftUI app as a standalone SwiftPM executable target (especially when combining `WindowGroup` + `UtilityWindow`), wire `@NSApplicationDelegateAdaptor` calling `NSApp.setActivationPolicy(.regular)` and `NSApp.activate()` inside `applicationDidFinishLaunching`. Without explicit regular activation, standalone SwiftPM binaries can launch with zero visible foreground windows despite compiling cleanly.
- **`UtilityWindow` Menu Hygiene:** `UtilityWindow` automatically adds its own show/hide item to the **View** menu; attach `.commandsRemoved()` to `UtilityWindow` whenever you expose a custom toggle command/shortcut in `.commands` to avoid duplicate menu items.
- Verify that every primary window works cleanly in macOS Window Tiling (left/right halves, quarters) and native Full-Screen mode without clipping toolbars or losing safe-area breathing room.

---

## Instructions
When assisting with macOS layout, navigation, or windowing:
1. Read `references/LAYOUT_PATTERNS.md` when choosing scenes, deciding between sheets/popovers/inspectors, or auditing iOS-to-macOS port mistakes.
2. Reference `references/WindowManagement.swift` for idiomatic SwiftUI scene declarations, toolbar customization, and resize bounds.
3. Flag unnecessary modality, non-resizable main windows, deprecated `NavigationView`, iOS-style bottom tab bars, or modal Settings sheets as HIG violations.
4. Coordinate with `macos-hig-foundations` for Liquid Glass materials/accessibility and `macos-hig-reviewer` for static + live window geometry verification.
