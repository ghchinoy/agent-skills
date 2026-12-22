---
name: design-composition-assessor
description: Assesses visual composition, design-language coherence, spatial pane budgets, surface hierarchy, and UI pattern selection across desktop and web applications using code, DESIGN.md tokens, and rendered screenshots. Use when reviewing UI craft beyond static lint rules, diagnosing crowded panes or duplicated controls, recommending layout patterns, or calibrating pixel-grounded visual critiques.
license: Apache-2.0
compatibility: Requires python3 for offline screenshot pixel sanity checks; optional multimodal screenshot review when rendered captures are available.
metadata:
  author: ghchinoy
  version: "0.2.0"
---

# Design Language & Visual Composition Assessor

Static platform linters verify syntax and rule compliance, yet apps that pass `0 FAIL / 0 WARN` can still fail visually due to crowded panes, redundant controls, boxed surfaces, ragged alignment, or mixed design idioms. This skill assesses **compositional craft and design-language coherence** across macOS desktop, web/SPA, and `DESIGN.md`-governed applications, and recommends higher-leverage UI patterns.

> **Scope Boundary (Non-Overlap):**
> - Delegate Apple macOS platform rules, Menu Bar/Scene APIs, and `.app` bundle auditing to `macos-hig`.
> - Delegate Lit 3 / `--lustrous-*` CSP & token linting to `lustrous-reviewer`.
> - Delegate React async safety and ARIA DOM semantics to `frontend-resilience-a11y`.
> - Delegate brand extraction from external websites to `brand-extractor`.
> - Use **this skill** for cross-platform visual composition (`C1`–`C8`), design-pattern selection, `DESIGN.md` visual adherence, and screenshot-grounded craft critique.

---

## Reference & Tooling Files (Progressive Disclosure)

- [`references/composition-antipatterns.md`](references/composition-antipatterns.md) — Empirically observed compositional failure modes (`C1`–`C8`), concrete symptoms, and restraint rules.
- [`references/design-pattern-catalog.md`](references/design-pattern-catalog.md) — Decision matrix for recommending spatial layouts (2-pane vs. 3-pane, default inspector state, seamless vs. boxed surfaces, single-source filters, density tiers).
- [`scripts/audit_composition.py`](scripts/audit_composition.py) — Zero-dependency Tier-1 static SwiftUI lead-finder emitting `Code-Observed` leads for `C1`–`C8` (default-open `.inspector`, `minWidth > 800pt`, 3-column width bloat, multiple `.borderedProminent` CTAs, cross-pane duplicated controls, boxed `TextEditor`, destructive adjacency, unprotected `Capsule()` pills, and mixed Settings tab styles) when live screenshots are unavailable.
- [`scripts/audit_screenshot_metrics.py`](scripts/audit_screenshot_metrics.py) — Zero-dependency Tier-2 offline PNG pixel analyzer checking Retina dimensions, Dark Mode flat-black inversion, active-vs-inactive dimming delta, and edge-crowding heuristics.

---

## Assessment Workflow

### Step 1: Identify Design Language & Target Canvas
Determine the governing design language before judging pixels or code:
1. Check for an explicit `DESIGN.md`, design-token file, or component system (`Lustrous`, `Apple macOS HIG`, `Material`, `Tailwind`/custom).
2. Identify the **primary user task** (e.g., dense log/table triage, long-form document editing, clinical/form entry, dashboard monitoring) and **default opening viewport** (e.g., `1200×760` desktop, `1440×900` web, `720×900` half-tile).

### Step 2: Evaluate Across the 8 Visual Composition Axes (`C1`–`C8`)

Read [`references/composition-antipatterns.md`](references/composition-antipatterns.md) and [`references/design-pattern-catalog.md`](references/design-pattern-catalog.md), then audit every applicable axis:

