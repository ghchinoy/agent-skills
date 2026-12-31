---
version: 1.0
name: 'Lustrous Design System (@ghchinoy/lustrous-lit)'
colors:
  primary: '#1D4ED8'
  on_primary: '#FFFFFF'
  primary_container: '#DBEAFE'
  on_primary_container: '#1E3A8A'
  accent: '#1D4ED8'
  accent_container: '#E0E7FF'
  tertiary: '#0D6861'
  tertiary_container: '#CCFBF1'
  background: '#F8FAFC'
  surface: '#FFFFFF'
  surface_container_low: '#F4F7FB'
  surface_container: '#F1F5F9'
  surface_container_high: '#E2E8F0'
  text: '#0F172A'
  text_muted: '#475569'
  outline: '#64748B'
  outline_variant: '#CBD5E1'
  success: '#046A4D'
  success_container: '#D1FAE5'
  warning: '#92400E'
  warning_container: '#FEF3C7'
  error: '#B91C1C'
  error_container: '#FEE2E2'
  code_background: '#0F172A'
  code_text: '#F8FAFC'
  dark_background: '#0B0F17'
  dark_surface: '#111827'
  dark_surface_bright: '#1F2937'
  dark_surface_container: '#1A2336'
  dark_surface_container_high: '#232F46'
  dark_text: '#F1F5F9'
  dark_text_muted: '#A0AFC4'
  dark_primary: '#93C5FD'
  dark_on_primary: '#0C2461'
  dark_primary_container: '#1E3A8A'
  dark_on_primary_container: '#DBEAFE'
  dark_accent: '#73B3FD'
  dark_on_accent: '#081226'
  dark_outline: '#8496AE'
  dark_outline_variant: '#334155'
  dark_success: '#34D399'
  dark_success_container: '#064E3B'
  dark_on_success_container: '#D1FAE5'
  dark_warning: '#FBBF24'
  dark_warning_container: '#78350F'
  dark_on_warning_container: '#FEF3C7'
  dark_error: '#FB8C8C'
  dark_error_container: '#7F1D1D'
  dark_on_error_container: '#FEE2E2'
typography:
  display:
    fontFamily: '"Google Sans Flex", "Google Sans Display", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
    fontWeight: 500
    fontSize: '44px'
    lineHeight: '52px'
    letterSpacing: '-0.02em'
    variationSettings: "'wdth' 100, 'wght' 500, 'ROND' 25"
  headline:
    fontFamily: '"Google Sans Flex", "Google Sans Display", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
    fontWeight: 560
    fontSize: '26px'
    lineHeight: '34px'
    letterSpacing: '-0.01em'
    variationSettings: "'wdth' 100, 'wght' 560, 'ROND' 10"
  headline_small:
    fontFamily: '"Google Sans Flex", "Google Sans Display", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
    fontWeight: 600
    fontSize: '18px'
    lineHeight: '24px'
    variationSettings: "'wdth' 98, 'wght' 600, 'ROND' 10"
  body:
    fontFamily: '"Google Sans Flex", "Google Sans Text", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
    fontWeight: 400
    fontSize: '15px'
    lineHeight: '22px'
    variationSettings: "'wdth' 98, 'wght' 400, 'ROND' 0"
  body_small:
    fontFamily: '"Google Sans Flex", "Google Sans Text", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
    fontWeight: 400
    fontSize: '13px'
    lineHeight: '18px'
    variationSettings: "'wdth' 98, 'wght' 400, 'ROND' 0"
  caption:
    fontFamily: '"Google Sans Flex", "Google Sans Text", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
    fontWeight: 450
    fontSize: '12px'
    lineHeight: '16px'
    variationSettings: "'wdth' 98, 'wght' 450, 'ROND' 0"
  overline:
    fontFamily: '"Google Sans Flex", "Google Sans Text", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
    fontWeight: 650
    fontSize: '11px'
    lineHeight: '16px'
    letterSpacing: '0.06em'
    textTransform: 'uppercase'
  code:
    fontFamily: '"Google Sans Code", "Roboto Mono", ui-monospace, SFMono-Regular, Menlo, monospace'
    fontWeight: 400
    fontSize: '14px'
    lineHeight: '20px'
