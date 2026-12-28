# Design System, Brevity Budgets & Multimodal Stage Patterns

This reference documents the visual tokens, narrative constraints, and stage panel patterns for [`interactive-state-walkthrough-artifact`](../SKILL.md).

---

## 1. Visual Token System (Zero External Fonts / Zero CDN)

The walkthrough uses a warm, calm publication palette designed for long visual scanning without glare, with automatic `prefers-color-scheme: dark` parity:

| Token | Light Mode | Dark Mode | Role |
| :--- | :--- | :--- | :--- |
| `--bg` | `#f6f6f0` | `#0f1519` | Page canvas (warm ivory / deep slate) |
| `--surface` | `#ffffff` | `#162027` | Stage frame cards and secondary pill surfaces |
| `--surface-soft` | `#eceee6` | `#1d2a33` | Inactive view-switcher buttons |
| `--ink` | `#142e37` | `#e7eff2` | Primary headings and body text (petrol slate) |
| `--ink-muted` | `#4c6168` | `#9bb0b8` | Lead text, captions, eyebrows |
| `--border` | `#d8ddd4` | `#2a3b45` | Hairline stage borders and section dividers |
| `--nav-bg` | `#142e37` | `#0b1114` | Sticky step-navigation bar |
| `--nav-ink` | `#d7e6ea` | `#c5dae0` | Inactive step-nav labels |
| `--accent` | `#006d63` | `#2bb5a4` | Active view tab, callout left border, focus rings |
| `--accent-soft` | `#c2f3dc` | `#17453e` | Active step-nav pill fill |
| `--accent-ink` | `#0e2c2a` | `#d6fff0` | Text inside active step-nav pill |

### Typography Stack
- **Headings (`h1`, `h2`)**: `Georgia, "Iowan Old Style", "Palatino Linotype", serif` — crisp editorial authority with zero webfont latency.
- **Body & UI Controls**: `system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif` — clean legibility at `15–16px`.
- **Eyebrows, Step Numbers & Metrics**: `ui-monospace, SFMono-Regular, Menlo, Consolas, monospace` — `11–12px`, uppercase, `0.08em` tracking.

---

## 2. Strict Brevity Budgets (Why the 27% / 73% Split Works)

The left narrative column is `~350–380 px` wide on a `1440 px` desktop viewport. Visual harmony collapses if the left column grows taller than the right stage.

| Slot | Target Budget | Hard Ceiling | Writing Rule |
| :--- | :--- | :--- | :--- |
| Step heading (`h2`) | 3–6 words | 8 words | Active verb or concrete state ("Invite Bob to watch", "Non-blocking streaming flows") |
| Narrative body (`p`) | 25–55 words | 90 words | 2–3 tight sentences stating the actor, action, and observed behavior |
| Callout (`aside.notice`) | 15–35 words | 55 words | Start with the exact proof to look or listen for; zero filler adverbs |
| View-switcher tabs | 2–4 tabs | 5 tabs | 1–2 word labels ("Audio", "Architecture", "Delta", "Code") |
| Frame caption (`figcaption`) | 1 line (10–20 words) | 2 lines | Concrete evidence or measurement, not a repeat of the heading |

If a topic requires multi-screen code listings or an 8-column ablation matrix, put the full analysis in a Markdown article or `editorial-report-artifact` and link to it from `.masthead-links` or a compact footer note.

---

## 3. Multimodal Stage Panel Patterns (73% Right Column)

Every `<figure class="frame">` inside `[data-stage]` can host one of four zero-dependency evidence formats:

1. **Screenshot / Waveform Image (`<img>`)**:
   - Bordered `1px solid var(--border)` with subtle shadow, `loading="lazy"` (omit on Step 1's initial visible frame for instant LCP), and descriptive `alt` text.
   - Automatically eligible for the `⤢ Enlarge` `<dialog>` lightbox.
2. **Inline Vector Architecture Schematic (`<svg viewBox="...">`)**:
   - Self-contained SVG using CSS custom properties (`var(--ink)`, `var(--accent)`, `var(--surface)`), responsive `width: 100%; height: auto`, and clean XML escaping (`&amp;`).
   - Also eligible for `⤢ Enlarge` lightbox inspection.
3. **Stereo Audio + Waveform Panel (`.audio-panel`)**:
   - Pairs a waveform PNG/SVG image (`alt` describing Left vs. Right channels), an HTML5 `<audio controls preload="metadata">` pointing to a compressed `.m4a`/`.mp3`, optional timestamp jump chips (`data-seek="16.5"`), and 2–3 compact KPI pills (`TTFA`, `Exec`, `Verdict`).
4. **Compact Benchmark Delta / Receipt Panel (`.delta-grid`)**:
   - 2–4 high-contrast metric cards (big serif metric + monospace label + baseline delta) and a 3–5 row comparison table with right-aligned monospace numbers (`font-variant-numeric: tabular-nums`).

---

## 4. Accessibility, Mobile & Print Checklist

- **Keyboard & Focus:** Custom `2px solid var(--accent)` `:focus-visible` outline on all links, tabs, jump chips, and dialog controls. Arrow Left/Right cycles view tabs and cycles frames while the lightbox is open.
- **Reduced Motion:** Wrap smooth scrolling and transitions in `@media (prefers-reduced-motion: reduce)` fallbacks.
- **Mobile (`<= 860px`):** Grid collapses to 1 column (`gap: 18px`); sticky step nav scrolls horizontally with `scroll-snap-type: x proximity` and hides step index prefixes (`01`..`0N`) below `680px`.
- **Print (`@media print`):** Hides `.step-nav`, `.stage-bar`, and `<dialog>`, forces `figure.frame[hidden] { display: block !important; }`, and sets `break-inside: avoid` on figures so exported PDFs archive every single state.
