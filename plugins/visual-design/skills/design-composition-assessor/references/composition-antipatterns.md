# Visual Composition Anti-Patterns (`C1`–`C8`)

Empirically observed visual failure modes that repeatedly slip past `0 FAIL / 0 WARN` static platform linters.

---

## C1 — Default-Open Inspector / Multi-Pane Crowding
- **Symptom:** App opens at `1200×760` with Sidebar + List + Detail + Trailing Inspector all visible simultaneously, squeezing the primary document editor to `~35–42` characters per line or truncating every row of a log/table stream horizontally.
- **Why Linters Miss It:** Every pane uses valid split-view and `.inspector` APIs.
- **Fix & Restraint Rule:** Default trailing inspectors **closed** (`@State private var showInspector = false`) whenever the primary canvas displays wide tables, live streams, or multi-column forms. Reserve default-open inspectors for visual canvas editors (design tools, photo/CAD) where selection properties are the primary task.

## C2 — Control & Telemetry Duplication (Split-Truth Chrome)
- **Symptom:** The same filter (e.g., Severity) or live counter (e.g., event rate / item count) appears in 3–4 regions simultaneously (sidebar, toolbar, sub-header bar, and inspector) — sometimes showing slightly different numbers (`41 ev/s` in toolbar vs. `Streaming 40 Hz` in sub-header).
- **Why Linters Miss It:** Each control is individually accessible and styled semantically.
- **Fix & Restraint Rule:** Enforce a **single canonical home** per control:
  - Global scope/navigation → Sidebar
  - View-level filtering/search & primary actions → Unified Toolbar
  - Passive live telemetry → One quiet status area (toolbar `.status` or bottom status bar, never both)
  - Selection-specific metadata → Collapsible Inspector (do not repeat the exact same 4 fields in the detail header *and* an open inspector).

## C3 — Boxed Document Surfaces & Floating Chrome Collisions
- **Symptom:** Wrapping a primary text editor inside a heavy bordered rounded-rectangle box (creating a stark near-black well in Dark Mode), nesting cards inside cards, or floating a translucent/glass action bar over scrolling metadata in a narrow pane.
- **Why Linters Miss It:** Uses semantic colors and valid material modifiers.
- **Fix & Restraint Rule:** Keep primary document/reading surfaces seamless and edge-to-edge within their pane margins. Never float glass/translucent pill bars over scrolling content inside narrow detail panes (`< 420pt` wide); promote persistent actions to the unified toolbar or a clean non-overlapping header/footer bar.

## C4 — Ragged Icon Alignment & Verbose Metadata Crowding
- **Symptom:** Variable-width inline icons placed directly before row titles cause titles to zig-zag horizontally down a list; verbose timestamps (`Dec 22, 2026 at 8:21 AM`) force location/category subtitles to truncate (`Creek Be...`) or wrap detail headers onto two lines; padded ASCII brackets (`[cache.l2     ]`) waste horizontal table width.
- **Fix & Restraint Rule:** Wrap leading row icons in a fixed-width alignment frame (e.g., `width: 18–20pt`, centered) so all titles lock to one crisp vertical rail. Use concise relative/short timestamps in compact lists and reserve full ISO/year timestamps for detail metadata or tooltips. Apply `.monospacedDigit()` / `font-variant-numeric: tabular-nums` to all live counters and time columns.

## C5 — Destructive Action Adjacency & Imbalanced Toolbar Weight
- **Symptom:** Frequent safe controls (`Pause`, `Refresh`, `Export`) share the exact same capsule or adjacent slot as destructive actions (`Trash`, `Clear All`, `Delete`), or an unlabeled faint outline icon sits beside a heavy solid icon / text pill.
- **Fix & Restraint Rule:** Separate destructive actions into their own toolbar group or trailing overflow menu with explicit confirmation when clearing live buffers. Keep sibling icons in a toolbar group visually consistent in stroke weight, symbol scale, and labeling strategy.

## C6 — Flat Pure-Black Dark Mode & Un-Dimmed Inactive Chrome
- **Symptom:** Dark Mode renders primary surfaces as harsh `#000000` with flat contrast, full-line saturated orange/yellow warning text sits on bright white backgrounds with poor legibility, or outlined accent pills stay bright orange/blue when the window loses focus (`03_inactive_window`).
- **Fix & Restraint Rule:** Use layered dark elevation (`base < surface < elevated`, never `#000000` content wells unless explicitly styled for OLED media). Keep body/log text in primary semantic foreground and carry severity via a crisp compact badge combining color + distinct geometric icon/text. Respect window active state so custom colored strokes/pills dim naturally when unfocused.

## C7 — Unprotected Pills & Horizontal Scrollbar Collisions
- **Symptom:** Status pills wrap vertically letter-by-letter (`E/r/r/o/r`, `Pi/nn/ed`), toolbar buttons collapse to illegible stubs (`Un..., Co..., Expo...`), or an unexpected horizontal scrollbar overlays the bottom visible row of a table.
- **Fix & Restraint Rule:** Protect compact pills and status badges against vertical wrapping (`fixedSize(horizontal: true, vertical: false)` / `white-space: nowrap`), size table columns so the primary message column stays visible at default opening width without horizontal scrolling, and test at half-screen tile width.

## C8 — Mixed Design Idioms
- **Symptom:** Desktop applications retaining mobile bottom tab bars, full-width pill CTAs, oversized touch padding wasting half a 1200px canvas, or ignoring tokens declared in `DESIGN.md`.
- **Fix & Restraint Rule:** Commit cleanly to one governing design language per target surface (Apple macOS HIG for native desktop, `DESIGN.md` / Lustrous for web) and verify every screen against that language's density, spacing, and elevation scales.