spacing:
  xs: '4px'
  s: '8px'
  m: '12px'
  l: '16px'
  xl: '20px'
  2xl: '24px'
  3xl: '32px'
  4xl: '48px'
rounded:
  none: '0px'
  xs: '4px'
  s: '6px'
  m: '10px'
  l: '14px'
  xl: '20px'
  2xl: '28px'
  full: '9999px'
components:
  card:
    backgroundColor: '{colors.surface}'
    borderColor: '{colors.outline_variant}'
    borderRadius: '{rounded.xl}'
    padding: '{spacing.xl}'
  button_primary:
    backgroundColor: '{colors.primary}'
    textColor: '{colors.on_primary}'
    borderRadius: '{rounded.m}'
    minHeight: '44px'
  button_tonal:
    backgroundColor: '{colors.surface_container_high}'
    textColor: '{colors.text}'
    borderRadius: '{rounded.m}'
    minHeight: '44px'
  button_outline:
    backgroundColor: '{colors.surface}'
    borderColor: '{colors.outline}'
    textColor: '{colors.text}'
    borderRadius: '{rounded.m}'
    minHeight: '44px'
  input:
    backgroundColor: '{colors.surface}'
    borderColor: '{colors.outline}'
    borderRadius: '{rounded.m}'
    minHeight: '44px'
  pill_selected:
    borderColor: '{colors.primary}'
    borderWidth: '2px'
    borderRadius: '{rounded.full}'
  badge:
    borderRadius: '{rounded.full}'
    height: '24px'
  sidebar:
    width: '272px'
    collapsedWidth: '56px'
    backgroundColor: '{colors.surface}'
---

# Lustrous Design System (`DESIGN.md`)

Aesthetic specification and visual craft guide for **`@ghchinoy/lustrous-lit`** — an Apache-2.0 Lit 3 Web Components design system grounded in **Architectural Mineral Slate & Lustrous Sapphire**, bundled OFL-1.1 typography (`Google Sans Flex` + `Google Sans Code`), and strict WCAG 2.2 AA accessibility.

---

## Overview

Lustrous is designed for **calm, high-density technical workspaces, AI studios, control planes, and developer tools** that must feel authoritative without looking cold, cramped, or utilitarian.

### Aesthetic Ethos
- **Mineral Calm over Visual Noise:** Surfaces step gently through cool Mineral Slate tones (`#F8FAFC` canvas → `#FFFFFF` elevated cards → `#F1F5F9` inset wells in light mode; `#0B0F17` obsidian canvas → `#111827` primary surfaces → `#1A2336` raised containers in dark mode). Color is reserved for meaning, active selection, and primary action—never decorative clutter.
- **Tactile Precision:** Rounded-architectural geometry (`10px` controls, `14px–20px` cards, `9999px` pill selectors and status badges) softens technical density while crisp `1px` hairlines and signature **`2px` Sapphire selection borders** keep hierarchy unmistakably legible.
- **Dual-Theme First-Class Parity:** Light and dark themes are calibrated independently for WCAG 2.2 AA contrast (`≥ 4.5:1` text, `≥ 3:1` UI boundaries and non-text selection states), supporting nested theme islands (`data-theme="dark"` inside light pages) and Windows High Contrast (`forced-colors: active`) out of the box.
- **Single Source of Truth:** Every visual value in this document maps 1:1 to a `--lustrous-*` CSS custom property emitted by `src/theme/tokens.ts` inside `@layer lustrous`.

---

## Colors

All color roles pair explicit background and foreground (`on-*`) tokens so contrast never drifts across themes.