| ID | Axis | Pass Standard |
| :-: | :--- | :--- |
| **C1** | **Spatial & Pane Budget** | Primary content canvas occupies `>= 50%` of default viewport width with zero horizontal clipping of primary data; secondary inspectors default **closed** when the center pane holds wide tables, logs, or editors. |
| **C2** | **Single-Source Control & Telemetry** | Every filter, mode toggle, and live counter has **one** canonical home (never duplicated across sidebar, toolbar, sub-header, and inspector, and never showing conflicting live values). |
| **C3** | **Surface Hierarchy & Restraint** | Content lives on calm, seamless surfaces; translucent/glass or elevated chrome stays strictly on navigation/floating controls; no card-inside-card nesting or dark bordered wells around document editors. |
| **C4** | **Typography Measure, Alignment & Rhythm** | Long-form reading columns stay within `50–75ch`; leading list titles share a crisp vertical axis (fixed-width leading icon frames); numeric/time columns use tabular/monospaced digits and concise formats that do not clip primary titles. |
| **C5** | **Action Grouping & Destructive Isolation** | Destructive actions (`Trash`, `Delete`, `Clear All`) are spatially separated from frequent transport/playback/save buttons; toolbar icon groups carry consistent visual weight and labels/tooltips. |
| **C6** | **Color Elevation & Non-Color Redundancy** | Dark Mode uses layered surface elevation (not flat `#000000` inversion); inactive windows visibly dim accent chrome; status/severity combines color with distinct geometric icons or text labels (never color-only dots or low-contrast colored body text). |
| **C7** | **Reflow & Density Resilience** | Badges, pills, and buttons never wrap letter-by-letter (`E/r/r/o/r`) or truncate into illegible stubs (`Un..., Co...`) at default or half-tile widths; scrollbars never collide with content rows. |
| **C8** | **Design Language Coherence** | Every visible control honors the declared design language (`DESIGN.md`, macOS HIG, Lustrous) without mixing foreign platform idioms (e.g., iOS mobile tab bars or web pill soups inside a desktop workspace). |

### Step 3: Run Tier-1 Static Leads, Tier-2 Pixel Sanity & Tier-3 Visual Critique

1. **Always run Tier-1 static composition lead-finding on source code first** (works even in headless CI without Screen Recording / AX TCC):
   ```bash
   python3 scripts/audit_composition.py <project_dir> --format text
   ```
2. **If rendered screenshots are available**, run the Tier-2 offline pixel sanity script:
   ```bash
   python3 scripts/audit_screenshot_metrics.py \
     --light <01_default_light.png> \
     --dark <02_default_dark.png> \
     --inactive <03_inactive_window.png>
   ```
   Review `dark_pure_black_ratio` (flag if flat pure-black `#000000` dominates content), `inactive_dimming_mae` (flag if `0.0` when testing active vs. inactive desktop windows), and `dimensions_px`.
3. **If performing multimodal visual inspection (Tier-3)**, evaluate rendered PNGs **strictly from visible pixels** — cite concrete observable evidence (exact truncated string, overlapping label, clipped row, squeezed column width) rather than abstract praise. For head-to-head A/B comparisons, evaluate both `(Left, Right)` and swapped `(Right, Left)` orders and treat inconsistent flips as Ties.
4. **If no screenshots exist**, pair `audit_composition.py` `Code-Observed` leads with manual layout inspection and explicitly mark pixel-dependent checks as **`Not Checked (No Rendered Captures)`**.

### Step 4: Report Format & Epistemic Discipline

Structure every assessment report with:
1. **Design Language Context** (target system, primary user task, inspected states).
2. **Composition Scorecard (`C1`–`C8`)** (`PASS` / `WARN` / `FAIL` / `Not Checked`) with **Epistemic Basis** per finding:
   - `Pixel-Verified` — Directly observed in rendered screenshots or pixel metrics.
   - `Code-Observed` — Confirmed in layout/style source code (`file:line`).
   - `Design Judgment` — Pattern recommendation balancing trade-offs for the target persona.
3. **Prioritized Pattern Recommendations** — Concrete before/after pattern upgrades (from [`references/design-pattern-catalog.md`](references/design-pattern-catalog.md)), ordered by visual leverage:
   - *P0 (Layout & Legibility Blockers):* Clipping, horizontal truncation of primary content, overlapping chrome, broken contrast.
   - *P1 (Hierarchy & Deduplication):* Default-open inspector crowding, duplicated filters/metrics, destructive button adjacency, boxed surfaces.
   - *P2 (Craft & Alignment Polish):* Fixed-width icon columns, concise timestamps, visual weight balance.
4. **Not Checked / Limits** — Explicitly list uninspected states (e.g., Dark Mode, inactive window, half-tile reflow, high contrast, or missing screenshots).
