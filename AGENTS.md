<!-- headroom:rtk-instructions -->
# RTK (Rust Token Killer) - Token-Optimized Commands

When running shell commands, **always prefix with `rtk`**. This reduces context
usage by 60-90% with zero behavior change. If rtk has no filter for a command,
it passes through unchanged — so it is always safe to use.

## Key Commands
```bash
# Git (59-80% savings)
rtk git status          rtk git diff            rtk git log

# Files & Search (60-75% savings)
rtk ls <path>           rtk read <file>         rtk grep <pattern>
rtk find <pattern>      rtk diff <file>

# Test (90-99% savings) — shows failures only
rtk pytest tests/       rtk cargo test          rtk test <cmd>

# Build & Lint (80-90% savings) — shows errors only
rtk tsc                 rtk lint                rtk cargo build
rtk prettier --check    rtk mypy                rtk ruff check

# Analysis (70-90% savings)
rtk err <cmd>           rtk log <file>          rtk json <file>
rtk summary <cmd>       rtk deps                rtk env

# GitHub (26-87% savings)
rtk gh pr view <n>      rtk gh run list         rtk gh issue list

# Infrastructure (85% savings)
rtk docker ps           rtk kubectl get         rtk docker logs <c>

# Package managers (70-90% savings)
rtk pip list            rtk pnpm install        rtk npm run <script>
```

## Rules
- In command chains, prefix each segment: `rtk git add . && rtk git commit -m "msg"`
- For debugging, use raw command without rtk prefix
<!-- /headroom:rtk-instructions -->

# Docs Site Maintenance & Test Suite Guardrails

The Astro Starlight documentation site (`site/`) enforces exact population invariants across its test suites (`site/tests/`).

## 1. Dynamic Population Invariants & Relational Testing

The test suite uses **dynamic relational invariants** rather than fragile hardcoded scalar counts:
- **Routes & Content Pages**: Derived dynamically via `sourceRoutes()` from `marketplace.json` and the `plugins/` tree, verified against `distContentPages()`.
- **Resources (References, Scripts, Assets)**: Verified group-by-group bidirectionally against disk (`assert.deepEqual(tally(shown), tally(disk))`).
- **Links & In-Page Anchors**: Verified relationally against parsed files and routes, eliminating manual count updates when content is added or modified.

Adding a plugin, skill, script, or reference now passes the static tests automatically without requiring manual edits across test files.

## 2. Authoring Guardrails (Preventing Unnecessary Advisory & Test Drift)

- **Plugin root manifests & `mcp.json` containment (Agent Plugins v1.0.0)**:
  - Place `plugin.json` and optional `mcp.json` directly at `plugins/<plugin-name>/` (never under `.claude-plugin/` or `.mcp.json`; `.claude-plugin/` is only for the repository-root `marketplace.json`). Both `$schema` fields must match `1.0.0` (`plugin.schema.json` / `mcp.schema.json`), and `./scripts/validate-plugins.sh` validates both.
  - Per Agent Plugins v1.0.0 §7.2.1, `stdio` MCP servers without an explicit `cwd` run from `${PLUGIN_ROOT}`, **not** the user's open repository. Never pass workspace-relative `./...` paths inside a plugin's `mcp.json` `args` — use servers that auto-infer project roots from tool file paths (e.g., `uvx lean-lsp-mcp` over `stdio`), use `${PLUGIN_ROOT}`/`${PLUGIN_DATA}`, or document project-local configs in `SKILL.md`.
- **Keep `description` byte-identical between `plugin.json` and `.claude-plugin/marketplace.json`**:
  The `[I1]` advisory (`two competing descriptions for "<plugin>"`) only fires when `plugin.json` and `marketplace.json` differ. Using the exact same string in both files prevents new `[I1]` advisories and keeps the baseline count in `site/tests/build-e2e.test.mjs` unchanged.
- **Avoid new `[D2]`, `[I3]`, and `[I4]` advisories in `SKILL.md`**:
  - Keep `SKILL.md` at or under **500 lines** (`[D2]`; move deep references into `references/`).
  - Keep `SKILL.md` `metadata.version` matching `plugin.json`'s `version` (`[I3]`).
  - Mention every file under `references/`, `scripts/`, and `assets/` by filename inside `SKILL.md` so no new `[I4]` undescribed-resource advisory shifts the exact orphan assertion in `site/tests/advisories.test.mjs`.