### Light Palette — Architectural Mineral Slate & Sapphire (`data-theme="light"`)

| Role | Token (`--lustrous-color-*`) | Hex / Value | Usage |
| :--- | :--- | :--- | :--- |
| **Canvas Background** | `background` | `#F8FAFC` | Application canvas behind cards and panes |
| **Primary Surface** | `surface` / `surface-bright` | `#FFFFFF` | Cards, sidebar, inputs, dialogs, inspectors |
| **Inset & Tonal Wells** | `surface-container-low` / `surface-container` | `#F4F7FB` / `#F1F5F9` | Prompt tiles, metric wells, segmented tracks, table headers |
| **Raised Tonal Control** | `surface-container-high` | `#E2E8F0` | Tonal buttons, hover wells, secondary fills |
| **Primary Ink** | `on-surface` | `#0F172A` | Headings, body text, high-emphasis labels |
| **Muted / Supporting Ink** | `on-surface-variant` (`--lustrous-text-muted`) | `#475569` | Descriptions, metadata, timestamps, supporting text |
| **Control & Hairline Borders** | `outline` / `outline-variant` | `#64748B` / `#CBD5E1` | Input/outline-button borders (`outline`) vs card/pane dividers (`outline-variant`) |
| **Primary / Accent Sapphire** | `primary` / `accent` | `#1D4ED8` | Primary CTAs, active 2px selection rings, links, focus indicators |
| **Sapphire Container** | `primary-container` / `surface-accent` | `#DBEAFE` | Promo/info banners, active pill tint, subtle brand wash (`on`: `#1E3A8A`) |
| **Mineral Teal Tertiary** | `tertiary` / `tertiary-container` | `#0D6861` / `#CCFBF1` | Secondary accents, companion highlights (`on`: `#134E4A`) |
| **Positive / Healthy** | `positive` / `positive-container` | `#046A4D` / `#D1FAE5` | Healthy SLOs, verified gates, positive deltas (`on`: `#065F46`) |
| **Warning / Degraded** | `warning` / `warning-container` | `#92400E` / `#FEF3C7` | Elevated latency, caution callouts, budget alerts (`on`: `#92400E`) |
| **Error / Critical** | `error` / `error-container` | `#B91C1C` / `#FEE2E2` | Validation errors, destructive confirmations (`on`: `#991B1B`) |
| **Code Surface** | `code-background` / `code-primary-text` | `#0F172A` / `#F8FAFC` | Always-dark code blocks and topology diagrams |

### Dark Palette — Obsidian Mineral Slate & Ice Sapphire (`data-theme="dark"`)

| Role | Token (`--lustrous-color-*`) | Hex / Value | Usage |
| :--- | :--- | :--- | :--- |
| **Obsidian Canvas** | `background` | `#0B0F17` | Deep slate-ink app background (never pure `#000000`) |
| **Primary Surface** | `surface` / `surface-bright` | `#111827` / `#1F2937` | Cards, sidebar, dialogs, inspector panels |
| **Stepped Tonal Wells** | `surface-container-low` → `highest` | `#151D2E` / `#1A2336` / `#232F46` / `#2E3C56` | Layered elevation without harsh white outlines |
| **Primary / Muted Ink** | `on-surface` / `on-surface-variant` | `#F1F5F9` / `#A0AFC4` | Soft high-contrast copy tuned to prevent halation |
| **Borders** | `outline` / `outline-variant` | `#8496AE` / `#334155` | Interactive strokes vs quiet structural dividers |
| **Ice Sapphire Primary** | `primary` / `on-primary` | `#93C5FD` / `#0C2461` | Selection rings, links, active icons |
| **Bright Sapphire CTA** | `accent` / `on-accent` | `#73B3FD` / `#081226` | Primary filled buttons (`≥ 7:1` ink contrast) |
| **Sapphire Banner Container** | `primary-container` / `on-primary-container` | `#1E3A8A` / `#DBEAFE` | Hero banners and brand callouts |
| **Semantic Accents** | `positive` / `warning` / `error` | `#34D399` / `#FBBF24` / `#FB8C8C` | Paired strictly with deep jewel containers (`#064E3B` / `#D1FAE5`, `#78350F` / `#FEF3C7`, `#7F1D1D` / `#FEE2E2`)—never reuse light pastel badge fills on dark obsidian cards |

