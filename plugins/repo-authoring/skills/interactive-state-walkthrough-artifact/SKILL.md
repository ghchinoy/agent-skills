---
name: interactive-state-walkthrough-artifact
description: Author zero-dependency, sticky-nav 27%/73% split-stage interactive HTML walkthroughs for sequential product trials, experiment state progressions, dual-channel stereo audio/waveform comparisons, and async executive demos. Features segmented view switchers, WHAT TO NOTICE callouts, live playhead and L/R playback modes, 4 selectable complementary palettes (light and dark), deep-linkable sub-frames, native dialog lightbox zoom, and print expansion. Complementary to editorial-report-artifact; use when demonstrating sequential visual or multimodal states rather than dense tables or math.
license: Apache-2.0
compatibility: Requires python3 and git.
metadata:
  author: ghchinoy
  version: "1.1.0"
---

# Interactive State Walkthrough Artifact (`interactive-state-walkthrough-artifact`)

Generate calm, publication-grade, zero-dependency interactive HTML walkthroughs (`walkthrough.html` or self-contained directory bundles) built around a **sticky numbered step bar** and a **27% / 73% split-stage layout** that pairs concise narrative beats with a tabbed multi-state evidence stage and native `<dialog>` lightbox zoom.

## Choosing Between `editorial-report-artifact` and `interactive-state-walkthrough-artifact`

| Criterion | `editorial-report-artifact` | `interactive-state-walkthrough-artifact` |
| :--- | :--- | :--- |
| **Best for** | Dense benchmark ablations, mathematical formulations, multi-column experiment ledgers, claim-to-code matrices | Sequential UI/E2E trials, before/after state progressions, stereo audio + waveform tours, async executive demos |
| **Layout** | Single-column analytical ledger + 4-cell KPI strip + SVG node inspector | Sticky numbered step nav + 27% narrative/callout rail + 73% tabbed stage |
| **Prose budget** | Full multi-paragraph analysis and long code/formula blocks | Strict micro-prose: 2–3 sentences per beat + 1–2 sentence `WHAT TO NOTICE` callout |
| **Print / PDF** | Linear report pagination | `@media print` automatically expands all hidden tab frames with per-step page breaks |

Use both together for major campaigns: publish deep code and ablation tables in a Markdown field guide or `editorial-report-artifact`, and generate an `interactive-state-walkthrough-artifact` as the 60-second interactive companion tour.

## Reference, Asset & Script Files (Progressive Disclosure)

- [`assets/walkthrough-skeleton.html`](assets/walkthrough-skeleton.html) — Zero-CDN HTML5 starter with 4 selectable complementary editorial palettes (`ivory-teal`, `paper-cobalt`, `linen-terracotta`, `slate-indigo`, each with `prefers-color-scheme: dark` parity and a live masthead palette switcher), sticky scroll-spy nav, 27%/73% responsive grid, arrow-key accessible tab switcher, dual-channel stereo waveform player (live vertical tracking playhead, per-voice horizontal centerlines, click-to-seek, `Stereo / User (L) / Model (R)` playback modes, and `1x / 1.25x / 1.5x` speed), `#fragment` deep-linking, native `<dialog>` lightbox, `:focus-visible`, `prefers-reduced-motion`, and `@media print` expansion.
- [`references/design-and-brevity-rules.md`](references/design-and-brevity-rules.md) — Four complementary surface palettes, narrative word-count budgets, multimodal stage patterns (screenshot, inline SVG schematic, stereo `<audio>` + waveform with playhead and L/R playback modes, compact benchmark delta card), and accessibility/media rules.
- [`scripts/lint-walkthrough-artifact.py`](scripts/lint-walkthrough-artifact.py) — Post-generation verification linter checking step anchors, tab `aria-controls` wiring, `alt` + `loading="lazy"` attributes, zero external CDNs, narrative brevity, local asset resolution (`--check-assets`), uncompressed `.wav` warnings, and optional `--check-gitignored`.

---

## Workflow

### Step 1: Plan the Step Sequence & Media Budget