- **Inline backtick dead-pointer (`[D4]`) rule in `SKILL.md`**:
  The loader's `adviseDeadPointers` (`[D4]`) rule treats any inline backtick code span (` `...` `) starting with `scripts/`, `references/`, or `assets/` as a literal file path on disk.
  - **DO NOT** put CLI arguments inside a bare inline span (e.g., `` `scripts/my-tool.sh --flag` `` will fail `[D4]`).
  - **DO** prefix inline CLI invocations with `./` (e.g., `` `./scripts/my-tool.sh --flag` ``) or place them in fenced ` ```bash ` code blocks, reserving bare `` `scripts/my-tool.sh` `` spans for referring to the file itself.
- **Executable permissions (`+x`) on all skill scripts**:
  `./scripts/validate-plugins.sh` enforces executable permissions (`+x`) on **every** file under `plugins/<plugin>/skills/<skill>/scripts/`, including unit test files such as `test_*.py`. Always run `chmod +x` after creating or syncing script files.
- **Cross-repo mirrored plugins (`c2pa-inspector`)**:
  `plugins/c2pa-inspector/` is maintained byte-for-byte with [`ghchinoy/credentio-contributions`](https://github.com/ghchinoy/credentio-contributions) (`plugins/c2pa-inspector/`). Sync edits cleanly across both repositories, preserve `+x` script permissions, and verify parity with `diff -rq`.
- **Editing site-authored prose in `site/src/loaders/site-pages.mjs`**:
  `site/tests/site-pages.test.mjs` enforces two strict gates on site-authored pages: (1) zero unattributed RFC 2119 requirement words (`must`, `shall`, `should`, `required`, `recommended`, `optional`, `may`) across all five site pages (`AC3/AC10`), and (2) exact character measurement via `STANDARDS_MEASURED` under `STANDARDS_CEILING` for `/about/standards/`. Re-price `STANDARDS_MEASURED` whenever intentionally updating `/about/standards/` copy.
- **Do not assert hardcoded scalar counts for catalog populations**:
  Never assert literal integers for total catalog items (e.g., `pages.length === 87`, `scripts.length === 25`, `population === 91`). Instead, assert:
  1. Dynamic derivations: `assert.equal(pages.length, routes.length)` against `sourceRoutes()`.
  2. Bidirectional set parity: `assert.deepEqual(tally(shown), tally(disk))`.
  3. Non-vacuity lower bounds: `assert.ok(disk.length > 0)` or `assert.ok(population > 50)`.

## 3. Sandbox & Container Environment Setup (`EXDEV` & Node Version)

- **Avoid `EXDEV: cross-device link not permitted` and Astro telemetry `EPERM`**: In container/sandbox environments where `/tmp` is a separate `tmpfs` mount from `/home` or `~/Library/Preferences` is read-only, point `TMPDIR` to a home directory and disable Astro telemetry:
  ```bash
  mkdir -p ~/.tmp && export TMPDIR="$HOME/.tmp" ASTRO_TELEMETRY_DISABLED=1
  ```
- **Node version requirement (`>=22.23.4`)**: `site/package.json` and `site/tests/pins.test.mjs` enforce `node >= 22.23.4`. If your default shell is on an older Node release, load nvm first:
  ```bash
  source ~/.nvm/nvm.sh 2>/dev/null || source ~/.config/nvm/nvm.sh 2>/dev/null
  nvm use 22.23.4
  ```

## 4. Two-Tier Verification Workflow (< 5 Seconds vs Full E2E)

- **Understanding Test Performance (Astro Build vs E2E Mutation Builds)**:
  `npm run build` is fast (~2.8s for 88+ pages + Pagefind search index). The 50–120s runtime of `npm test` comes from `build-e2e.test.mjs` spawning 9 isolated full Astro builds in temporary trees to test negative controls and error handling. For routine content and link changes, always use `npm run test:fast`.
- **CI Workflow Meta-Testing (`workflows.test.mjs`)**:
  `site/tests/workflows.test.mjs` enforces exact order and command matching for GitHub Actions. The root `"test"` script in `site/package.json` (`npm run typecheck && node --test --test-concurrency=1 "tests/*.test.mjs"`) and the CI workflow step order (`npm ci` -> `npm run build` -> `npm test`) are locked by meta-tests. Keep new convenience scripts (like `test:fast`) additive.
- **Fast Local Iteration (~5s total)**:
  Build the site once (~2.8s) and run the fast static/in-memory test suite (~3.5s):
  ```bash
  export TMPDIR="$HOME/.tmp" ASTRO_TELEMETRY_DISABLED=1
  npm run build --prefix site
  npm run test:fast --prefix site
  ```
- **Full Sequential Verification (CI / Pre-Release)**:
  Runs plugin spec validation, Astro typechecking, and the full sequential test suite including mutation testing and isolated Astro build subprocesses (`build-e2e.test.mjs` and `advisories.test.mjs`). If the default system `python3` does not have `PyYAML` installed globally, invoke the validator via `uv run --with pyyaml` (adding `--no-config --offline` inside networkless sandboxes or when `~/.config/uv/uv.toml` routes through a proxy):
  ```bash
  export TMPDIR="$HOME/.tmp" ASTRO_TELEMETRY_DISABLED=1
  uv run --no-config --offline --with pyyaml ./scripts/validate-plugins.sh && npm test --prefix site
  ```


