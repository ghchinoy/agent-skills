---
name: macos-hig-interaction
description: "Guidelines and assistance for creating macOS applications compliant with Apple's Human Interface Guidelines regarding Input, Keyboard Navigation, Touch & Gestures, Menu Bar, Dock, Control Center, and System Features."
license: Apache-2.0
metadata:
  author: ghchinoy
  version: "2.1.0"
---

# macOS HIG: Interaction, Inputs & System Features

Design and implement native macOS interaction models — keyboard-first workflows, high-precision pointer controls, WWDC 2026 touch and gesture adaptability, Menu Bar parity, Dock menus, Control Center controls, and system integration.

## Bundled References

- `references/CommandsAndMenus.swift` — SwiftUI Menu Bar architecture (`Commands`, `SidebarCommands`, `ToolbarCommands`, `InspectorCommands`, `FindCommands`, `@FocusedValue` active-window routing, standard shortcuts, and contextual menus).
- `references/HoverAndInputs.swift` — Safe, accessible pointer hover (`pointerStyle` / guarded visual feedback without cursor-stack leaks), continuous pointer precision, keyboard focus (`@FocusState`), and touch-friendly control disclosure.

---

## 1. Multi-Modal Input Principles (Keyboard, Pointer & Touch)

1. **Keyboard-First & Full Keyboard Access:** Every workflow must be completable from the keyboard. Wire standard macOS shortcuts (`⌘N` New, `⌘O` Open, `⌘S` Save, `⌘W` Close Window, `⌘Q` Quit, `⌘,` Settings, `⌘F` Find, `⌘Z`/`⇧⌘Z` Undo/Redo, `Esc` dismiss/cancel) and manage focus cleanly with `@FocusState`, `.focusable()`, and `.focusSection()`.
2. **High-Precision Pointer Support:** Support pixel-accurate selection, contextual right-click menus (`.contextMenu`), drag-and-drop (`.draggable` / `.dropDestination`), and subtle hover feedback — **without** leaking `NSCursor` stacks or gating critical actions exclusively behind hover.
3. **Touch Input & Gestures on macOS (WWDC 2026 HIG):** Design controls so they work cleanly across mouse, trackpad, keyboard, and touch input:
   - Never hide primary actions behind hover-only disclosure with no keyboard/touch alternative; support revealing secondary/hidden controls gracefully via touch or selection without inflating desktop pointer density.
   - Align trackpad and touch gestures (pinch to zoom, two-finger scroll, swipe actions) with platform conventions.

---

## 2. Core macOS System Features

### The Menu Bar (Mandatory Command Completeness)
- **Every major action and every toolbar button must appear in the Menu Bar**, since users can customize or hide toolbars or navigate via Help menu search.
- **Disable rather than hide unavailable commands:** Keep both halves of toggle/lifecycle commands visible (e.g., `Load` / `Unload`) and apply `.disabled(...)` to the inapplicable item rather than conditionally removing it with `if`.
- Preserve standard top-level menus (**App**, **File**, **Edit**, **View**, **Window**, **Help**) and use system command groups (`SidebarCommands`, `ToolbarCommands`, `InspectorCommands`, `TextEditingCommands`, `FindCommands`).
- Use **`Settings...` (`⌘,`)** — never legacy *"Preferences..."* — wired through the SwiftUI `Settings` scene, and persist the active `Settings` `TabView` pane across launches via `@AppStorage`.
- **Alert & Modality Safety:** Keep alerts to `<= 3` buttons, title the cancel action `"Cancel"`, and **never** assign `.keyboardShortcut(.defaultAction)` to a `role: .destructive` button.
- Route commands to the active window via `@FocusedValue` / `@FocusedBinding` instead of global singletons so multi-window apps behave predictably.

### Dock Menus, Menu Bar Extras & Control Center
- **Dock Menus:** Offer succinct contextual shortcuts (e.g., open recent workspace, start/pause task) via `NSApplicationDelegate.applicationDockMenu(_:)`, but **never make a command exclusive to the Dock menu**.
- **Menu Bar Extras (`MenuBarExtra`):** Use sparingly for persistent background status or quick-toggle utilities; ensure icons use template/monochrome legibility across translucent and light/dark menu bars.
- **Control Center (`ControlWidget`, macOS 26+):** Expose high-value quick toggles or triggers to Control Center and customizable menu bar controls when appropriate.

### File Management, Undo & Generative AI / Writing Tools
- **Standard File Dialogs:** Use SwiftUI `.fileImporter` / `.fileExporter` or AppKit `NSOpenPanel` / `NSSavePanel` rather than custom file-browser views so users retain Quick Look, iCloud Drive, tags, and sandboxing entitlements.
- **Undo / Redo:** Register destructive or editing mutations with `UndoManager` (`@Environment(\.undoManager)`).
- **Generative AI & Writing Tools (WWDC 2025–2026 HIG):** When integrating Apple Intelligence, Foundation Models, or custom AI features, provide clear affordances distinguishing AI-generated content, allow direct user refinement and feedback, keep operations non-destructive with Undo, and leave standard Writing Tools enabled on editable text views.

---

## Instructions
When assisting with macOS inputs, commands, or system features:
1. Verify Menu Bar completeness and toolbar-to-menu-bar command parity using `references/CommandsAndMenus.swift` as the structural template.
2. Verify that `Settings...` (`⌘,`) uses the native `Settings` scene (not *"Preferences"* or a modal sheet) and that shortcuts follow macOS conventions.
3. Inspect hover, pointer, and gesture code against `references/HoverAndInputs.swift` — reject hover-only actions, non-focusable `Text` click targets (use `Button`), and unbalanced `NSCursor.push()`/`pop()` calls.
4. Confirm standard file dialogs, Undo/Redo, and keyboard-only/touch accessibility before handing off to `macos-hig-reviewer`.
