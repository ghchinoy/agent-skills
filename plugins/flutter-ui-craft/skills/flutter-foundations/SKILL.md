---
name: flutter-foundations
description: "Visual, theming, adaptive layout, and accessibility foundations for Flutter applications grounded in the 3-layer Flutter design canon (Material Design 3 Adaptive, docs.flutter.dev accessibility/adaptive guidelines, and platform-native HIGs). Covers ColorScheme/ThemeExtension/CupertinoDynamicColor WCAG AA contrast, dynamic typography and tabular numerals, Semantics without duplicate labels, Reduce Motion, High Contrast, and Full Keyboard Access. Complements official flutter/agent-plugins."
license: Apache-2.0
metadata:
  author: ghchinoy
  version: "1.0.0"
---

# Flutter UI Craft: Visual & Accessibility Foundations

Design and implement accessible, theme-resilient Flutter visual foundations — semantic color tokens, WCAG 2.1 AA light/dark contrast, adaptive window-size layouts, typography, screen-reader semantics, Reduce Motion, High Contrast, and keyboard focus.

## Official Ecosystem Alignment

- **Use alongside official `flutter/agent-plugins`** (`npx skills add flutter/agent-plugins --skill '*' --agent universal --yes`) for generic responsive scaffolding (`AdaptiveScaffold`), `GoRouter`, `BLoC`, and `flutter-fix-layout-issues`, plus **`dart-lang/skills`** for Dart idioms.
- **Verify live with `dart mcp-server`** (`analyze_files`, `widget_inspector` / `get_widget_tree`, `run_tests`) and **Developer Knowledge MCP** (`docs.flutter.dev`, `dart.dev`).
- **Audit after authoring** with sibling [`flutter-ui-reviewer`](../flutter-ui-reviewer/SKILL.md) (and [`flutter-desktop-hig`](../flutter-desktop-hig/SKILL.md) for desktop targets).

## Bundled References

- [`references/AdaptiveThemeAndContrast.dart`](references/AdaptiveThemeAndContrast.dart) — Material 3 `ThemeExtension` + `CupertinoDynamicColor.withBrightness` WCAG AA light/dark badge & code-block tokens, M3 window size classes via `LayoutBuilder`, and tabular numeral typography.
- [`references/AccessibilityAndMotion.dart`](references/AccessibilityAndMotion.dart) — `adaptiveDuration` (`MediaQuery.disableAnimationsOf`), `isHighContrast` (`MediaQuery.highContrastOf`), non-duplicated `Semantics(excludeSemantics: true)` + `Tooltip`/`MacosTooltip`, and `FocusableActionDetector` with visible focus ring.

---

## 1. The 3-Layer Flutter Design Canon

Choose the foundation layer that matches your product's design language — never mix conflicting chrome patterns ad hoc:

1. **Material Design 3 (`m3.material.io`) — Default Cross-Platform Canon:**
   - Enable `useMaterial3: true` with `ColorScheme.fromSeed(...)` (or explicit M3 tonal roles: `surface`, `surfaceContainerLow`/`High`, `onSurface`, `onSurfaceVariant`, `outlineVariant`).
   - Drive layout structure from **M3 Adaptive Window Size Classes** using `LayoutBuilder` (never `Platform.isIOS` / `Platform.isMacOS` alone for width decisions):
     - **Compact** (`< 600dp`): single-pane + bottom navigation bar / drawer
     - **Medium** (`600–839dp`): navigation rail + single/split pane
     - **Expanded** (`840–1199dp`): navigation rail or permanent drawer + List-Detail / Supporting Pane
     - **Large / Extra-Large** (`>= 1200dp` / `>= 1600dp`): permanent sidebar + main canvas + optional inspector pane
2. **Official Flutter Engineering & UX Canon (`docs.flutter.dev`):**
   - **Adaptive Input:** Adapt to pointer hover, right-click context menus, keyboard shortcuts, and touch target sizing (`>= 44–48dp` touch, `>= 16–24pt` precision desktop).
   - **Accessibility First:** Every control exposes name, role, state, and focusability to `Semantics` and passes `meetsGuideline(textContrastGuideline)` + `meetsGuideline(labeledTapTargetGuideline)`.
3. **Platform-Native Design Languages (for native desktop/OS fidelity):**
   - **macOS / iOS:** Apple HIG → `Cupertino` / `macos_ui` + `PlatformMenuBar` (see [`flutter-desktop-hig`](../flutter-desktop-hig/SKILL.md) and `macos-hig-foundations`).
   - **Windows:** Microsoft Fluent 2 (`fluent2.microsoft.design`) → `fluent_ui`.
   - **Linux / GNOME:** GNOME HIG (`developer.gnome.org/hig`) → `yaru` / `adwaita`.

---

## 2. Semantic Color, Dark Mode & Contrast

