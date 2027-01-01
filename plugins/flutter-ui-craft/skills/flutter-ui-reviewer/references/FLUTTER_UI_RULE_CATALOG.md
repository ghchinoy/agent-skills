# Flutter UI Craft & Accessibility Rule Catalog (`FLUI-*`)

Complete reference for rules enforced by `scripts/audit_flutter_ui.py` and verified by `scripts/check_contrast.py`, `dart analyze`, `dart mcp-server`, and `assets/ui_oracle_test.dart`.

---

## Accessibility (`FLUI-A11Y-*`)

### `FLUI-A11Y-01` — Unlabeled Icon-Only `GestureDetector` / `InkWell` (**FAIL**)
- **What it detects:** An interactive `GestureDetector` or `InkWell` (`onTap:` / `onDoubleTap:` / `onLongPress:`) wrapping an icon-only child (`Icon`, `MacosIcon`, `CupertinoIcon`) without an enclosing or inner `Semantics(label: ...)`, `Tooltip`, `MacosTooltip`, or `semanticLabel:`.
- **Why it matters:** Screen readers (VoiceOver, TalkBack, NVDA) announce unlabeled icon tap targets as silent or generic "button", failing WCAG 2.1 AA 4.1.2 (Name, Role, Value) and `labeledTapTargetGuideline`.
- **Fix:**
  ```dart
  Semantics(
    button: true,
    label: 'Remove label',
    excludeSemantics: true,
    child: MacosTooltip(
      message: 'Remove label',
      child: FocusableActionDetector(
        actions: {ActivateIntent: CallbackAction<ActivateIntent>(onInvoke: (_) => onRemove())},
        child: GestureDetector(onTap: onRemove, child: const MacosIcon(CupertinoIcons.xmark, size: 12)),
      ),
    ),
  )
  ```
- **Guardrail:** Note `excludeSemantics: true` on the outer `Semantics` when wrapping `Tooltip`/`MacosTooltip` so VoiceOver does not emit duplicate semantics nodes with the same label.

### `FLUI-A11Y-02` — Unlabeled or Undersized `IconButton` / `MacosIconButton` (**FAIL**)
- **What it detects:**
  1. `IconButton` or `MacosIconButton` lacking `tooltip:` and not locally wrapped in `Tooltip` / `MacosTooltip` / `Semantics(label: ...)`.
  2. Explicit hit-target constraints `< 16pt` (`minWidth`/`maxWidth`/`minHeight`/`maxHeight` in `BoxConstraints`, or tiny `SizedBox` wrapping the button).
- **Why it matters:** Icon buttons without labels fail screen readers; desktop hit targets below `16pt` (and mobile below `44–48dp`) fail pointer/touch ergonomics.
- **Fix:** Provide `tooltip: 'Refresh projects'` on `IconButton` or wrap `MacosIconButton` in `Semantics(button: true, label: ..., excludeSemantics: true, child: MacosTooltip(message: ..., child: ...))` with `boxConstraints: const BoxConstraints(minWidth: 24, minHeight: 24)`.

### `FLUI-A11Y-03` — Missing Reduce Motion & High Contrast Adaptation (**WARN**)
- **What it detects:** Project defines custom animations (`AnimatedContainer`, `AnimatedOpacity`, `AnimatedCrossFade`, `AnimatedSwitcher`, `AnimationController`, etc.) across `lib/` without any reference to `MediaQuery.disableAnimationsOf` (or `disableAnimations`) or `MediaQuery.highContrastOf` (or `highContrast`).
- **Why it matters:** Respecting OS accessibility preferences (`Reduce Motion`, `Increase Contrast`) is required by Apple HIG, Material 3 Accessibility, and WCAG 2.3.3.
- **Fix:** Introduce a shared helper:
  ```dart
  Duration adaptiveDuration(BuildContext context, Duration normal) =>
      MediaQuery.disableAnimationsOf(context) ? Duration.zero : normal;
  ```

---

## Color & Contrast (`FLUI-CLR-*`)

### `FLUI-CLR-01` — Unadapted Hardcoded Color Literals in UI Widgets (**WARN**)
- **What it detects:** Raw `Color(0x...)` or `Colors.white` / `Colors.black` literals in widget/screen files (`lib/widgets/`, `lib/screens/`, `lib/views/`, `lib/pages/`) outside dedicated theme/token/palette files and outside `CupertinoDynamicColor.withBrightness(...)` or `Brightness.dark` branching.
- **Why it matters:** Raw hex colors break Dark Mode legibility and drift from Material 3 `ColorScheme` / `ThemeExtension` or Apple dynamic semantic colors.
- **Fix:** Route colors through `Theme.of(context).colorScheme`, a `ThemeExtension`, or `CupertinoDynamicColor.withBrightness(color: lightColor, darkColor: darkColor)`.

