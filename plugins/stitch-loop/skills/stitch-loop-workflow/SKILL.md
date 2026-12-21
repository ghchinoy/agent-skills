---
name: stitch-loop-workflow
description: Orchestrate end-to-end collaboration between a developer, local coding agent, and Google Stitch Loop workspaces across GitHub repositories. Covers workspace discovery and .stitch.json pinning, upfront steering via workspace guardrail skills and solution spec patching, insight triage and conflict-minimized wave planning, untruncated batch PR review and symbol-safe merging, post-merge branch cleanup, and Stitch CLI feedback. Use when triaging Stitch Loop insights/solutions, steering a Stitch workspace with guardrails, or reviewing and landing batches of Stitch Loop PRs.
license: Apache-2.0
compatibility: Requires stitch CLI (v0.14+) or Stitch MCP server, gh CLI, git, and python3.
metadata:
  author: ghchinoy
  version: "1.0.0"
---

# Stitch Loop Workflow (`stitch-loop-workflow`)

A battle-tested playbook for turning **Google Stitch Loop** into a high-signal asynchronous PR factory without drowning in merge conflicts, review churn, or subtle cross-PR regressions.

> **Boundary with the built-in Stitch skill:** Stitch's built-in skill teaches tool/CLI syntax (`stitch find`, `stitch get`, `stitch create`, `stitch dismiss`). This skill governs the **engineering orchestration workflow** around those tools across multi-PR waves and multiple repositories.

## Companion References

- [`references/workspace-guardrails-template.md`](references/workspace-guardrails-template.md) — Drop-in template for creating a consolidated `<repo>-guardrails` Stitch workspace skill so Stitch Loop enforces repo invariants on the first pass.
- [`references/pr-review-and-landing-playbook.md`](references/pr-review-and-landing-playbook.md) — Detailed batch PR review, conflict-matrix ordering, untruncated diff capture, zsh-safe `gh pr review` quoting, auto-rebase handling, and post-merge branch hygiene procedures.

---

## Phase 1: Workspace Discovery & Repo Pinning

1. **Discover workspaces** via `stitch_find` (`resource: "workspaces"`) or `stitch find workspaces` and locate the workspace matching the current GitHub repository.
2. **Pin the workspace to the repository** via the Stitch CLI (writes `.stitch.json` at repo root):
   ```bash
   stitch config set workspace <WORKSPACE_ID>
   stitch config list
   ```
3. **Public-repo hygiene:** On public repositories, ask whether to add `.stitch.json` to `.gitignore` so personal workspace IDs stay local. Commit `.stitch.json` only on private team repos where every contributor shares the same workspace.
4. **Keep loops on `CREATE_SUGGESTIONS`:** Prefer `autonomyLevel: "CREATE_SUGGESTIONS"` over automatic PR dispatch so every wave passes human + agent triage before branches open.

---

## Phase 2: Upfront Steering (Before Dispatching Tasks)

Fixing a recurring constraint *upstream in Stitch* beats leaving the same review comment across ten PRs. Use three steering levers in order:

1. **Author one consolidated `<repo>-guardrails` workspace skill:**
   - First inspect existing skills (`stitch_find` with `resource: "skills"`) — Stitch workspaces ship with ~19 read-only system skills plus any custom skills. Never create separate micro-skills per rule; consolidate repo invariants into one custom skill (see [`references/workspace-guardrails-template.md`](references/workspace-guardrails-template.md)).
   - Save remotely inside the Stitch workspace via `stitch_create` (`resource: "skill"`, `body: { id: "<repo>-guardrails", description: "...", content: "..." }`). Update later with `stitch_edit`.
   - Workspace skills live on Stitch's backend (`workspaces/<id>/skills/<skill-id>`), not in git, and load dynamically on every investigation, solution-generation, and coding run in that workspace.
2. **Patch a solution's `specMarkdown` before clicking Start Task:**
   - When an otherwise good solution misses a repo-specific edge case (e.g., opt-in retention defaults, native mobile `Origin`-less WebSockets, or zero-downtime DB index fallbacks), patch the assessment before dispatching:
     ```bash
     stitch api -X PATCH workspaces/<WORKSPACE_ID>/assessments/<SOLUTION_ID> --json '{"spec":{"specMarkdown":"..."}}'
     ```
3. **Use insight feedback + solution regeneration when no proposed rank fits:**
   - Post feedback via `POST /v2alpha/workspaces/{id}/insights/{insightId}/feedback`, then call `stitch_generate` (`resource: "solutions"`, `insights: ["<id>"]`, `replaceExisting: true`).

---

## Phase 3: Insight Triage & Conflict-Minimized Wave Planning

Fetch all active insights and solutions (`stitch_find` with `resource: "insights"` and `resource: "solutions"`, using `limit: 200` to avoid truncation) and sort them into four buckets:

### Bucket 0 — Dismiss Immediately (`stitch_dismiss`)
- Insights **already resolved on `main`** by recent PRs or manual commits (verify against current `HEAD` first).
- Insights **out of platform scope** (e.g., Flutter Web shell metadata in an Android-only app that has a separate web frontend).

