---
name: flutter-desktop-hig
description: "Desktop Human Interface Guidelines for Flutter applications targeting macOS, Windows, and Linux. Covers macOS PlatformMenuBar parity (File/Edit/View without root rebuild storms), active Edit text intents, MainMenu.xib Settings and window tiling constraints, macos_ui / fluent_ui / yaru platform-native ergonomics, Full Keyboard Access focus traversal, precision pointer and context menus, and desktop window sizing. Complements official flutter/agent-plugins and macos-hig."
license: Apache-2.0
metadata:
  author: ghchinoy
  version: "1.0.0"
---

# Flutter UI Craft: Desktop HIG & Ergonomics

Design and implement native-feeling Flutter desktop applications across **macOS (Apple HIG + `macos_ui`)**, **Windows (Microsoft Fluent 2 + `fluent_ui`)**, and **Linux (GNOME HIG + `yaru` / `adwaita`)** — plus Material 3 Adaptive desktop apps.

## Official Ecosystem Alignment

- **Official Skills:** Pair with **`flutter/agent-plugins`** (`GoRouter`, responsive layouts, widget testing, `flutter-fix-layout-issues`) and **`dart-lang/skills`** for baseline Dart/Flutter workflows.
- **Official MCP:** Use **`dart mcp-server`** (`launch_app`, `widget_inspector` / `get_widget_tree`, `get_runtime_errors`, `run_tests`) and **Developer Knowledge MCP** (`docs.flutter.dev/ui/layout/adaptive`).
- **Sibling & Companion Skills:**
  - Pair with sibling [`flutter-foundations`](../flutter-foundations/SKILL.md) for semantic theming, WCAG AA contrast, and `Semantics`/motion adaptations.
  - Audit with sibling [`flutter-ui-reviewer`](../flutter-ui-reviewer/SKILL.md) (`FLUI-DESK-01..03`, `FLUI-INP-01`).
  - For macOS-specific native bundle, Liquid Glass, or `AXUIElement` checks, also pair with `macos-hig-layout`, `macos-hig-interaction`, and `macos-hig-reviewer`.
  - For launch-path and rebuild performance, pair with `flutter-jank-assessor` (`flutter-performance`).

## Bundled References

- [`references/PlatformMenuBarParity.dart`](references/PlatformMenuBarParity.dart) — Production macOS `PlatformMenuBar` pattern: `App`, `File`, active `Edit` text intents (`UndoTextIntent` / `CopySelectionTextIntent` / `PasteTextIntent` / `SelectAllTextIntent` via `Actions.maybeInvoke`), and `View` mode/sidebar/inspector shortcuts scoped via a dedicated `ValueNotifier` so `*App.router` never rebuilds on app ticks.
- [`references/DesktopFocusAndXib.md`](references/DesktopFocusAndXib.md) — `macos/Runner/Base.lproj/MainMenu.xib` hygiene checklist (`Settings…`, `minSize <= 800pt`), `macos_ui` layout/toolbar pitfalls, Windows Fluent 2 & Linux GNOME HIG cross-mapping, and precision pointer / context-menu rules.

---

## 1. Platform-Native Desktop Design Mapping

| Desktop OS | Authoritative HIG | Recommended Flutter Package | Key Native Expectations |
| :--- | :--- | :--- | :--- |
| **macOS** | Apple macOS HIG | `macos_ui` + `cupertino` + `PlatformMenuBar` | Global top Menu Bar (`App`, `File`, `Edit`, `View`, `Window`, `Help`), `⌘,` **Settings…** (never *Preferences…*), two-layer sidebar/content split view, `⌃⌘S` sidebar toggle, `⌥⌘I` inspector toggle, Window Tiling (`minWidth <= 800pt`). |
| **Windows** | Microsoft Fluent 2 (`fluent2.microsoft.design`) | `fluent_ui` (or Material 3 Desktop) | NavigationView pane, `Ctrl+` shortcuts, Mica/Acrylic backdrop restraint, `F10`/`Alt` accelerator discoverability, system titlebar caption buttons. |
| **Linux / GNOME** | GNOME HIG (`developer.gnome.org/hig`) | `yaru` / `adwaita` (or Material 3 Desktop) | Header bar actions, `Ctrl+,` Preferences/Settings, primary hamburger menu, clean CSD window margins, freedesktop portal file dialogs. |

---

## 2. macOS `PlatformMenuBar` Command Parity (Mandatory)

On macOS, **every primary toolbar or screen action must also be reachable from the Menu Bar** (users hide toolbars, rely on Help menu search, and expect standard keyboard shortcuts):