### `FLUI-CLR-02` — Deterministic WCAG AA Contrast Failure (**FAIL**)
- **What it detects:** Statically paired opaque `Color(0xFF...)` background + foreground `TextStyle(color: Color(0xFF...))` literals within the same `Container` / `DecoratedBox` / `Chip` whose exact sRGB relative-luminance contrast ratio is `< 4.5:1` (or `< 3.0:1` when `fontSize >= 18`).
- **Why it matters:** Low-contrast badges, code blocks, and alerts fail WCAG 2.1 AA 1.4.3 and Apple HIG Dark/Light contrast tables.
- **Fix:** Run `scripts/check_contrast.py --fg ... --bg ... --backdrop ...` to tune both light and dark pairs to `>= 4.5:1` (and verify dynamically in `assets/ui_oracle_test.dart`).

---

## Desktop HIG & Ergonomics (`FLUI-DESK-*`)

### `FLUI-DESK-01` — Missing or Incomplete macOS `PlatformMenuBar` (**FAIL**)
- **What it detects:** In a Flutter project with a `macos/` target:
  1. Missing `PlatformMenuBar` anywhere in `lib/` (app relies only on Flutter's bare default XIB menu).
  2. `PlatformMenuBar` present, but missing a `File` menu (`PlatformMenu(label: 'File', ...)`).
  3. `PlatformMenuItem` with `onSelected: null` inside an `Edit` menu (permanently greyed-out dead Undo/Cut/Copy/Paste items).
- **Why it matters:** Apple macOS HIG requires full Menu Bar parity with toolbar actions and working standard `Edit` intents (`UndoTextIntent`, `CopySelectionTextIntent`, `PasteTextIntent`, `SelectAllTextIntent`).
- **Fix:** Define `PlatformMenuBar` at the root with `App`, `File`, `Edit` (dispatched via `Actions.maybeInvoke` / `PlatformProvidedMenuItem`), and `View` menus. Scope updates with a lightweight `ValueNotifier` so `MacosApp`/`MaterialApp` does not rebuild on unrelated state ticks.

### `FLUI-DESK-02` — Default Template Artifacts in `macos/Runner/Base.lproj/MainMenu.xib` (**WARN**)
- **What it detects:** Unedited Flutter template strings in `MainMenu.xib` (`Preferences…` / `Preferences...` instead of macOS `Settings…`, literal `APP_NAME` placeholder, or missing `<size key="minSize" .../>` on the primary `<window>`).
- **Why it matters:** Apple renamed `Preferences…` to `Settings…` in macOS 13 Ventura; missing `minSize` lets users collapse desktop windows into unreadable slivers.
- **Fix:** Update `MainMenu.xib` title to `Settings…`, replace `APP_NAME`, and set an appropriate `minSize` (typically `<= 800pt` width so macOS Window Tiling still works on 13–16" laptops).

### `FLUI-DESK-03` — Exposed No-Op / `TODO` Interactive Control (**WARN**)
- **What it detects:** Visible UI callback (`onPressed:`, `onTap:`, `onSelected:`) whose body is empty or contains only a `// TODO` comment or `debugPrint`/`print`.
- **Why it matters:** Dead buttons erode user trust and fail basic HIG/M3 usability expectations.
- **Fix:** Either implement the action, gate it behind a disabled state with an explanatory tooltip, or remove the control until the feature ships.

---

## Input & Focus (`FLUI-INP-*`)

### `FLUI-INP-01` — Non-Focusable Desktop `GestureDetector` (**WARN**)
- **What it detects:** Interactive `GestureDetector(onTap: ...)` inside a desktop-enabled Flutter app (`macos/`, `windows/`, or `linux/` present) with no `FocusableActionDetector`, `Focus(`, or `Actions(` in its surrounding widget build context.
- **Why it matters:** `GestureDetector` does not participate in Flutter's `FocusTraversalGroup`, breaking `Tab` / `Space` / `Enter` keyboard navigation and macOS Full Keyboard Access.
- **Fix:** Wrap custom interactive controls with `FocusableActionDetector` binding `ActivateIntent` (and render a visible focus ring when focused), or prefer standard `InkWell` / `TextButton` / `MacosIconButton`.

---

## Bundle Integrity (`FLUI-BND-*`)

### `FLUI-BND-01` — Invalid macOS `.app` Bundle Metadata (**FAIL**, when `--bundle` passed)
- **What it detects:** Missing or unparseable `Contents/Info.plist`, or missing required keys (`CFBundleIdentifier`, `CFBundleName`, `CFBundleExecutable`, `CFBundleShortVersionString`).
- **Fix:** Verify `macos/Runner/Info.plist` and `AppInfo.xcconfig`, then rebuild with `flutter build macos --release`. For deeper macOS bundle/icon/signing/localization checks, pair with `macos-hig-reviewer`.