### Bucket 1 — Deliberate Solution-Rank Selection
Do not blindly accept Rank 1 vs Rank 2 — check operational and IAM blast radius:
- **Prefer surgical in-process or native fixes** over heavy new infrastructure (e.g., prefer in-process concurrency semaphores over introducing Cloud Tasks; prefer `NewRangeReader` HTTP `Range` over signed-URL redirects that need new `signBlob` IAM grants).
- **Route upstream component defects to the owning Stitch workspace:** If an insight targets a shared design-system or library component (e.g., a Web Component package with its own Stitch workspace), fix it upstream first and re-vendor rather than building local CSS/DOM workarounds.

### Bucket 2 — Conflict-Minimized Wave Grouping
Group chosen solutions into waves before dispatching (note: as of `stitch` CLI `v0.14.2`, `startTask` is triggered in the Stitch web UI):
- **Parallel-safe wave:** Pick items touching **disjoint file trees** (e.g., Android manifest/XML + `infra/`/`Dockerfile` + isolated backend handler + web SPA).
- **Sequential dependency rule:** Land **structural refactors first** (e.g., splitting a monolithic inline template into `embed.FS` static files) before dispatching a multi-PR UI/accessibility sweep against that file.
- **Hold overlapping middleware/core PRs** (e.g., two PRs modifying `withCORS` or the same test file EOF) for the next sub-wave so Stitch branches start cleanly from updated `main`.
- **Present a loop-grouped lookup table** (Loop Name → Priority → Insight Title → Exact Rank-N Solution Title) so the user can find and click **Start Task** rapidly in the Stitch UI.

### Bucket 3 — Defer to Stage 2
Defer larger developer-experience refactors (mock hardware audio sources, contributor scaffolding, worker-isolate rewrites) until high-ROI security, reliability, and performance waves are merged and deployed.

---

## Phase 4: Batch PR Review, Conflict Resolution & Safe Landing

Follow the full procedure in [`references/pr-review-and-landing-playbook.md`](references/pr-review-and-landing-playbook.md). Core non-negotiables:

1. **Never review truncated diffs:** When using `rtk`, **always** fetch PR diffs via `rtk proxy gh pr diff <N>` (never plain `rtk gh pr diff <N>`, which compacts and hides trailing files/tests).
2. **Parallel domain-grouped review:** Group open PRs by stack (e.g., Go/Infra, Web/CI, Mobile) and review in parallel against current `main`, explicitly verifying:
   - Production safety (default retention/deletion rules, DB index rollout fallbacks, CPU throttling, auth/error contracts).
   - Inter-PR file overlaps and recommended merge order.
3. **Batch reviews cleanly:**
   - Use **single-quoted** `--body '...'` with zero backticks or inner single quotes in `gh pr review` so `zsh` never executes command substitution.
   - Approve and squash-merge the clean, conflict-free batch first; request concrete `file:line` changes on PRs with blockers so Stitch Loop iterates asynchronously.
4. **Guard against "clean-merge" compile & semantic collisions:**
   - GitHub reporting `MERGEABLE` does **not** guarantee semantic or symbol safety across sibling PRs (e.g., two PRs both adding `func isCanceledErr(...)` at different lines in the same Go file will auto-merge cleanly and fail compilation, or a parallelized handler PR can silently revert an earlier PR's error-sanitization contract).
   - When sibling PRs touch the same file, test-merge locally (`git merge --no-commit --no-ff main`), verify symbol uniqueness and full test suites (`go vet`, `go test -race ./...`, `flutter analyze`, `flutter test`), push, and squash-merge.
5. **Re-review every Stitch Loop update in full:** Stitch Loop typically replies within minutes. Re-fetch untruncated diffs (`rtk proxy gh pr diff <N>`), verify every requested fix + live external digests (such as SRI SHA-384 hashes), then approve and land.

---

## Phase 5: Post-Wave Verification, Branch Hygiene & Feedback

1. **Full local verification on `main`:** Pull `main` (`git pull --ff-only origin main`) and run every stack's linter, race/unit tests, and shell tests before tagging a release or deploying.
2. **Prune stale Stitch branches safely:**
   - Stitch Loop sometimes pushes a post-merge rebase or minor follow-up commit right after `--delete-branch`, recreating `stitch/*-jm*` branches on `origin`.
   - Inspect each leftover remote branch (`git log`, `git show`) before deleting to ensure zero unmerged non-trivial changes, then delete stale `stitch/*-jm*` branches and run `git fetch --prune origin`.
   - **Preserve** infrastructure/asset branches such as `stitch/pr-assets` (hosts verification videos/screenshots linked in merged PR descriptions) and any issue-tracker remote refs (e.g., `__dolt_remote_info__`).
3. **Submit Stitch product feedback when tool gaps surface:**
   ```bash
   stitch feedback --sentiment positive \
     --product-data '{"cli_version":"0.14.2","surface":"stitch-mcp-and-cli"}' \
     --description 'Concise description of requested capability and workflow impact.' --json
   ```
