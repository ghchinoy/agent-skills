# Design System, Brevity Budgets & Multimodal Stage Patterns

This reference documents the visual tokens, narrative constraints, and stage panel patterns for [`interactive-state-walkthrough-artifact`](../SKILL.md).

---

## 1. Adjustable Complementary Palettes (Zero External Fonts / Zero CDN)

Every walkthrough ships four curated, publication-grade color palettes selectable at author time via `<html data-theme="...">` or at reading time via the compact masthead `.palette-switcher` (persisted in `localStorage`). All four palettes pair automatically with `@media (prefers-color-scheme: dark)`:

| Theme ID | Name | Canvas (`--bg`) | Ink / Nav (`--ink` / `--nav-bg`) | Accent (`--accent`) | Active Pill (`--accent-soft`) | Best Fit |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `ivory-teal` *(default)* | Warm Ivory & Teal | `#f6f6f0` | `#142e37` | `#006d63` | `#c2f3dc` | General product & audio walkthroughs |
| `paper-cobalt` | Crisp Paper & Cobalt | `#f7f8fb` | `#132238` | `#1d4ed8` | `#dbeafe` | Systems, Go, Cloud & API benchmarks |
| `linen-terracotta` | Warm Linen & Terracotta | `#faf6f1` | `#261c17` | `#b44c2e` | `#fde3d3` | Editorial reports & research pairings |
| `slate-indigo` | Cool Slate & Indigo | `#f4f5f8` | `#1b1f2a` | `#4f46e5` | `#e0e7ff` | AI/ML, Genkit, Gemini & developer tools |

Default `ivory-teal` token mapping (light vs. dark):

| Token | Light Mode | Dark Mode | Role |
| :--- | :--- | :--- | :--- |
| `--bg` | `#f6f6f0` | `#0f1519` | Page canvas (warm ivory / deep slate) |
| `--surface` | `#ffffff` | `#162027` | Stage frame cards and secondary pill surfaces |
| `--surface-soft` | `#e9ece4` | `#1e2c36` | Inactive view-switcher buttons |
| `--ink` | `#142e37` | `#e7eff2` | Primary headings and body text (petrol slate) |
| `--ink-muted` | `#4b6169` | `#9ab0b8` | Lead text, captions, eyebrows |
| `--border` | `#d5dcd3` | `#2a3b45` | Hairline stage borders and section dividers |
| `--nav-bg` | `#142e37` | `#0a1014` | Sticky step-navigation bar |
| `--nav-ink` | `#d5e6ea` | `#bfd4dc` | Inactive step-nav labels |
| `--accent` | `#006d63` | `#2bb5a4` | Active view tab, callout left border, focus rings |
| `--accent-soft` | `#c2f3dc` | `#17453e` | Active step-nav pill fill |
| `--accent-ink` | `#0f2d2a` | `#d9fff0` | Text inside active step-nav pill |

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
3. **Dual-Channel Stereo Audio + Waveform Panel (`[data-stereo-stage]`)**:
   - Pairs a waveform PNG/SVG image inside `.stereo-wave` with **per-voice horizontal centerlines** (`top: 25%` Left/User dashed axis, `top: 50%` channel divider, `top: 75%` Right/Model dashed axis), `L · USER` / `R · MODEL` lane badges, click-to-seek scrubbing, a hover crosshair, and a **live vertical tracking playhead** synced via `requestAnimationFrame`.
   - Provides **channel playback mode buttons** (`Stereo (L+R)`, `User Only (L)`, `Model Only (R)`) backed by compressed mono `data-src-left` / `data-src-right` `.m4a` files (100% `file://`-safe) with automatic Web Audio `ChannelSplitterNode` fallback over HTTP/HTTPS, visual dimming of the muted channel lane, playback speed pills (`1x`, `1.25x`, `1.5x`), live `currentTime / duration` readout, and timestamp jump chips (`data-seek="16.5"`).
4. **Compact Benchmark Delta / Receipt Panel (`.delta-grid`)**:
   - 2–4 high-contrast metric cards (big serif metric + monospace label + baseline delta) and a 3–5 row comparison table with right-aligned monospace numbers (`font-variant-numeric: tabular-nums`).

---

## 4. Accessibility, Mobile & Print Checklist

- **Keyboard & Focus:** Custom `2px solid var(--accent)` `:focus-visible` outline on all links, tabs, jump chips, and dialog controls. Arrow Left/Right cycles view tabs and cycles frames while the lightbox is open.
- **Reduced Motion:** Wrap smooth scrolling and transitions in `@media (prefers-reduced-motion: reduce)` fallbacks.
- **Mobile (`<= 860px`):** Grid collapses to 1 column (`gap: 18px`); sticky step nav scrolls horizontally with `scroll-snap-type: x proximity` and hides step index prefixes (`01`..`0N`) below `680px`.
- **Print (`@media print`):** Hides `.step-nav`, `.stage-bar`, and `<dialog>`, forces `figure.frame[hidden] { display: block !important; }`, and sets `break-inside: avoid` on figures so exported PDFs archive every single state.