### Categorical & State Tokens
- **6 Dual-Theme Categorical Badges:** `cobalt`, `emerald`, `amber`, `rose`, `violet`, `teal` (`--lustrous-color-category-*` + `--lustrous-color-on-category-*`) for tags, release revisions, and multi-status catalogs.
- **Adaptive State Layers:** Hover (`8%`), focus (`10%`), and pressed (`13%`) mix `currentColor` into transparent via `color-mix(in srgb, currentColor <pct>, transparent)` so every surface adapts automatically without bespoke hover hex codes.
- **Selection Border:** `--lustrous-color-selection-border` defaults to `var(--lustrous-color-primary)` (`#1D4ED8` light / `#93C5FD` dark) for a consistent `2px` active indicator across tabs, segmented controls, sidebar rows, menus, and selectable cards.

---

## Typography

Lustrous bundles **OFL-1.1 self-hosted variable fonts** (`Google Sans Flex` and `Google Sans Code`) with zero external CDN requests.

### Font Families & Fallbacks
- **Display & Body (`--lustrous-font-display`, `--lustrous-font-body`):** `"Google Sans Flex", "Google Sans Text", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif`
  - *Variable Axis Voice:* Display titles engage subtle warmth (`'ROND' 25`, tight `-0.02em` tracking); section headlines tighten to `'ROND' 10` (`-0.01em`); body copy sets `'ROND' 0` (`'wdth' 98`) for razor-sharp long-form scannability.
- **Code & Technical Telemetry (`--lustrous-font-code`):** `"Google Sans Code", "Roboto Mono", ui-monospace, SFMono-Regular, Menlo, monospace`
  - Reserve strictly for literal code blocks (`<lustrous-code-block>`), CLI/CSS tokens, revision tags (`v2.14.2`), URLs/endpoints, and dense tabular telemetry columns. Keep status badge labels (`Healthy`, `Degraded`, `Wave 2`), KPI captions, and helper prose in `Google Sans Flex`.

### Heading Hierarchy Discipline
- Use `headline-large` (`26px` desktop / `22px` mobile) strictly for the primary page title (`<h1>`).
- Step down to `headline-small` (`18px`, weight `600`) for card titles, banner headings, inspector headers, and `56px` mobile top-bar titles so nested headings never compete with the page title.
- Keep field supporting text and KPI footnotes at `body-small` (`13px / 18px`) in muted ink (`--lustrous-text-muted`) so they stay clearly subordinate to `15px` input values and body copy.

### Desktop Type Scale (and Mobile `≤ 768px` Step-Down)

