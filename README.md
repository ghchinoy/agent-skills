# Agent Skills & Plugins

Welcome to the `agent-skills` repository. This repository packages specialized expertise, procedural workflows, and task-specific capabilities according to two open standards:
- **[Agent Plugins Specification v1.0.0](https://agent-plugins.org)** — Distributable plugin packages bundled under `plugins/`.
- **[Agent Skills Specification](https://agentskills.io)** — Modular `SKILL.md` instruction sets providing on-demand expertise without polluting the model's immediate context window.

---

## Available Plugins & Skills

The repository is organized into 23 thematic plugins under `plugins/`:

### 1. 🎤 AI Pop (`plugins/ai-pop`)
*Virtual music artist production suite: lore planning, audio synthesis, visual design, and web player compilation.*
- **`ai-pop-producer`** (Primary Orchestrator): Coordinates sub-skills to generate artist profiles, album narratives, lyrics, cover art, track compositions, and web players.
- **`ai-pop-concept-planner`**: Drafts virtual artist backstories, mini-albums, theme-based color palettes, track metadata, and lyrics.
- **`ai-pop-audio-synthesizer`**: Composes high-fidelity music tracks via Google DeepMind Lyria.
- **`ai-pop-visual-designer`**: Generates cohesive album cover art and individual track illustrations using NanoBanana.
- **`ai-pop-compiler`**: Validates `artist.json` metadata, compiles TypeScript/Vite templates, and verifies static client builds using an embedded Go CLI scaffolder.
- **`ai-pop-publisher`**: Publishes compiled web player assets (`web/dist`) to a public hosting endpoint (Firebase Hosting or GCS static website bucket) and verifies liveness.

### 2. 🖥️ macOS HIG (`plugins/macos-hig`)
*macOS Human Interface Guidelines assistance and code reviewers.*
- **`macos-hig-foundations`**: Visual and accessibility foundations for macOS applications (macOS 26+ Liquid Glass, materials, semantic colors, Dark Mode, SF Pro/Mono typography, SF Symbols, VoiceOver, and Full Keyboard Access).
- **`macos-hig-layout`**: Guidelines for displays, ergonomics, multiple window states, and idiomatic SwiftUI `.windowResizability` limits.
- **`macos-hig-interaction`**: Guidelines for Menu Bar implementations (via SwiftUI `.commands`), Dock context menus, and high-precision inputs like `.onHover`.
- **`macos-hig-reviewer`**: Analyzes projects against Apple's Human Interface Guidelines, including custom `SwiftLint` rules to enforce macOS architectures.

### 3. 🩺 Beads Workflow (`plugins/beads-workflow`)
*Tools and workflows for the beads (`bd`) Dolt-powered issue tracking ecosystem.*
- **`bd-dolt-troubleshooter`**: Diagnoses and repairs `bd` issue-tracker problems (engine-mode mismatches, repo-ID errors, corrupt auto-backups, lock contention, hook-timeout stash-wipes, and schema version skew). Includes diagnostic and repair scripts.
- **`grill-with-beads`**: Grilling session that challenges your plan, sharpens work breakdown, and updates the `bd` issue tracker inline as decisions crystallise.
- **`swarm-with-beads`**: Configures, pre-flights, and orchestrates multi-wave Antigravity `/swarm` runs backed by Beads (`bd`) in Dolt server mode, enforcing unsandboxed `zsh`-safe `bd_repo` wrappers, `.beads/` single-writer hygiene, disjoint file ownership, Option A self-closing leaf tasks with a dedicated `verifier` gate, and prompt-timeout recovery. Includes a read-only pre-flight checker (`scripts/preflight_swarm_beads.sh`), drop-in templates (`references/brief-templates.md`), and operational playbooks (`references/operational-playbooks.md`).

### 4. 📚 Repository Authoring (`plugins/repo-authoring`)
*Repository management skills for technical writing, arXiv/Syntaxis academic preprints, editorial report artifacts, README generation, changelogs, and commit recaps.*
- **`make-readme`**: Creates, assesses, and improves `README.md` files against a weighted quality rubric or strict `standard-readme` spec compliance.
- **`technical-post-editorial`**: Edits technical blog posts to remove AI writing patterns while preserving the author's human voice.
- **`repository-change-recap`**: Generates structured weekly or custom timeframe commit recaps using `git log --stat` and per-repo categorization rules (`.gemini/recap-rules.md`).
- **`changelog-manager`**: Generates, updates, and curates `CHANGELOG.md` files adhering to Keep a Changelog v1.1.0 and Common Changelog specs.
- **`headless-fork-pr`**: Executes upstream issue creation, git fork synchronization (`upstream` vs `origin`), and PR submission in headless/sandbox environments using self-cleaning ephemeral GitHub SSH keys (`scripts/ephemeral-ssh-git.sh`).
- **`editorial-report-artifact`**: Authors standalone, zero-dependency HTML technical experiment records, benchmark ablations, and architecture briefings with warm editorial design tokens (`--ivory`/`--clay`/`--olive`), offline mathematical typography (`.math`), inline SVG schematics, interactive pipeline explorers, and automated LaTeX/Markdown bleed linting (`scripts/lint-html-artifact.py`).
- **`node-security-audit`**: Audits and remediates Node.js runtime, npm/pnpm/yarn dependency, and GitHub Actions supply-chain vulnerabilities across local and remote GitHub repositories while preserving exact-pin test suites (`scripts/discover-node-repos.sh`, `scripts/scan-remote-repos.mjs`, `scripts/audit-repo.mjs`).
- **`go-security-audit`**: Audits and upgrades Go modules (`go.mod`/`go.sum`), triages `govulncheck` call-graph vs. module-level vulnerabilities, and verifies `Dockerfile` Go toolchain alignment, OS package security patching, and `.gcloudignore` hygiene (`scripts/audit-go-repo.mjs`).
- **`python-security-audit`**: Audits Python dependencies, lockfiles, and container runtimes via isolated `uvx pip-audit`, verifies `Dockerfile` ↔ CI ↔ `pyproject.toml` Python version parity, enforces `uv`-derived requirements provenance, and checks `.dockerignore`/`.gcloudignore` and Buildx container hygiene (`scripts/audit-python-repo.sh`).
- **`app-security-hardening`**: Audits web applications, API backends, and cloud control planes for application-layer trust-boundary and behavioral invariants (fail-closed auth defaults, cloud dev-bypass guards, cryptographic proxy JWT verification, read-only impersonation, CWE-863 lifecycle revocation symmetry, and transport-level testing).
- **`frontend-resilience-a11y`**: Audits React/Vite/TypeScript SPAs and web dashboards for async race conditions (`AbortController` and sequence guards), stale-state mutation safety, hardened `fetch` JSON/204 handling, React `ErrorBoundary` recovery, write-only modal secret cleanup, and WCAG 2.2 Level A/AA accessibility primitives.
- **`repo-health-audit`**: Polyglot orchestrator for holistic repository code health, security, and dependency upgrade passes across Go, Node/TypeScript, Python, Swift/macOS, Rust, Dockerfiles, and GitHub Actions. Auto-detects stacks, lockstep version markers, git sync/dirty state, and `--outdated` dependency freshness (`scripts/detect-stack.mjs`), delegates to specialist audit/readability skills, triages P0/P1/P2 upgrades, and choreographs safe releases and Before/After scorecards.
- **`arxiv-preprint-authoring`**: Outlines, writes, packages, and deterministically validates arXiv-style academic preprints (`paper.md`, `@preview/arkheion:0.1.2` `paper.typ`, `data/*.csv`, and semantic Luminous Graphviz `.dot` diagrams) following the `arXiv:2610.28380` empirical narrative blueprint and Syntaxis house-style clarity rules (`scripts/validate_preprint.py`).
- **`oss-contribution-audit`**: Read-only GitHub open-source contribution auditor powered by `gh api graphql` (`scripts/audit-contributions.mjs`) with four composable modes: open upstream PR/issue status triage (conflicts, CI, reviews, last commenter), fork and dangling branch hygiene (un-PR'd commits, empty branches, squash-merge cross-referencing, cleanup candidates), fuzzy discovery across PRs/issues/forks/stars, and public/private contribution impact ledgers.

### 5. 🛡️ MCP Security (`plugins/mcp-security`)
*Security auditing for MCP servers (RCE, STDIO injection, supply chain) and for GitHub Actions workflows that run Gemini CLI (untrusted-input routing, tool allowlists, credential exposure).*
- **`mcp-auditor`**: Audits local MCP server configurations (Gemini CLI, Claude Desktop, Cursor) and custom-built MCP servers for Remote Command Execution (RCE) and STDIO transport injection as detailed in the OX Security Advisory. *(Includes sample reports in `references/`)*.
- **`geminicli-github-action-review`**: Reviews and hardens GitHub Actions workflows that run Gemini CLI (`google-github-actions/run-gemini-cli`) against prompt injection from untrusted issue/comment/PR text, ungated dispatch routing, ineffective (legacy `coreTools`) tool allowlists, subagent bypass, and over-privileged GCP/GitHub credentials. *(Includes a static workflow scanner, a run-history scanner, a routing regression-test template, and an anonymized case study)*.

### 6. ⚙️ Agent-Aware CLI (`plugins/agent-aware-cli`)
*Best practices for CLI tools optimized for both human users and AI agents.*
- **`agent-aware-cli`**: Architecture guide covering Cobra/Viper in Go, machine-readable output formats, structured error codes, and flag conventions that AI agents can parse reliably.

### 7. 🔌 Agent Plugin Authoring (`plugins/agent-plugin-authoring`)
*Authoring, migration, and linting tools for packaging Agent Skills into Agent Plugins v1.0.0 specification packages.*
- **`skills-to-plugins`**: Audits flat skills repositories for conformance debt, groups co-dependent skills, generates `plugin.json` and `.claude-plugin/marketplace.json` manifests, and enforces spec containment rules. Includes audit, validation, and template assets.

### 8. 📖 OKF Authoring (`plugins/okf-authoring`)
*OKF v0.2-to-v0.3 migration readiness assessment (`okf-migrate`) for Open Knowledge Format bundles and tooling, plus deprecated v0.2 `okf-author` and `okf-validate` skills. For authoring, validating, and consuming OKF v0.3 bundles, prefer the official upstream [`okf-generate`](https://github.com/open-knowledge-format/open-knowledge-format/tree/main/skills/okf-generate) and [`okf-consume`](https://github.com/open-knowledge-format/open-knowledge-format/tree/main/skills/okf-consume) skills from [`open-knowledge-format/open-knowledge-format`](https://github.com/open-knowledge-format/open-knowledge-format).*
- **`okf-migrate`** *(Primary active skill)*: Read-only OKF v0.1/v0.2 → v0.3 migration readiness assessor for bundles, tooling codebases (including polyglot companion packages and derived SQL views), protobuf/API schemas, and skills. Produces severity-tiered `P0`/`P1`/`P2` findings with `file:line` evidence, a Hard Decisions Register, and a dependency-ordered phased migration plan. Includes a zero-dependency bundle scanner (`scripts/assess_bundle.py`, with `--fail-on p0|p1` reassessment gating), unit tests (`scripts/test_assess_bundle.py`), and a normative delta checklist (`references/v0.2-to-v0.3-checklist.md`).
- **`okf-author`** *(Deprecated — prefer upstream `okf-generate` for v0.3)*: Legacy OKF v0.2 hand-authoring skill retained for v0.2 reference and example-bundle fixtures.
- **`okf-validate`** *(Deprecated — prefer upstream `okf-generate` for v0.3)*: Legacy OKF v0.2 §11 conformance advisory checker retained for v0.2 reference. For v0.3 spec conformance use upstream `okf-generate` (`validate.py --strict`); for CI governance gates (minimum trust tiers, staleness/orphan exit gates, Protobuf round-trips) layer `binder review --strict` and `okf-proto export`.

### 9. ⚖️ Automation Governance (`plugins/automation-governance`)
*Frameworks and tooling for evaluating AI automation readiness (Google DeepMind Intelligent AI Delegation) and auditing AI agents against W3C User Agent fiduciary duties (Protection, Honesty, Loyalty).*
- **`automation-readiness`**: Evaluates candidates against Google DeepMind's *Intelligent AI Delegation* framework (arXiv:2602.11865) using an 11-axis diagnostic scorecard, hard gate veto overrides, 4 automation tiers (Full Autonomy, Monitored, HITL, Human-Led), and an operational guardrail matrix. Includes scoring engine (`scripts/score.py`), scorecard rubric, and comprehensive framework reference.
- **`user-agent-duties`**: Evaluates AI agents, coding harnesses, MCP integrations, and web-connected applications against the [W3C TAG User Agents specification](https://www.w3.org/TR/user-agents/) across 12 diagnostic axes under the three W3C fiduciary duties (**Protection § 3.1**, **Honesty § 3.2**, and **Loyalty § 3.3**) and 5 hard gates. Includes live W3C specification update checker and deterministic scoring engine (`scripts/score_agent.py`), scorecard rubric, and W3C reference guide (`references/W3C_USER_AGENTS.md`).

### 10. ☁️ GCP Management (`plugins/gcp-management`)
*Google Cloud Platform & Firebase portfolio assessment, itemized BigQuery cost analysis, quota governance, and project consolidation.*
- **`gcp-project-assessment`**: Audits and categorizes 60+ GCP/Firebase projects across billing links, active compute, 30-day Cloud Logging traffic, BigQuery billing export spend, and Firebase assets. Produces structured Markdown reports with Mermaid cost diagrams. Includes parallelized audit script (`scripts/audit_portfolio.py`) and SQL queries (`references/billing-export-queries.sql`).
- **`gcp-quota-governance`**: Analyzes API spend velocity (e.g. Vertex AI frontier Claude & Gemini models) and establishes enforceable hard request/token quotas, Cloud Run scaling caps, and event-driven automated billing circuit breakers. Includes quota inspector script (`scripts/inspect_quotas.py`), capping reference guide, and circuit breaker architecture.
- **`gcp-project-consolidation`**: Guides the identification, cleanup, and consolidation of duplicate environments, orphaned persistent disks on terminated VMs, unattached static IPs, deletion lien removals, and safe project retirement. Includes decommissioning checklists and orphaned resource playbooks.
- **`gcp-cloud-run-audit`**: Sweeps and audits deployed Cloud Run services and jobs across all GCP projects for public unauthenticated exposure (`allUsers` vs IAP), container image age and runtime CVE posture, idle `minScale`/GPU cost leaks, default service account usage, and literal secret env vars (`scripts/audit_cloud_run_fleet.py`).

### 11. 🐹 Go Readability (`plugins/go-readability`)
*Modern Go and Google readability standards, style guidelines, code review checklists, and testing patterns.*
- **`go-readability`**: Write and review Go code to meet modern Go and Google readability standards. Covers style, naming, error handling, testing, documentation, package design, linting, mentor feedback, and CLI checklists. Includes 7 deep-dive reference guides and before/after review examples.

### 12. 🏎️ macOS Performance (`plugins/macos-performance`)
*macOS/SwiftUI application performance assessment for launch responsiveness and runtime smoothness.*
- **`quick-bounce-assessor`**: Assesses first-frame ("quick bounce") readiness by finding synchronous main-actor I/O on the launch path, Swift strict-concurrency posture, view-model vs business-logic separation, and steady-state render budget (high-frequency `@Published` timers, per-body allocations). Produces a PASS/WARNING/FAIL report with `file:line` evidence and phased fixes. Includes a read-only heuristic scanner (`scripts/scan_launch_path.sh`) and an anti-pattern catalog (`references/PERF_CATALOG.md`).

### 13. 🎨 Brand Identity (`plugins/brand-identity`)
*Brand identity extraction, DESIGN.md design system synthesis, and brand-consistent image generation.*
- **`brand-extractor`**: Crawls target websites, captures high-fidelity viewport/full-page screenshots, extracts computed CSS styles and `:root` custom properties, and synthesizes structured Brand DNA and a Google Labs `DESIGN.md` Alpha specification. Includes extraction script (`scripts/extract_brand_dna.py`) and validator (`scripts/validate_design_md.py`).
- **`brand-image-generator`**: Translates `DESIGN.md` specifications and Brand DNA into evocative, style-adherent prompts and coordinates generative AI image creation. Includes prompt formatter (`scripts/format_image_prompt.py`), prompt recipes, and crafting guide.

### 14. 🛡️ C2PA Inspector (`plugins/c2pa-inspector`)
*C2PA Content Credentials inspection, cryptographic verification, and batch auditing.*
- **`c2pa-inspect`**: Audits single media assets, batches, or directories for C2PA Content Credentials, cryptographic signatures, provenance assertions, AI generation metadata, and digital tampering. Built on Google Credentio via `ghchinoy/credentio-contributions` and `ghchinoy/credentialctl` with a tri-tier engine (`credentialctl` CLI -> native `libcredentio_c` via stdlib `ctypes` -> `UNVERIFIED` pure-Python container heuristic fallback). Includes inspector CLI (`scripts/inspect_c2pa.py`), prebuilt native library fetcher (`scripts/fetch_native_lib.sh`), unit tests (`scripts/test_inspect_c2pa.py`), C2PA specification guides, and sample fixtures.

### 15. 🚀 Scion Platform (`plugins/scion-platform`)
*Scion platform administration, Hub authorization diagnostics, zero-downtime agent token re-minting, fleet model assessment, live model patching, and server lifecycle operations.*
- **`scion-hub-admin`**: Diagnoses Scion Hosted Hub AK1 authorization denials (`403 Forbidden`, `CanDelegate`, missing scopes) and broker quota ceilings (`429 Too Many Requests`, `max_agents_per_broker`), inspects role definitions and delegation ceilings, executes zero-downtime agent token re-minting (`reset-auth`) across running containers, orchestrates Hub server upgrades, and provides comprehensive subsystem and per-project health & metrics reporting. Includes diagnostic triage script (`scripts/hub-authz-triage.sh`), hot-injection token resetter (`scripts/hub-reset-auth.sh`), quota ceiling manager (`scripts/hub-quota-manage.sh`), server upgrade runner (`scripts/hub-rebuild-server.sh`), and health/metrics reporter (`scripts/hub-health-report.sh`).
- **`scion-agent-models`**: Audits fleet model and Vertex AI region (`global`) configurations across Hub projects, detects static environment overrides (`ANTHROPIC_MODEL`) and unpinned fallback drift, and live-switches running agent models (`PATCH` or live `/model` with optional `--restart-containers`). Includes fleet auditing script (`scripts/hub-model-audit.sh`) and live-switching CLI (`scripts/hub-model-patch.sh`).
- **`scion-hub-setup`**: Bootstraps, upgrades, and reconciles self-hosted Scion Hub deployments on GCE, including clean database resets, selective container image builds (`claude`, `antigravity`, `opencode`), headless `super-admin` JWT derivation, Vertex AI `global` region configuration, broker quota ceilings, and global `agent-team` template imports. Includes idempotent reconciler (`scripts/hub-reconcile.py`).

### 16. 🐍 Python Readability (`plugins/python-readability`)
*Google and modern Python readability standards, Ruff/Mypy linter automation, and code review checklists.*
- **`python-readability`**: Write, review, and refactor Python code to meet Google Python Style Guide standards, covering naming, imports, docstrings, typing, testing, and automated `pyproject.toml` linter configuration (`scripts/setup-linters.py`).

### 17. 💎 Lustrous Design System (`plugins/lustrous-lit`)
*Lustrous Design System (`@ghchinoy/lustrous-lit`) for Lit 3 and Web Components: UI composition, token and theme architecture, custom-element authoring, and automated CSP, token, and WCAG 2.1 AA review.*
- **`lustrous-lit`**: Composes accessible, responsive interfaces with `@ghchinoy/lustrous-lit` primitives, `ElementInternals` form controls, top-layer overlays, keyboard shortcuts, icons, and `--lustrous-*` tokens. Includes theming/responsive/framework reference guides, starter templates, and CLI API inspector (`scripts/lookup-lustrous.mjs`).
- **`lustrous-component-author`**: Extends `LustrousElement` with CSP-safe `--_lustrous-*` CSSOM styling, `ElementInternals` form-associated lifecycles, top-layer Popover/`<dialog>` safeguards, `@lit-labs/ssr` safety, and `forced-colors` + RTL support. Includes engineering pitfall recipes and component scaffolds.
- **`lustrous-reviewer`**: Audits templates, stylesheets, and custom elements against strict `style-src 'self'` CSP, `--lustrous-*` token validity, registered icon names, overlay/SSR safety, and WCAG 2.1 AA accessibility (`scripts/audit-lustrous.mjs`).

### 18. 📋 OSCAL Compliance (`plugins/oscal-compliance`)
*OSCAL compliance-as-code analysis and review suite for NIST SP 800-53 Rev 5, NIST AI RMF, and canonical `usnistgov/oscal-content` workflows. Complements (and defers OSCAL artifact authoring/generation to) CNCF OSCAL Compass [`oscal-compass/agentic-agile-authoring`](https://github.com/oscal-compass/agentic-agile-authoring).*
- **`oscal-assess`**: Evaluates software applications, cloud services, and IaC repositories for NIST OSCAL applicability, classifies deployment archetypes (Component Definition vs. SSP vs. Assessment Results vs. Catalog/Profile), maps code/IaC/CI tests to NIST SP 800-53 Rev 5 and NIST AI RMF controls with `file:line` evidence, delineates shared-responsibility boundaries, and outputs a phased adoption plan. Includes spec/`usnistgov/oscal-content` index, control-mapping guide, and assessment report template.
- **`oscal-review`**: Reviews and lints existing NIST OSCAL documents (JSON, YAML, XML) across all models including `mapping-collection`, combining a bundled zero-dependency structural/drift pre-flight linter (`scripts/lint_oscal.py`), prompt-injection input guardrails, and `Control → Rule → Check` traceability checks with installation and usage playbooks for `oscal-cli`, `compliance-trestle` (CLI + optional `compliance-trestle-mcp`), `go-oscal`, `lula`, and direct NIST JSON Schema validation.

### 19. 📐 Go Formal Verification (`plugins/go-formal-verification`)
*Formal verification of Go packages in Lean 4 via `go2lean`: preflight dependency audits, `//lean:` contract authoring, `GoM` monad proof completion with optional `lean-lsp-mcp` integration, and zero-sorry verification gates.*
- **`go2lean-verify`**: Guides end-to-end formal verification of Go packages in Lean 4 across both `kitproj/go2lean` (`//lean:` contracts, `Verify/Gen/` & `Verify/Proofs/`, `go_verify`/`vcgen`) and `fooexec/go2lean` (`run`/`explore` panic, overflow, and concurrency checks), with a bundled `mcp.json` (`lean-lsp-mcp` over `stdio`), a zero-dependency preflight & `go2lean needs` scanner (`scripts/preflight_go2lean.sh`), and a contract/monad reference (`references/CONTRACTS.md`).

### 20. 🧵 Stitch Loop (`plugins/stitch-loop`)
*Orchestrates human + coding-agent collaboration with Google Stitch Loop workspaces: repo pinning (`.stitch.json`), upfront workspace guardrail skills and solution spec patching, insight triage and wave planning, full-diff batch PR review and conflict-safe landing, branch hygiene, and CLI feedback.*
- **`stitch-loop-workflow`**: End-to-end playbook for working with Google Stitch Loop across GitHub repositories — workspace discovery and `.stitch.json` pinning, consolidated `<repo>-guardrails` workspace skills (`references/workspace-guardrails-template.md`), solution `specMarkdown` patching, insight triage (`stitch_dismiss`), conflict-minimized wave ordering, untruncated batch PR review and symbol-safe merging (`references/pr-review-and-landing-playbook.md`), stale branch cleanup, and `stitch feedback`.

### 21. 🖼️ Visual Design (`plugins/visual-design`)
*Cross-platform visual composition, design language coherence, and UI pattern assessment: evaluates spatial pane budgets, single-source control placement, surface restraint, typography measure, destructive-action isolation, and pixel-grounded screenshot audits.*
- **`design-composition-assessor`**: Assesses visual composition (`C1`–`C8`), design-language coherence, spatial pane budgets, surface hierarchy, and UI pattern selection across desktop and web applications using code, `DESIGN.md` tokens, and rendered screenshots (`scripts/audit_screenshot_metrics.py`).

### 22. 🦋 Flutter UI Craft (`plugins/flutter-ui-craft`)
*Flutter UI craft, WCAG 2.1 AA accessibility, and desktop HIG suite grounded in the 3-layer Flutter design canon (Material Design 3 Adaptive, `docs.flutter.dev` accessibility/adaptive guidelines, and platform-native HIGs for macOS/`macos_ui`, Windows/`fluent_ui`, and Linux/`yaru`). Complements official `flutter/agent-plugins`, `dart-lang/skills`, and `dart mcp-server`.*
- **`flutter-foundations`**: Visual, theming, adaptive window-size layout, typography, and accessibility foundations (`ColorScheme`/`ThemeExtension`/`CupertinoDynamicColor` WCAG AA pairs, tabular numerals, duplicate-free `Semantics`, Reduce Motion, High Contrast, and Full Keyboard Access).
- **`flutter-desktop-hig`**: Cross-platform desktop HIG ergonomics covering macOS `PlatformMenuBar` parity (active `Edit` text intents + zero-rebuild-storm `ValueNotifier` scoping), `MainMenu.xib` (`Settings…`, `minSize <= 800pt`), `macos_ui`/`fluent_ui`/`yaru` patterns, keyboard focus, and precision pointer/context menus.
- **`flutter-ui-reviewer`**: 3-tier Flutter UI & accessibility compliance reviewer combining a zero-dep Dart/XIB/`.app` static scanner (`scripts/audit_flutter_ui.py`), WCAG/M3/HIG contrast calculator with Flutter `0xAARRGGBB` support (`scripts/check_contrast.py`), strict `dart analyze` + optional `dcm`, live `dart mcp-server` runtime inspection, and a drop-in headless `WidgetTester` oracle (`assets/ui_oracle_test.dart`).
- **`flutter-macos-release`**: macOS release, inside-out Developer ID code signing (never `--deep`), Apple `notarytool` + `stapler` notarization, drag-and-drop DMG packaging, portable helper/daemon dylib bundling (`Contents/Helpers/` + `otool -L` gate), AMFI-safe local symlink deployment, and Release Please automation (`scripts/audit_macos_release.py`).

### 23. ⚡ Flutter Performance (`plugins/flutter-performance`)
*Flutter and Dart launch-time, steady-state frame-budget (60Hz/120Hz), rebuild blast-radius, and memory-leak assessment. Complements official `flutter/agent-plugins`, `dart-lang/skills`, `dart mcp-server`, and `leak_tracker_flutter_testing`.*
- **`flutter-jank-assessor`**: 3-tier performance reviewer finding synchronous I/O in `main()`/`build()`, root `ListenableBuilder` rebuild storms, eager `SingleChildScrollView`+`Column` lists, Impeller/`saveLayer()` raster hot loops, undisposed `State` controllers, and missing strict analyzer checks. Pairs a zero-dep Python scanner (`scripts/audit_flutter_perf.py`), headless `--profile --trace-startup` & `timeline_summary.json` tracer (`scripts/profile_flutter_trace.sh`), and `StartupTimeline.dart` instrumentation with `dart mcp-server` profiling, `leak_tracker_flutter_testing`, and `integration_test` frame-budget oracles (`assets/perf_oracle_test.dart`).

---

## Installation & Usage

### Using via OpenCode

Register the local `plugins/` directory in `~/.config/opencode/opencode.jsonc` so OpenCode discovers all skills across every project with live reload:

```bash
git clone https://github.com/ghchinoy/agent-skills.git ~/projects/agent-skills
```

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "skills": [
    "~/projects/agent-skills/plugins"
  ]
}
```

Then invoke any skill by ID in your prompt (for example, `@go-security-audit`, `@node-security-audit`, `@go-readability`, `@agent-aware-cli`, or `@user-agent-duties`), or vendor a specific skill into a project's `.opencode/skills/` directory:

```bash
mkdir -p .opencode/skills
cp -R ~/projects/agent-skills/plugins/repo-authoring/skills/go-security-audit .opencode/skills/
```

### Installing via Open Agent Skills CLI (`npx skills`)

The [Open Agent Skills CLI](https://github.com/vercel-labs/skills) works natively with this repository via `.claude-plugin/marketplace.json`:

```bash
# List available skills in the repository
npx skills add ghchinoy/agent-skills --list

# Install a specific skill (e.g., mcp-auditor)
npx skills add ghchinoy/agent-skills --skill mcp-auditor

# Install all skills to your project
npx skills add ghchinoy/agent-skills --all
```

### Using via Gemini CLI

```bash
# Install a specific skill directly from GitHub
gemini skills install ghchinoy/agent-skills --path plugins/beads-workflow/skills/bd-dolt-troubleshooter

# Clone and link locally
git clone https://github.com/ghchinoy/agent-skills.git
gemini skills link ./agent-skills/plugins/beads-workflow/skills/bd-dolt-troubleshooter
```

### Using via Antigravity (`agy` CLI & Desktop App)

Register the local `plugins/` directory in `~/.gemini/config/plugins.json` (the shared global config directory read by **both `agy` CLI and the Antigravity desktop app**) using an **absolute path** so all plugins and future additions load live from source with no copy or sync step:

```bash
git clone https://github.com/ghchinoy/agent-skills.git ~/projects/agent-skills
```

```json
{
  "entries": [
    {
      "path": "/absolute/path/to/agent-skills/plugins"
    }
  ]
}
```

> **Notes:**
> - Use an **absolute path** in `~/.gemini/config/plugins.json` (tilde `~/` expansion is not applied by runtime discovery).
> - **Syncing updates:** With `plugins.json` or symlinks, no separate sync command is needed — run `git pull` and start a new session (or run `agy server restart` if a shared `agy` server is active) to pick up updated skills and newly added plugins automatically. Only static copies created with `agy plugin install` require re-running `agy plugin install` after updates.
> - `agy plugin list` only lists plugins located directly inside `~/.gemini/config/plugins/`. If you want per-plugin CLI/UI management (`agy plugin list` / `enable` / `disable`) for a single plugin, install or symlink it directly:

```bash
# Install a single plugin globally (copied into ~/.gemini/config/plugins/)
agy plugin install ./plugins/repo-authoring

# Or symlink a single plugin for live edits + `agy plugin list` visibility
ln -s /absolute/path/to/agent-skills/plugins/repo-authoring ~/.gemini/config/plugins/repo-authoring

# Project scope: commit `.agents/plugins.json` or copy a specific skill into `.agents/skills/`
mkdir -p .agents/skills
cp -R plugins/repo-authoring/skills/go-security-audit .agents/skills/
```

See the official [Antigravity Plugins](https://antigravity.google/docs/plugins) and [Antigravity Skills](https://antigravity.google/docs/skills) documentation for plugin anatomy, progressive disclosure, and `/<skill-name>` invocation.

---

## Repository Validation

To run local validation across all plugin manifests (`plugin.json`), skill frontmatter (`SKILL.md`), executable script bits, and marketplace indexing:

```bash
./scripts/validate-plugins.sh
```

---

## License

This repository is licensed under the [Apache License 2.0](LICENSE).
