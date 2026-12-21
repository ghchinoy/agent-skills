# macOS Layout & App Anatomy Patterns

Reference guide for choosing idiomatic macOS scenes, window chrome, navigation structures, and presentation containers.

## 1. Scene Selection Matrix

| App / Surface Type | Use This Scene | Notes |
| :--- | :--- | :--- |
| Multi-window workspace or browser | `WindowGroup` | Supports `⌘N` new window, window tabs, tiling, and full-screen out of the box. |
| File-backed editor (`.json`, `.md`, custom UTI) | `DocumentGroup` | Automatically wires Open/Save/Revert/Autosave/Versions/Proxy icon in the titlebar. |
| Single-instance secondary window (Log, Palette, Library) | `Window("Title", id:)` | Opening it focuses the existing window instead of creating duplicates. |
| Floating tool palette above active documents | `UtilityWindow("Title", id:)` | Uses utility panel chrome and floats cleanly without stealing document focus. |
| App configuration / preferences | `Settings { ... }` | Automatically creates `[App Name] > Settings...` (`⌘,`). Never reimplement as a sheet. |
| Lightweight background status/utility | `MenuBarExtra` | Keep concise; offer an "Open Main Window" action or `SettingsLink` when paired with a workspace app. |

## 2. Anti-iOS-Hallucination Checklist

AI coding agents frequently import iOS idioms into macOS targets. Always replace them:

| iOS Habit (Avoid on macOS) | Native macOS Replacement |
| :--- | :--- |
| `NavigationView` (deprecated) | `NavigationSplitView` (multi-column) or `NavigationStack` (linear drill-down inside a detail pane) |
| Bottom tab bar (`TabView` at bottom) | Leading sidebar (`NavigationSplitView`) or segmented control in the toolbar / top of view |
| `.tabViewStyle(.page)` | Tabbed detail sections, split view, or horizontal scroll gallery with arrow/trackpad controls |
| `.navigationBarTitleDisplayMode(...)` / `.navigationBarItems(...)` | `.navigationTitle(...)` + `.toolbar { ToolbarItem(...) }` |
| Custom gear button opening `.sheet { SettingsView() }` | `Settings { ... }` scene + `SettingsLink` (and `⌘,` shortcut) |
| Fixed full-screen modal takeover for properties | Trailing `.inspector(isPresented:)` or `.popover(isPresented:)` |
| Hardcoded `.frame(width: 400, height: 600)` on main `WindowGroup` | `.frame(minWidth: ..., minHeight: ...)` + `.defaultSize(width:height:)` + `.windowResizability(.contentMinSize)` |

## 3. Sidebar vs. Inspector vs. Popover vs. Sheet

- **Leading Sidebar (`NavigationSplitView`)**: Persistent top-level navigation (accounts, folders, workspaces). Always collapsible via toolbar + `SidebarCommands` (`⌃⌘S`).
- **Trailing Inspector (`.inspector(isPresented:)`)**: Selection-dependent attributes, formatting, and metadata. Collapsible via toolbar + `InspectorCommands` (`⌥⌘I`).
- **Popover (`.popover`)**: Transient, contextual editing anchored to a specific control (e.g., color picker, quick filter, date chooser). Dismisses on click-outside or `Esc`.
- **Sheet (`.sheet`)**: Focused, task-scoped flow tied to a single window (e.g., export options, destructive confirmation) where editing the parent document underneath would be unsafe or confusing. Always provide a clear Cancel (`Esc`) and default action (`Return`).

## 4. Toolbar & Titlebar Guidelines

1. **Keep the window titlebar clean:** Prefer system unified toolbars; reserve `.windowStyle(.hiddenTitleBar)` only for focused media/canvas apps where a titlebar genuinely impedes content.
2. **Avoid opaque toolbar/sidebar background overrides:** Let macOS 26+ Liquid Glass and scroll edge effects manage translucency and separation automatically.
3. **Toolbar-to-Menu-Bar parity:** Users can customize or hide any toolbar (`View > Hide Toolbar`). Every toolbar command must also exist in the Menu Bar with the same label and shortcut.
4. **Window tiling & compact widths:** Test the window at its declared `minWidth` and in macOS half-screen tiling — toolbar items should gracefully collapse into the overflow menu rather than clipping or overlapping the title.