| Variant (`<lustrous-text variant="...">`) | Desktop Size / Line Height | Mobile `≤ 768px` | Weight & Tracking | Role |
| :--- | :--- | :--- | :--- | :--- |
| `display-large` | `44px / 52px` | `36px / 44px` | `500`, `-0.02em`, `ROND 25` | Hero metrics & marketing headers |
| `display-medium` | `36px / 44px` | `30px / 38px` | `500`, `-0.015em`, `ROND 25` | Primary KPI callout numerals (`99.98%`) |
| `display-small` | `30px / 38px` | `26px / 34px` | `520`, `-0.01em`, `ROND 20` | Secondary KPIs & sub-hero titles |
| `headline-large` | `26px / 34px` | `22px / 28px` | `560`, `-0.01em`, `ROND 10` | Page titles (`Control Plane Overview`) |
| `headline-medium` | `22px / 28px` | `18px / 24px` | `560`, `-0.005em`, `ROND 10` | Major section & dialog headings |
| `headline-small` | `18px / 24px` | `18px / 24px` | `600`, `ROND 10` | Card titles, inspector headers |
| `body-large` / `-emphasized` | `17px / 26px` | `17px / 26px` | `400` / `560` | Lead prose, long-form explanations |
| `body-medium` / `-emphasized` | `15px / 22px` | `15px / 22px` | `400` / `560` | Default UI copy, form inputs, card body |
| `body-small` / `-emphasized` | `13px / 18px` | `13px / 18px` | `400` / `580` | Secondary metadata, helper text, compact rows |
| `caption` | `12px / 16px` | `12px / 16px` | `450` | Badges, timestamps, chart footnotes |
| `overline` | `11px / 16px` | `11px / 16px` | `650`, `+0.06em`, uppercase | Eyebrow labels (`LIVE MESH TOPOLOGY`) |
| `code` | `14px / 20px` | `14px / 20px` | `400`, `Google Sans Code` | Code blocks, tokens, telemetry values |

---

## Layout

Lustrous uses a **two-layer responsive architecture** separating **app-shell chrome** from **content density**:

- **Shell Breakpoint (`959.98px` / `shellMobile`):** Above `960px`, `<lustrous-sidebar>` docks persistently at `272px` (`56px` collapsed) beside the main canvas and optional `360px` `<lustrous-side-panel>` inspector. At `≤ 959.98px`, the sidebar collapses into a `<lustrous-sidebar-drawer>` slide-in modal triggered from a `56px` mobile top bar, and `<lustrous-side-panel>` transitions from `split` to `takeover`.
- **Content Breakpoint (`768px` / `mobile`):** Multi-column KPI grids (`4` → `2` → `1` columns), form row pairs (`2` → `1`), and card padding (`24px` → `16px`) adapt cleanly via `<lustrous-grid>`, `<lustrous-flex>`, and CSS `@container` queries; `<lustrous-popover mobile-drawer>` and `<lustrous-dialog mobile-drawer>` become `<lustrous-bottom-sheet>` sheets.
- **4px Modular Spacing Rhythm (`--lustrous-space-*`):**
  - `xs` (`4px`) — micro icon-to-label / inline badge gaps
  - `s` (`8px`) — tightly related controls, action bar clusters, form label-to-field gap
  - `m` (`12px`) — inner card element rhythm, list row padding, compact grid gaps
  - `l` (`16px`) — standard card grid gutters, form section spacing, mobile canvas padding
  - `xl` (`20px`) / `2xl` (`24px`) — desktop card internal padding (`20px–24px`) and outer workspace margins (`24px`)
  - `3xl` (`32px`) / `4xl` (`48px`) — major section separation and hero breathing room
- **Canvas Proportions:** Keep primary reading and form columns constrained (`max-width: 840px` for settings/forms, `1160px–1280px` for multi-column dashboards) so text lines remain comfortable (`55–75` characters) and KPI cards stay balanced.

---

## Elevation & Depth

Lustrous relies on **tonal surface contrast + crisp `1px` hairlines** first, using soft ambient shadows sparingly so interfaces stay airy rather than muddy.

