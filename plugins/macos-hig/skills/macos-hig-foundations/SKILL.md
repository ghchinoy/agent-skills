---
name: macos-hig-foundations
description: "Visual and accessibility foundations for macOS applications following Apple's Human Interface Guidelines (macOS 26+ Liquid Glass, materials, semantic colors, Dark Mode, SF Pro/Mono typography, SF Symbols, Icon Composer app icons, VoiceOver, Full Keyboard Access, and accessibility display/motion adaptations)."
license: Apache-2.0
metadata:
  author: ghchinoy
  version: "2.1.0"
---

# macOS HIG: Visual & Accessibility Foundations

Design and implement native macOS visual hierarchy, Liquid Glass materials, typography, iconography, and assistive-technology adaptations aligned with Apple's current macOS Human Interface Guidelines (macOS 26 Tahoe / macOS 27+).

## Bundled References

- `references/LiquidGlassAndMaterials.swift` — SwiftUI examples for the two-layer Liquid Glass model (`GlassEffectContainer`, `.glassEffect()`, `.buttonStyle(.glass)`, `.backgroundExtensionEffect()`, `.scrollEdgeEffectStyle(_:for:)`, and Reduce Transparency fallbacks).
- `references/AccessibilityAndFocus.swift` — SwiftUI examples for VoiceOver labels, Full Keyboard Access (`@FocusState`, `.focusable()`, `.focusSection()`), Reduce Motion (`accessibilityReduceMotion`), Increase Contrast, and semantic color/typography usage.

---

## 1. Liquid Glass & Two-Layer Material Architecture

Apple's unified design language separates every macOS interface into two distinct layers:

1. **Navigation & Control Layer (Liquid Glass):** Floating chrome and interactive controls — sidebars, toolbars, tab bars, popovers, HUDs, and floating action groups — that dynamically reflect and refract scrolling content beneath them.
2. **Content Layer (Standard Materials & Solid/Vibrant Surfaces):** Documents, lists, tables, photos, charts, editors, and primary reading areas.

### Non-Negotiable Liquid Glass Rules
- **Never apply `.glassEffect()` to the content layer** (rows in a `List`, `Table`, `ScrollView`, cards inside primary content). Reserve standard materials (`.regularMaterial`, `.thinMaterial`, `NSVisualEffectView.Material`) or semantic system backgrounds for content structure.
- **Never stack glass on glass** (e.g., a `.glassEffect()` button inside a `.glassEffect()` card inside a translucent panel). Glass cannot cleanly sample other glass and degrades legibility.
- **Group sibling glass controls in `GlassEffectContainer`:** When placing multiple custom glass buttons or badges adjacent to each other (or morphing between shapes with `.glassEffectID(_:in:)`), wrap them in a `GlassEffectContainer` so the system blends and optimizes them together.
- **Exercise restraint in narrow detail panes:** Never float a custom `.glassEffect()` / `GlassEffectContainer` action bar at the bottom of a narrow detail column where labels clip (`Un…`, `Co…`) or occlude scrolling text — prefer native inline header controls or toolbar items.
- **Let native containers adopt Liquid Glass automatically:** Avoid overriding default backgrounds on `NavigationSplitView`, sidebars, and `.toolbar` with opaque colors or custom borders — overrides break automatic translucency and scroll edge effects.
- **Protect pills, badges, and macOS 26 toolbar text readouts from crushing:** Apply `.fixedSize(horizontal: true, vertical: false)` to compact status badges (e.g., `Error`, `Pinned`) and passive toolbar readouts (e.g., `Session 00:03`) so narrow columns or Liquid Glass toolbar pills never wrap single letters vertically or collapse text into a sliver.
- **Use scroll edge & extension modifiers deliberately:** Use `.backgroundExtensionEffect()` to let hero/canvas backgrounds extend seamlessly under floating sidebars, and `.scrollEdgeEffectStyle(_:for:)` when scrolling content needs soft/hard transition boundaries beneath chrome.

---

## 2. Color, Dark Mode, Typography & SF Symbols

### Semantic Color & Dark Mode
- **Use semantic system colors**, never hardcoded `Color.white`, `Color.black`, or raw `Color(red:green:blue:)`/`NSColor(srgbRed:)` for structural UI:
  - Text & icons: `.primary`, `.secondary`, `.tertiary`, `Color(nsColor: .labelColor)`
  - Surfaces & separators: `Color(nsColor: .windowBackgroundColor)`, `Color(nsColor: .controlBackgroundColor)`, `Color(nsColor: .underPageBackgroundColor)`, `Color(nsColor: .separatorColor)`
  - Accent & selection: `.accentColor` / `.tint(...)` so the app respects the user's macOS System Settings Accent Color (including Graphite/Multicolor) and Highlight Color.