- **Zero unadapted hardcoded literals in UI widgets:** Avoid raw `Color(0xFF...)`, `Colors.white`, or `Colors.black` directly in screens/widgets. Route through:
  - Material apps: `Theme.of(context).colorScheme` and typed `ThemeExtension<T>` tokens.
  - Cupertino / `macos_ui` apps: `CupertinoDynamicColor.withBrightness(color: light, darkColor: dark)` resolved with `CupertinoDynamicColor.resolve(token, context)`.
- **Explicit Light & Dark Surfaces for Custom Blocks:** Do not assume system alternating-background colors resolve with sufficient contrast under custom themes (e.g., error cards, code blocks, syntax panels, tinted chips). Define explicit Light and Dark pairs verified to **WCAG 2.1 AA (`>= 4.5:1` regular text, `>= 3.0:1` large >= 18pt or bold >= 14pt)** using `../flutter-ui-reviewer/scripts/check_contrast.py` (supports Flutter `0xAARRGGBB` + `--backdrop` alpha compositing!).
- **Tinted Badges & Chips:** A translucent tinted pill (`color.withValues(alpha: 0.15)`) over a white or dark window shifts effective background luminance. Choose deeper saturated foregrounds in Light Mode and brighter pastel foregrounds in Dark Mode — never reuse the exact same mid-tone hex for both modes.
- **Never communicate state by color alone:** Pair status colors (error/warning/success/blocked) with distinct icons or text labels.

---

## 3. Typography & Iconography

- **Use Theme Text Styles, Not Hardcoded Sizes:** Read `Theme.of(context).textTheme` (`titleMedium`, `bodyMedium`, `labelSmall`) or `MacosTheme.of(context).typography` (`headline`, `body`, `footnote`, `caption1`) so Dynamic Type / OS text scaling works automatically.
- **Respect Text Scaling Without Overflow:** Avoid fixed-height `SizedBox(height: 20)` around `Text`; use `ConstrainedBox(minHeight: ...)` and `Flexible`/`Expanded` with `overflow: TextOverflow.ellipsis` where truncation is intentional.
- **Tabular Numerals for Live Metrics & Timestamps:** Apply `fontFeatures: const [FontFeature.tabularFigures()]` on counters, timers, progress percentages, and table columns so numbers do not jitter horizontally on updates.
- **Monospace for Code, IDs, and CLI Output:** Use a monospace font family (`SF Mono` / `JetBrains Mono` / `monospace`) for issue IDs, commit hashes, JSON, and logs.

---

## 4. Accessibility & OS Preference Adaptations

| OS Accessibility Setting | Flutter API | Required Implementation |
| :--- | :--- | :--- |
| **Screen Reader (VoiceOver / TalkBack / NVDA)** | `Semantics(button: true, label: ..., excludeSemantics: true)` | Every icon-only control exposes a concise action+object label (never say "button" inside `label`). Add `excludeSemantics: true` when wrapping `Tooltip`/`MacosTooltip` to prevent duplicate semantics nodes with identical labels! |
| **Keyboard Navigation / Full Keyboard Access** | `FocusableActionDetector`, `FocusTraversalGroup`, `ActivateIntent` | Custom `GestureDetector` controls must participate in `Tab` / `Shift-Tab` traversal, activate via `Space`/`Enter`, and paint an explicit focus ring when focused. |
| **Reduce Motion** | `MediaQuery.disableAnimationsOf(context)` | Return `Duration.zero` (or cross-fade without slide/scale/bounce) for `AnimatedContainer`, `AnimatedRotation`, `AnimatedSwitcher`, and disclosure transitions. |
| **High Contrast** | `MediaQuery.highContrastOf(context)` | Increase border opacity (`0.3` → `0.85+`), add hairline borders on cards/chips/selected segments, and ensure foregrounds exceed `>= 7.0:1` where practical. |
| **Decorative Icons** | `ExcludeSemantics` | Wrap purely decorative dividers, bullets, or redundant icons next to text labels so screen readers don't announce noise. |

---

## Authoring Checklist

1. Select the design layer (Material 3 Adaptive vs native `macos_ui`/`fluent_ui`/`yaru`) and centralize colors in `ColorScheme`/`ThemeExtension` or `CupertinoDynamicColor`.
2. Verify all custom badge/code/alert pairs in both Light and Dark modes (`>= 4.5:1`) with `../flutter-ui-reviewer/scripts/check_contrast.py`.
3. Add a shared `accessibility_utils.dart` (`adaptiveDuration`, `isHighContrast`) and wire it into every animated or bordered custom widget (see `references/AccessibilityAndMotion.dart`).
4. Hand off to [`flutter-ui-reviewer`](../flutter-ui-reviewer/SKILL.md) to run `audit_flutter_ui.py`, `dart analyze`, and the headless `ui_oracle_test.dart` (`meetsGuideline`).
