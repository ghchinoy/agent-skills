# Desktop Focus, `MainMenu.xib`, and Cross-OS Ergonomics Reference

## 1. macOS `MainMenu.xib` Hygiene Checklist (`FLUI-DESK-02`)

Flutter's default `macos/Runner/Base.lproj/MainMenu.xib` ships with outdated macOS pre-Ventura template values. Verify these three items in every macOS Flutter repo:

1. **Settings Terminology (macOS 13+):**
   - Replace `title="Preferences…"` / `title="Preferences..."` with `title="Settings…"`.
2. **No Template Placeholders:**
   - Replace literal `APP_NAME` strings in `<menuItem title="About APP_NAME">`, `<menuItem title="Hide APP_NAME">`, `<menuItem title="Quit APP_NAME">`, and `<window title="APP_NAME">` with your actual product name.
3. **Window Minimum Size & Tiling Compatibility:**
   - Declare `<size key="minSize" width="680" height="480"/>` inside the main `<window>` element so users cannot collapse the app into an unreadable sliver.
   - Keep `minSize.width <= 800` so macOS native half-screen **Window Tiling** works smoothly on 13–16" MacBook displays (1440–1728pt wide).

```xml
<window title="MyApp" allowsToolTipsWhenApplicationIsInactive="NO" ...>
    <windowStyleMask key="styleMask" titled="YES" closable="YES" miniaturizable="YES" resizable="YES"/>
    <rect key="contentRect" x="335" y="390" width="1200" height="800"/>
    <value key="minSize" type="size" width="680" height="480"/>
</window>
```

---

## 2. `macos_ui` Layout & Chrome Pitfalls

| Pitfall | Symptom | Idiomatic Fix |
| :--- | :--- | :--- |
| Setting `MacosWindow.endSidebar` or `sidebar` to `null` dynamically | Internal `LayoutBuilder` crash when toggling inspector | Keep `Sidebar(...)` permanently in the widget tree and toggle open/closed via `MacosWindowScope.of(context).toggleEndSidebar()` / `toggleSidebar()`. Use `ValueKey` on `Sidebar` when forcing a rebuild for a new selection. |
| Putting segmented controls or wide badges in `ToolBar.title` | `RenderFlex` overflow on narrow window widths | Put interactive controls inside `ToolBar.actions` using `CustomToolbarItem(inToolbarBuilder: ...)`. Keep `ToolBar.title` to concise text with `TextOverflow.ellipsis`. |
| Wrapping `MacosTooltip` inside `Semantics(label: ...)` without `excludeSemantics: true` | Duplicate VoiceOver announcements & `Found 2 widgets with a semantics label named "..."` test failures | Always set `excludeSemantics: true` on the outer `Semantics` node when it wraps `MacosTooltip` or `Tooltip`. |
| Relying on `MacosColors.alternatingContentBackgroundColor` for code blocks or error boxes | Low contrast in Dark/Light custom themes | Define explicit `CupertinoDynamicColor.withBrightness` light/dark pairs checked with `check_contrast.py` (`>= 4.5:1`). |

---

## 3. Windows (Fluent 2) & Linux (GNOME HIG) Quick Parity Matrix

| Feature | macOS (`macos_ui`) | Windows (`fluent_ui`) | Linux / GNOME (`yaru`) |
| :--- | :--- | :--- | :--- |
| Primary modifier | `meta: true` (`⌘`) | `control: true` (`Ctrl`) | `control: true` (`Ctrl`) |
| Settings shortcut | `⌘,` (`Settings…`) | `Ctrl+,` (`Settings`) | `Ctrl+,` (`Preferences` / `Settings`) |
| Primary navigation | Top `PlatformMenuBar` + `Sidebar` | `NavigationView` (pane left/top) | `YaruMasterDetailPage` / header bar |
| Focus ring | Accent hairline border (`1.5pt`) | Fluent 2px outer + 1px inner focus stroke | Adwaita/Yaru focus outline (`2px` accent) |
| Context menu | `onSecondaryTapDown` + `MacosPulldownMenu` / `showMenu` | `FlyoutController` + `MenuFlyout` | `onSecondaryTapDown` + `showMenu` |
| Minimum pointer target | `>= 16–24pt` (desktop precision) | `>= 32dp` (Fluent compact) | `>= 24–34dp` (GNOME header/list controls) |

---

## 4. Desktop Keyboard Focus & Dialog Rules

1. **Modals & Command Palettes:** Wrap modal content in `FocusScope(autofocus: true, ...)` and bind `LogicalKeyboardKey.escape` via `CallbackShortcuts` to close cleanly.
2. **List / Grid Keyboard Navigation:** Support `ArrowUp` / `ArrowDown` (or `j`/`k` in power-user lists) and `Enter` to inspect/open the selected row.
3. **Never Trap Focus Invisibly:** Every custom `GestureDetector` that triggers an action must either be wrapped in `FocusableActionDetector` (rendering a visible focus border) or replaced with a standard focusable button widget.