1. **Always ship `App`, `File`, `Edit`, and `View` menus:**
   - **App:** `About`, `Settings…` (`⌘,`), `Hide` / `Hide Others` / `Show All`, `Quit` (`⌘Q` via `PlatformProvidedMenuItem`).
   - **File:** Primary creation, open/add workspace, refresh (`⌘R`), export, close modal/tab.
   - **Edit (NEVER leave `onSelected: null`!):** Wire Undo (`⌘Z`), Redo (`⇧⌘Z`), Cut (`⌘X`), Copy (`⌘C`), Paste (`⌘V`), and Select All (`⌘A`) using `Actions.maybeInvoke(FocusManager.instance.primaryFocus!.context!, ...)` (see `references/PlatformMenuBarParity.dart`), plus Find (`⌘F`) / Command Palette (`⌘K`).
   - **View:** All primary view modes (`⌘1`–`⌘N`), Show/Hide secondary filters, Toggle Sidebar (`⌃⌘S`), Toggle Inspector (`⌥⌘I`), Full Screen (`PlatformProvidedMenuItemType.toggleFullScreen`).
2. **Never rebuild `*App.router` on every state change to update the Menu Bar:**
   - Putting `ListenableBuilder(listenable: appState, builder: (_, __) => PlatformMenuBar(..., child: MacosApp.router(...)))` triggers full-app rebuild storms (`FLPF-RBLD-01`).
   - Instead, maintain a tiny immutable `_MenuBarSnapshot` in a `ValueNotifier` that only updates when menu-relevant booleans/view-modes change, and pass a **cached `child` widget** (`MacosApp.router(...)`) into `ValueListenableBuilder` so Flutter reuses the exact app subtree!
3. **Disable rather than hide unavailable items:** When no project is loaded, keep `New Issue…` or `Refresh` visible in `File` with `onSelected: null` rather than conditionally omitting it, so users always know where commands live.

---

## 3. Window Ergonomics, Split Views & `MainMenu.xib`

- **Clean `macos/Runner/Base.lproj/MainMenu.xib`:**
  - Rename template `Preferences…` → `Settings…` (macOS 13+ HIG terminology).
  - Replace template `APP_NAME` placeholders with the actual product name.
  - Set `<size key="minSize" width="680" height="480"/>` (keep `minWidth <= 800pt` so macOS native half-screen Window Tiling works on 13–16" displays!).
- **`macos_ui` Sidebar & Inspector Safety:**
  - Never dynamically set `MacosWindow.sidebar` or `endSidebar` to `null` — it crashes the internal layout builder. Keep the `Sidebar` widget in the tree and toggle visibility via `MacosWindowScope.of(context).toggleSidebar()` / `toggleEndSidebar()` (resolved cleanly via an exported `shellNavigatorKey` when invoked from `PlatformMenuBar`).
  - Place interactive segmented controls in `ToolBar.actions` via `CustomToolbarItem`, never inside `ToolBar.title` (which has strict width constraints and overflows easily).
- **Avoid Modal-Only Dead Ends:** Support `Esc` to dismiss modals/palettes, trap focus cleanly inside dialogs (`FocusScope` / `ModalFocusTrap`), and restore focus on close.

---

## 4. Keyboard-First, Precision Pointer & Context Menus

- **Full Keyboard Access (`Tab` / `Shift-Tab` / `Space` / `Enter`):**
  - Replace bare `GestureDetector(onTap: ...)` on desktop cards, chips, disclosure rows, and segments with `FocusableActionDetector` + `ActivateIntent` (or native buttons/`InkWell`).
  - Always paint an explicit focus ring when `onShowFocusHighlight` is true.
- **Hover & Cursor Hygiene:**
  - Use `MouseRegion(cursor: SystemMouseCursors.click)` or `FocusableActionDetector(mouseCursor: ...)` on clickable non-button controls.
  - Never gate critical actions exclusively behind hover with no keyboard or context-menu equivalent.
- **Right-Click Context Menus:**
  - Expose high-frequency row/card actions (Open, Edit, Copy ID, Change Status, Delete) via secondary click (`onSecondaryTapDown` + `showMenu` / `MacosPulldownMenu`) while keeping destructive actions visually separated at the bottom.
- **Zero Dead Chrome:** Never ship placeholder buttons with `onPressed: () { // TODO ... }` (`FLUI-DESK-03`).

---

## Authoring Workflow

1. Configure `MainMenu.xib` (`Settings…`, app name, `minSize <= 800pt`) and check `references/DesktopFocusAndXib.md`.
2. Wire `PlatformMenuBar` using the zero-rebuild-storm `ValueListenableBuilder` + cached `child` pattern from `references/PlatformMenuBarParity.dart`.
3. Ensure every custom interactive control supports `Tab` focus + `ActivateIntent` + `Semantics` (`../flutter-foundations/references/AccessibilityAndMotion.dart`).
4. Run [`flutter-ui-reviewer`](../flutter-ui-reviewer/SKILL.md) (`audit_flutter_ui.py`) and `flutter-jank-assessor` (`audit_flutter_perf.py`) to confirm zero `FLUI-DESK-*`, `FLUI-INP-01`, and `FLPF-RBLD-01` regressions.