1. **Sequence 3–8 numbered steps** (`01`..`08`) representing distinct causal transitions or chapters.
2. **Assign 2–5 tabbed states per step** on the 73% right stage (for example: `Before | After | Telemetry`, or `Stereo Audio | Architecture | Benchmark Delta | Sample App`).
3. **Prefer data-driven generation** when paired with an existing experiment suite or reel manifest (such as `reel.json` or JSON trial summaries) so walkthrough prose never drifts from canonical metrics.
4. **Optimize media assets for web delivery:**
   - Use compressed `.webp`/`.png` screenshots and compressed `.m4a`/`.mp3` audio clips (avoid bundling raw multi-megabyte `.wav` files in web-hosted artifacts).
   - Set explicit `alt` text on every image and `loading="lazy"` on all images after the first visible frame.

### Step 2: Scaffold from `assets/walkthrough-skeleton.html`

Start from [`assets/walkthrough-skeleton.html`](assets/walkthrough-skeleton.html) and populate:

1. **Masthead (`<header class="masthead">`)**:
   - `.eyebrow`: `<PROJECT> / <CAMPAIGN OR EXPERIMENT> · <DATE> · <BUILD OR VERSION>`
   - `<h1>`: Concise, plain-English title (Georgia serif).
   - `p.lead`: 1–2 sentences explaining what the reader will step through and how to switch views or enlarge frames.
   - Optional `.masthead-links`: 1–3 concise text links to canonical articles, raw trial logs, or source repositories.
2. **Sticky Step Bar (`<nav class="step-nav" aria-label="Walkthrough steps">`)**:
   - Numbered pill links (`01`..`0N`) targeting `#step-1`..`#step-N`.
   - On narrow mobile viewports (`< 680px`), step numbers hide automatically so labels stay horizontally scrollable without wrapping.
3. **Split-Stage Sections (`<section class="step" id="step-N">`)**:
   - **Left 27% rail (`.step-copy`)**:
     - `.step-eyebrow`: `01 / 04 · CHAPTER LABEL`
     - `<h2>`: Short action-oriented heading (3–6 words).
     - **Body paragraph(s)**: Strictly **25–65 words** (2–3 crisp sentences in active voice). Never dump multi-line code listings or 8-column tables into the left rail.
     - `<aside class="notice">`: Teal left-bordered callout titled `WHAT TO NOTICE` or `WHAT TO LISTEN FOR` (**15–40 words** pointing directly to the visual or acoustic proof on the right).
   - **Right 73% stage (`.stage` with `[data-stage]`)**:
     - `.stage-bar`: Segmented view-switcher buttons (`aria-pressed="true|false"`, `aria-controls="fig-..."`) on the left, paired with a `⤢ Enlarge` button (`data-enlarge`) on the right for image/SVG frames.
     - `<figure class="frame" id="fig-..." [hidden]>`: Holds one focused evidence panel — a screenshot `<img>`, an inline `<svg>` schematic, a compact `<audio controls>` + waveform strip, or a scannable 2–4 card benchmark delta panel — plus a single-line `<figcaption>`.

### Step 3: Preserve Keyboard, Deep-Link & Print Ergonomics

Keep the vanilla JS controller from [`assets/walkthrough-skeleton.html`](assets/walkthrough-skeleton.html) intact:
- **Fragment deep-linking:** Opening `walkthrough.html#fig-step2-delta` automatically activates that hidden tab and scrolls smoothly to its parent section.
- **Keyboard tabbing:** Left/Right arrow keys move across view-switcher buttons within the active stage; Home/End jump to first/last view.
- **Lightbox (`<dialog class="lightbox">`):** `showModal()` opens the active image or SVG at up to `96vw × 90dvh`, closes on `Escape`, close button, or backdrop click, and supports Left/Right arrow keys to cycle through frames within the current step.
- **Print archival:** `@media print` unhides every `figure[hidden]` frame, hides interactive toolbars, and inserts clean page breaks between steps.

### Step 4: Run Automated Verification & Visual Screenshot Check

1. Run the verification linter before finishing:
   ```bash
   ./scripts/lint-walkthrough-artifact.py path/to/walkthrough.html --check-assets
   ```
   Pass `--check-gitignored` as well if the artifact is intended as a scratch/uncommitted bundle.
2. Render headless Chrome screenshots at both desktop (`1440×900`) and mobile (`390×844`) viewports and visually inspect them to confirm zero horizontal overflow, clean left/right vertical balance, readable contrast, and working lightbox rendering.

### Optional Temporary Preview Publishing

To share a completed walkthrough externally without granting repository access, follow the sibling [`artifact-preview-publisher`](../artifact-preview-publisher/SKILL.md) skill to run a privacy/asset scrub and publish an auto-expiring Firebase Hosting preview channel (`--expires 14d`).
