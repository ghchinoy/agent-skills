# Python Security, Runtime Parity & Container Playbook

Reference rubric for `python-security-audit`.

---

## 1. Avoiding the `pip-audit` Sub-Venv Crash (`ensurepip`)

When invoking `pip-audit -r requirements.txt` via `uvx`, `pip-audit` spawns a nested virtualenv using `python -m ensurepip`, which can abort (`SIGABRT`) on certain managed Python toolchains (such as `cpython-3.14` under `uv`).

Instead, let `uvx` resolve the target requirements into its own isolated ephemeral environment pinned to the project's CI Python minor version, then audit that environment with `--local`:

```bash
uvx --python 3.13 --with-requirements requirements-dev.txt pip-audit --local
```

This is fast (< 1s once cached), matches the project's real Python ABI, never touches global site-packages, and never mutates `uv.lock`.

---

## 2. Manifest & Lockfile Provenance Rules

| Repo Pattern | Source of Truth | Safe Upgrade Rule |
| :--- | :--- | :--- |
| `pyproject.toml` + `uv.lock` (optional `uv export` `requirements.txt`) | `pyproject.toml` + `uv.lock` | Edit `pyproject.toml`, run `uv lock --upgrade-package <pkg>`, then re-export `requirements.txt` with the header command. Never hand-edit `uv`-exported files. |
| Hand-maintained `requirements.txt` + `requirements-dev.txt` (no `uv.lock`) | `requirements.txt` (prod) + `requirements-dev.txt` (test/lint) | Edit floors directly; keep test dependencies (`pytest`, `httpx2`, `ruff`, `mypy`) out of `requirements.txt` and `Dockerfile`. Delete any accidental `uv.lock` created by `uv run`. |

---

## 3. Runtime Parity Guardrail (Preventing Untested Base-Image Drift)

Automated dependency bots (e.g., Dependabot `docker` ecosystem) frequently propose jumping `Dockerfile` `FROM python:3.13-slim` directly to `python:3.15-slim` while CI (`actions/setup-python`) and linters remain on `3.13`. Because most PR CI workflows run `pytest` on the runner rather than building the Docker image, **passing CI proves nothing about the new base image**.

Hold any `Dockerfile`-only Python minor bump as **P2** until upgraded in lockstep across:
1. `Dockerfile` (`FROM python:<X.Y>-slim`)
2. `.github/workflows/*.yml` (`python-version: "<X.Y>"`)
3. `pyproject.toml` (`requires-python`, `tool.ruff.target-version`, `tool.mypy.python_version`)
4. Local `docker build` + container `HEALTHCHECK` verification (confirming binary wheels such as `cryptography` / `pydantic-core` exist for `<X.Y>`).

---

## 4. Container & Ignore Hygiene Checklist

- **`.dockerignore` & `.gcloudignore`**: Always exclude `.git/`, `.venv/`, `**/__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `node_modules/`, `frontend/node_modules/`, `frontend/dist/`, `.env*`, `uv.lock`, `.serena/`, `.beads/`, `.dolt/`.
- **OS patching**: Pair `apt-get update` with `apt-get upgrade -y` and clean `/var/lib/apt/lists/*` in the same `RUN` layer.
- **Non-root runtime**: Create a dedicated UID user (`useradd --create-home --uid 1001 ...`) and switch with `USER` before `CMD`.
- **JSON-array `CMD` with `${PORT}` expansion**: Prefer `CMD ["sh", "-c", "exec uvicorn backend.main:app --host 0.0.0.0 --port \"${PORT}\" --workers 1"]` over shell-form `CMD exec uvicorn ...` so Docker Buildx emits zero `JSONArgsRecommended` annotations while `exec` still forwards `SIGTERM` cleanly to `uvicorn`.
- **Starlette `TestClient` deprecation**: Replace `httpx` with `httpx2` in `requirements-dev.txt` when Starlette emits `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead`.