- **Level 0 — Recessed / Inset (`surface-container`, `surface-container-low`):** Used for suggested-action tiles, segmented-control tracks, and KPI sub-wells nested *inside* a `surface` card. No drop shadow; optional subtle fill shift only.
- **Level 1 — Raised Card (`--lustrous-elevation-level1`):** `0 1px 2px rgba(15, 23, 42, 0.07), 0 4px 12px -2px rgba(15, 23, 42, 0.07)` (dark: `rgba(0, 0, 0, 0.36)`) paired with a `1px solid var(--lustrous-color-outline-variant)` border. Used for dashboard cards, catalog tiles, and inline dialogs.
- **Level 2 — Floating Overlay (`--lustrous-elevation-level2`):** `0 4px 8px -2px rgba(15, 23, 42, 0.07), 0 16px 32px -4px rgba(15, 23, 42, 0.14)` (dark: `rgba(0, 0, 0, 0.36)` / `rgba(0, 0, 0, 0.52)`). Reserved for native Top-Layer `[popover]` menus, popovers, tooltips, snackbars, and `<dialog>` modals.
- **Frosted Platter Material (`--lustrous-platter-*`):** Used on floating glass-tinted surfaces such as compact menus and floating action bars (`blur(36px) saturate(180%)`, `rgba(248, 250, 252, 0.78)` light / `blur(26px)`, `rgba(17, 24, 39, 0.76)` dark with subtle `1px` highlight border).
- **Modal Scrims:** Default dialog/sheet scrim uses `rgba(15, 23, 42, 0.32)` light / `rgba(0, 0, 0, 0.56)` dark (optional `scrim-blur`); immersive media lightboxes use `rgba(10, 14, 23, 0.92)` with forced dark chrome.
- **Forced-Colors Fallback:** Because box shadows vanish in Windows High Contrast (`@media (forced-colors: active)`), every elevated card, overlay, and active pill falls back to explicit `1px solid CanvasText` / `ButtonBorder` and `Highlight` focus/selection outlines.

---

## Shapes

Lustrous blends **architectural softness** on containers with **pill geometry** for navigation and status indicators, avoiding both brutalist `0px` boxes and over-inflated bubble cards.

| Token (`--lustrous-radius-*`) | Value | Primary Application |
| :--- | :--- | :--- |
| `xs` / `s` | `4px` / `6px` | Inline code chips, keyboard `<lustrous-kbd>` keycaps, tiny checkboxes |
| `m` | `10px` | Buttons (`rounded` default), text inputs, selects, textareas, inset action tiles, menu items |
| `l` | `14px` | Secondary cards, banners, compact popovers, tooltips, code blocks |
| `xl` | `20px` | Primary dashboard cards, form section cards, dialogs, hero banners, side panels |
| `2xl` | `28px` | Bottom sheet top corners, large modal surfaces |
| `full` | `9999px` | Active sidebar nav rows, pill tabs, segmented controls, search bars, badges, icon buttons, switches |

- **Optical Nesting Rule:** When placing a rounded child inside a rounded card, step down at least one radius token (`20px` outer card → `10px` or `14px` inner tiles, matching `outerRadius - padding`) so corner arcs stay concentric.

---

## Components

Every visual pattern maps directly to a CSP-safe, SSR-ready `<lustrous-*>` Web Component:

