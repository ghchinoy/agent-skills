# Design Pattern Recommendation Catalog

Use this decision matrix when recommending architectural layout and visual-language improvements rather than isolated CSS/SwiftUI tweaks.

---

## 1. Spatial Architecture & Pane Budget Matrix

| Primary User Workflow | Recommended Shell Pattern | Default Inspector State | Primary Canvas Width Target |
| :--- | :--- | :---: | :---: |
| **High-density log / event stream triage** | 2-pane (`Sidebar` + wide `Stream/Table`) or single-column table + collapsible bottom/trailing detail | **Closed** by default | `>= 65%` of window width |
| **Notes / email / issue master-detail** | 3-pane (`Sidebar` + `List` + `Seamless Detail`) | **Closed** by default (`⌘⌥I` toggle) | `>= 45–55%` for detail (`50–75ch` reading measure) |
| **Structured clinical / form review** | 2-pane (`Case List` + `Review Workspace`) + on-demand evidence drawer | **Closed** unless actively inspecting provenance | `>= 60%` of viewport |
| **Visual canvas / diagram / media editor** | `Toolbar` + `Center Canvas` + `Trailing Inspector` | **Open** (properties are primary editing controls) | `>= 55%` center canvas |
| **Executive dashboard / analytics** | Responsive bento/grid (max 2–3 columns at `1280px`) with clear hero KPI tier | None (use drill-down view or sheet) | Balanced `12-col` grid with `>= 24px` section gutters |

---

## 2. Control Placement Single-Source-of-Truth Guide

| Control Category | Canonical Home | Avoid Placing Here |
| :--- | :--- | :--- |
| **Collection / category navigation** | Left Sidebar (`List` / nav rail) | Repeated as horizontal filter chips above the content pane |
| **Search & view-level filters** | Unified Toolbar (`.searchable` / filter menu) | Duplicated in sidebar *and* sub-header *and* inspector |
| **Primary create / export actions** | Toolbar trailing/primary zone | Floating bottom overlays over narrow scrolling panes |
| **Destructive actions (`Delete`, `Clear`)** | Separate trailing toolbar group, context menu, or danger zone | Inside the same button group/capsule as `Pause` or `Save` |
| **Live passive status (`40 Hz`, `Ready`, `Session 00:12`)** | Single passive status slot (non-interactive, tabular digits) | Multiple out-of-sync badges across toolbar + sub-header + sidebar |

---

## 3. Surface & Elevation Rules

- **Document / Editor / Table Canvas:** Seamless surface (`windowBackground` / `controlBackground` / `--surface-canvas`) with generous internal padding (`16–24pt`). Do **not** wrap the primary editor inside an extra bordered card box.
- **Grouped Form / Settings Panels:** Structured inset grouped form surfaces (`.formStyle(.grouped)` on macOS; elevated card section with 1px hairline border on web).
- **Floating Chrome / Liquid Glass:** Strictly reserved for navigation/toolbar controls floating over scrollable content, never applied to data rows or stacked glass-on-glass.

---

## 4. Typography & Visual Rhythm Defaults

- **Reading Measure:** Target `50–75` characters per line for prose editors and narrative panes; avoid `< 40ch` squeezed columns or `> 100ch` unrestrained full-bleed text walls.
- **Icon-to-Title Rails:** Put leading row icons inside a fixed-width slot (`18–20pt` desktop, `20–24px` web) so row titles form one straight vertical edge regardless of glyph width.
- **Tabular Numerals:** Always enforce monospaced digits for timestamps, counters, latencies, currency, and streaming rates.
- **Status Redundancy:** Pair every semantic status color with a distinct geometric shape/icon or concise text badge (never rely on colored dots or colored body text alone).

---

## 5. `DESIGN.md` Coherence Verification Checklist

When a project defines a `DESIGN.md` specification:
1. Verify rendered Light and Dark Mode surfaces align with declared background/surface elevation tokens (no ad-hoc hex overrides).
2. Verify border radius, hairline stroke weight, and shadow elevation stay within the declared shape/elevation scale.
3. Verify typography roles (display, title, body, mono/code) follow the declared family and hierarchy scale without rogue font sizes.
4. Scrub any AI-generated placeholder or non-compliant UI copy (e.g., clinical/diagnostic overclaims, generic SaaS filler) before implementation.
