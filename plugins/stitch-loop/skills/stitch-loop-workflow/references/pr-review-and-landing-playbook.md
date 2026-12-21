# Stitch Loop Batch PR Review & Landing Playbook

Use this playbook when Stitch Loop opens a wave of 3–15 pull requests simultaneously.

---

## 1. Capture Full, Untruncated Diffs

If your shell uses token-optimizing wrappers such as `rtk`, **never** use `rtk gh pr diff <N>` for code review — compact diff mode strips trailing hunks and entire test files. Always bypass compacting when saving diffs for review:

```bash
for pr in 29 30 31 32; do
  rtk proxy gh pr diff "$pr" > "/tmp/pr${pr}.diff"
done
```

Also fetch current PR metadata, mergeability, and latest Stitch replies in one shot:

```bash
rtk gh pr list --state open --json number,title,updatedAt,mergeable,reviewDecision,commits,comments
```

---

## 2. Parallel Domain-Grouped Review

Partition open PRs into 2–3 domain groups (e.g., **Go/Backend & Infra**, **Web & CI**, **Mobile/Client**) and audit them in parallel against current `main`. For each PR, verify:

1. **Production & data-safety traps:**
   - Destructive defaults in provisioning scripts (e.g., auto-enabling bucket object deletion when re-running setup).
   - Database schema/index rollouts without graceful fallback (`FAILED_PRECONDITION` outage risk before indexes finish building).
   - Partial-failure ordering hazards (deleting blob storage concurrently with DB deletion, or deleting a parent document in the same batch as child subcollection deletes).
   - Live verification of external hashes (e.g., `curl -fsSL <url> | openssl dgst -sha384 -binary | openssl base64 -A` for SRI tags).
2. **Cross-PR overlap matrix:**
   - List every shared file across the wave, distinguishing **disjoint hunks**, **EOF test-append conflicts**, and **semantic/symbol collisions**.
   - Output an explicit **safest merge order** (smallest blast radius & foundational contracts first; CI guard tests & wide lint sweeps last so they validate all preceding PRs).

---

## 3. Posting Zsh-Safe Reviews

Always wrap `--body` in **single quotes** with **no backticks** and **no inner single quotes** so `zsh` never treats backticked identifiers as command substitution:

```bash
rtk gh pr review 37 --approve --body 'Centralized access checks and sanitized HTTP errors verified cleanly against client parsers. LGTM - merging!'
rtk gh pr review 33 --request-changes --body 'Two items before merge: 1) default AUDIO_RETENTION_DAYS to 0 (opt-in) and leave existing bucket lifecycle rules untouched unless an explicit clear flag is passed; 2) add an EXIT trap to clean up mktemp files.'
```

---

## 4. Merge Execution & Auto-Rebase Race Handling

1. **Merge the clean approved batch sequentially** (never fire simultaneous `gh pr merge` calls against `main`):
   ```bash
   rtk gh pr merge <N> --squash --delete-branch
   ```
2. **Guard against clean-merge symbol or contract collisions:**
   - Before merging a PR that shares a Go/Dart/TS file with a PR just merged into `main`, check whether both added identically named helpers or conflicting error formats.
   - Resolve locally via `git merge --no-commit --no-ff main`, dedupe symbols, run targeted tests, commit, push, switch back to `main`, and squash-merge.
3. **Handling Stitch Loop's automatic post-merge rebases:**
   - Stitch Loop often pushes a merge commit onto conflicting PR branches within seconds of a `main` update.
   - If `git push origin <stitch-branch>` is rejected (`fetch first`), switch back to `main`, drop your local temp branch, inspect `gh pr view <N> --json mergeable,commits`, and either merge directly (if Stitch's rebase made it `MERGEABLE`) or re-fetch Stitch's updated branch and apply the final conflict resolution.

---

## 5. Post-Wave Verification & Branch Cleanup

1. **Pull `main` and run every verification suite locally** (linters, race detectors, unit/widget tests, shell tests) before cutting a release or deploying.
2. **Audit and prune leftover remote branches:**
   ```bash
   rtk git fetch --prune origin
   rtk git branch -a
   rtk gh pr list --state open
   ```
   - Inspect any remaining `origin/stitch/*-jm*` branches with `git log -n 3 --oneline <ref>` and `git show <tip>` to confirm no important unmerged work was pushed after merge.
   - Delete confirmed-stale `stitch/*-jm*` branches with `git push origin --delete <branch>` and run `git fetch --prune origin`.
   - **Never delete** `main`, `stitch/pr-assets` (linked verification media in merged PRs), or tracker refs such as `__dolt_remote_info__`.