- **Buttons & Actions (`<lustrous-button>`, `<lustrous-icon-button>`, `<lustrous-split-button>`):** Three clear visual tiers — **Sapphire Accent** (`variant="accent"`, one primary CTA per region), **Tonal Slate** (`variant="tonal"`), and **Outline / Ghost** (`variant="outline"` / `"on-surface"`). Inside tinted `primary-container` banners, use `variant="bright"` (pure white `#FFFFFF` in light mode / elevated `#1F2937` in dark mode) for the banner's primary action so it does not compete with the page's primary Sapphire CTA. Sizes are `m` (`44px` WCAG touch target), `s` (`36px` dense toolbars), and `xs` (`28px` compact row chrome).
- **Navigation & View Switchers (`<lustrous-sidebar>`, `<lustrous-tabs>`, `<lustrous-segmented-control>`):** Active items are anchored by a crisp **`2px` Sapphire selection border** (`--lustrous-color-selection-border`) on a pill surface (`radius-full`), never relying on subtle tint shifts alone.
- **Form Controls (`<lustrous-text-input>`, `<lustrous-text-area>`, `<lustrous-select>`, `<lustrous-radio-group>`, `<lustrous-switch>`, `<lustrous-checkbox>`):** `44px` height, `10px` radius, crisp `1px` `--lustrous-color-outline` resting stroke transitioning to `2.5px` Sapphire focus ring (`--lustrous-focus-ring-width`), explicit labels above fields, `13px` muted `body-small` supporting text below, and inline validation icons (`success` / `error`). Render `<lustrous-radio-group>` options as clean borderless rows inside their parent `20px` form card rather than individually boxed cards to avoid nested-border clutter.
- **Cards, Catalogs & Inspectors (`<lustrous-box>`, `<lustrous-pressable>`, `<lustrous-collapsible-card>`, `<lustrous-side-panel>`):** Pure-white (`#FFFFFF` light) or slate (`#111827` dark) surfaces with `20px` radius, `1px` `outline-variant` stroke, and Level 1 shadow; selectable cards adopt the `2px` Sapphire border when selected.
- **Feedback & Overlays (`<lustrous-banner>`, `<lustrous-badge>`, `<lustrous-progress-bar>`, `<lustrous-timeline>`, `<lustrous-dialog>`, `<lustrous-popover>`, `<lustrous-bottom-sheet>`, `<lustrous-snackbar>`):** Semantic tinted containers (`primary-container`, `positive-container`, `warning-container`, `error-container`), `24px` pill badges with `16px` stroke-calibrated icons (`1.85px` stroke at `16px` thinning to `1.3px` at `40px`), and native Top-Layer overlays with smooth `cubic-bezier(0.2, 0, 0, 1)` motion (`0.01ms` under `prefers-reduced-motion: reduce`).

---

## Do's and Don'ts

- **Do** build visual hierarchy through **tonal surface steps** (`background` → `surface` → `surface-container`) paired with quiet `1px` `outline-variant` borders and generous `16px–24px` spacing.
- **Do** keep **at most one `variant="accent"` primary Sapphire CTA per viewport or toolbar**; pair secondary actions as `tonal` or `outline`, and use `variant="bright"` for primary actions inside tinted `primary-container` banners.
- **Do** use the signature **`2px` Sapphire selection border** (`--lustrous-color-selection-border`) for active navigation rows, tabs, segmented controls, and selected cards so active state holds `≥ 3:1` contrast in light, dark, and high-contrast modes.
- **Do** preserve clear typographic step-down: `26px` `headline-large` for page titles, `18px` `headline-small` for card/banner/mobile-bar titles, `15px` `body-medium` for inputs/prose, and `13px` `body-small` muted ink for helper text and KPI footnotes.
- **Do** maintain `≥ 44×44px` interactive touch targets on primary actions, form fields, and mobile controls, and always supply `aria-label` on icon-only buttons.
- **Do** reserve `Google Sans Code` (`variant="code"`) for literal code, version tags, endpoints, and tabular telemetry—keep status badge labels (`Healthy`, `Degraded`) and explanatory footnotes in `Google Sans Flex`.
- **Do** reference `--lustrous-*` tokens exclusively (never hardcoded hex colors or inline `style=` attributes) so light mode, dark mode, nested theme islands, and strict `style-src 'self'` CSP all work seamlessly.
- **Don't** use pure `#000000` backgrounds in dark mode, light pastel badge fills (`#FEF3C7`, `#D1FAE5`) on dark obsidian surfaces, or stark `#FFFFFF` canvases behind `#FFFFFF` cards in light mode—preserve calibrated Mineral Slate contrast pairs (`#F8FAFC` / `#0B0F17`, deep jewel dark containers).
- **Don't** box individual radio options in heavy bordered cards inside an already bordered form section card, or stack heavy drop shadows on nested tiles; keep shadows at Level 1 on primary cards and Level 2 strictly on floating top-layer overlays.
- **Don't** remove underlines (`underline="none"`) on inline links inside body prose; reserve ununderlined links strictly for standalone `<nav>` lists.
- **Don't** crowd more than 3–4 KPI cards across a row or omit breathing room between form sections; wrap dense detail views into a complementary `<lustrous-side-panel>` or `<lustrous-dialog>` instead.