- **Dark Mode is layered depth, not naive inversion:** Rely on system vibrancy and elevation rather than pure `#000000` backgrounds and `#FFFFFF` text.
- **Dim custom badges when the window is inactive:** Read `@Environment(\.controlActiveState)` and mute custom colored status pills/badges toward secondary monochrome when `.inactive` so background windows visually recede alongside native macOS chrome.
- **Never communicate state with color alone:** Pair status colors with icons, badges, or text labels to honor **Differentiate Without Color** (`accessibilityDifferentiateWithoutColor`).

### Typography & SF Symbols
- **Prefer semantic text styles** (`.largeTitle`, `.title`, `.title2`, `.headline`, `.body`, `.callout`, `.subheadline`, `.footnote`, `.caption`) over fixed `.font(.system(size: ...))` so text adapts cleanly to macOS text-size settings and matches SF Pro / SF Mono metrics.
- **Use SF Mono (`.monospaced()`) and `.monospacedDigit()`** for code, timestamps, progress readouts, and tabular numeric columns so values do not jitter during updates.
- **Align SF Symbols with adjacent text:** Match symbol weight and scale to surrounding labels, prefer `.hierarchical` or `.palette` rendering over raw tinted bitmaps, and use `.symbolEffect(...)` sparingly while respecting Reduce Motion.

---

## 3. Accessibility & Adaptive System Settings

Every macOS app must honor system accessibility settings declared in *System Settings > Accessibility*:

| Setting | Environment / API | Required Behavior |
| :--- | :--- | :--- |
| **VoiceOver** | `.accessibilityLabel`, `.accessibilityHint`, `.accessibilityHidden`, `AccessibilityElement` | Every icon-only button, toolbar control, and custom canvas element exposes a concise, localized label (action + object, never repeating the role word "button"). Hide purely decorative glyphs. |
| **Full Keyboard Access** | `@FocusState`, `.focusable()`, `.focusSection()`, `.focusEffectDisabled(false)` | Every interactive control is reachable via `Tab` / `Shift-Tab` and activated via `Space` / `Return` with a visible system focus ring. Never suppress focus rings globally. |
| **Reduce Transparency** | `@Environment(\.accessibilityReduceTransparency)` | Replace custom translucent overlays or glass styling with high-contrast opaque semantic surfaces (`Color(nsColor: .windowBackgroundColor)` / `.controlBackgroundColor`). |
| **Reduce Motion** | `@Environment(\.accessibilityReduceMotion)` | Replace spring zooms, slides, parallax, and continuous symbol animations with cross-fades or immediate state switches. |
| **Increase Contrast** | `@Environment(\.colorSchemeContrast)` (`.increased`) | Add explicit hairline borders (`.separatorColor`) and deepen contrast on custom cards, badges, and status chips. |
| **Differentiate Without Color** | `@Environment(\.accessibilityDifferentiateWithoutColor)` | Supplement color-coded states (green/yellow/red) with distinct SF Symbols or text badges. |

---

## 4. App Icons & Icon Composer

- **Adopt Icon Composer (`.icon`)** for macOS 26+ multi-layered icons so the system renders consistent Liquid Glass depth, specular highlights, and dynamic appearance modes (**Default**, **Dark**, **Clear**, and **Tinted**) from a single layered source.
- **Respect the macOS rounded-rectangle (squircle) grid:** Avoid arbitrary non-standard silhouettes that break Dock visual alignment.
- **Retain backward compatibility** if supporting macOS < 26 by validating that compiled `.app` bundles contain valid `CFBundleIconName` / `Assets.car` or `.icns` fallbacks.

---

## Instructions

When designing, authoring, or refactoring macOS UI foundations:
1. Classify every view into **Control/Navigation Layer** vs. **Content Layer** before choosing any material; reject Liquid Glass in content containers and nested glass-on-glass.
2. Replace hardcoded RGB/hex colors and fixed font sizes with semantic system colors and dynamic text styles unless an explicit brand or canvas exception applies (e.g., color picker, document canvas).
3. Consult `references/LiquidGlassAndMaterials.swift` when adding custom floating controls, glass morphing, or sidebar background extensions.
4. Consult `references/AccessibilityAndFocus.swift` to wire VoiceOver labels, Full Keyboard Access focus rings, Reduce Motion, and Reduce Transparency fallbacks.
5. Hand off to `macos-hig-reviewer` after implementation to run static, bundle, and live accessibility verification.
