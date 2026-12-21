---
name: python-security-audit
description: Audits Python dependencies, lockfiles, and container runtimes using pip-audit via uvx, checks Dockerfile-to-CI-to-pyproject.toml Python version parity, enforces uv-derived requirements provenance and prod/dev dependency separation, and verifies .dockerignore/.gcloudignore and Buildx container hygiene. Use when auditing Python services for CVEs, evaluating Dependabot Python base-image bumps, or preparing FastAPI/Flask/Django backends for Cloud Run deployment.
license: Apache-2.0
metadata:
  version: "1.3.0"
---

# Python Security, Runtime Parity & Container Audit Skill

## Overview

`python-security-audit` is the Python sibling to `go-security-audit` and `node-security-audit`. It provides a repeatable, read-only-first workflow for auditing Python backends and containerized Python services across four layers:

1. **Dependency Vulnerability Scanning (`pip-audit`)**: Resolves the project's exact Python minor version and requirements cleanly in an isolated `uvx` environment (`--local`) without mutating `uv.lock` or hitting Python 3.14 `ensurepip` sub-venv crashes.
2. **Manifest & Lockfile Provenance**: Distinguishes `uv.lock` / `uv export`-derived `requirements*.txt` files (which must be regenerated from `pyproject.toml`, never hand-edited) from hand-maintained `requirements.txt` + `requirements-dev.txt` pairs, and checks that test dependencies stay out of production container images.
3. **Runtime Parity Across Dockerfile, CI & Linters**: Compares `Dockerfile` `FROM python:X.Y`, `.github/workflows/*.yml` `python-version`, and `pyproject.toml` (`requires-python`, `ruff.target-version`, `mypy.python_version`) to catch untested base-image drift (such as automated Dependabot bumps from `python:3.13-slim` to `3.15-slim` while CI remains on `3.13`).
4. **Container & Ignore Hygiene**: Checks for `.dockerignore` and `.gcloudignore` coverage (excluding `.git/`, `.venv/`, `node_modules/`, `.beads/`, `.dolt/`, `.serena/`), `apt-get upgrade -y` OS patching, non-root `USER`, and JSON-array `CMD` (preventing Docker Buildx `JSONArgsRecommended` warnings while preserving `exec` signal forwarding).

## Bundled Resources

- `scripts/audit-python-repo.sh` — Read-only Bash auditor that inspects Python manifests, `Dockerfile` ↔ CI ↔ `pyproject.toml` version parity, `.dockerignore`/`.gcloudignore` coverage, Buildx `CMD` form, and optionally runs `pip-audit --local` via `uvx` when `--audit` is passed.
- [Python Security & Container Playbook](references/python-audit-playbook.md) (`references/python-audit-playbook.md`) — Detailed P0/P1/P2 triage rubric, `uvx pip-audit` invocation patterns, lockfile provenance rules, and container hardening checklists.

## Workflow

### Step 1: Run Static Parity & Container Hygiene Audit

Run the bundled read-only scanner against the target repository:

```bash
# Static manifest, runtime parity, and container hygiene check
./scripts/audit-python-repo.sh /path/to/repo

# Include live CVE scan via uvx pip-audit (requires network)
./scripts/audit-python-repo.sh /path/to/repo --audit
```

### Step 2: Run Isolated `pip-audit` Against the Target Python Minor

Always match the project's CI/Dockerfile Python minor version (`3.13`, `3.12`, etc.) and pass `--local` so `pip-audit` audits the resolved `uvx` environment directly without creating a nested `venv` via `ensurepip`:

```bash
# For requirements.txt / requirements-dev.txt projects
uvx --python 3.13 --with-requirements requirements-dev.txt pip-audit --local

# For pyproject.toml + uv.lock projects
uvx --python 3.13 --with-requirements <(uv export --no-hashes --format requirements-txt) pip-audit --local
```

> **Note**: If a `uv run` command leaves behind an untracked `uv.lock` in a `requirements.txt`-based repository, remove `uv.lock` before committing so runtime/dev dependency separation remains intentional.

### Step 3: Triage Findings (P0 / P1 / P2)

Consult [Python Security & Container Playbook](references/python-audit-playbook.md) before modifying manifests:

- **P0 (Remediate immediately)**: Any `pip-audit` CVE, missing `apt-get upgrade -y` or root-user runtime in `Dockerfile`, or secrets/local state directories (`.env`, `.venv/`, `.beads/`, `.dolt/`, `.serena/`) leaking into `.dockerignore`/`.gcloudignore`.
- **P1 (Safe polish & parity)**: Minor/patch requirement floor syncs, missing `.dockerignore` on containerized apps, shell-form `CMD` Buildx `JSONArgsRecommended` cleanup (`CMD ["sh", "-c", "exec uvicorn ..."]`), and test-runner deprecation cleanups (e.g., migrating Starlette `TestClient` from `httpx` to `httpx2`).
- **P2 (Hold for intentional migration)**: Multi-minor Python runtime upgrades (e.g., `python:3.13-slim` → `3.15-slim`) or major SDK floor jumps with `0` CVEs. Never merge a `Dockerfile`-only Python minor bump without updating `.github/workflows/ci.yml`, `pyproject.toml`, and verifying a full `docker build` in lockstep.

### Step 4: Verify Before Committing

Re-run full repository verification (`ruff check`, `ruff format --check`, `mypy --strict`, `pytest -v`), confirm `pip-audit --local` reports `No known vulnerabilities found`, and verify `git status` shows no unintended `uv.lock` or `.venv` artifacts.
