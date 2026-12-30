---
name: artifact-preview-publisher
description: Publishes standalone static HTML artifacts (interactive state walkthroughs, editorial experiment reports, showcase reels) to temporary, auto-expiring HTTPS preview URLs via Firebase Hosting preview channels (or GCS fallback). Enforces pre-publish privacy scrubbing (private repo links, local file paths, internal run IDs), asset integrity checks, zero-repo-footprint temporary configs, and live HTTP range verification for audio/video scrubbing. Use when sharing interim HTML artifacts without granting repository access.
license: Apache-2.0
compatibility: Requires python3, curl, and either firebase CLI (primary) or gcloud CLI (fallback).
metadata:
  author: ghchinoy
  version: "1.0.0"
---

# Artifact Preview Publisher (`artifact-preview-publisher`)

Publish standalone static HTML artifact directories (such as outputs from [`interactive-state-walkthrough-artifact`](../interactive-state-walkthrough-artifact/SKILL.md) or [`editorial-report-artifact`](../editorial-report-artifact/SKILL.md)) to a temporary, auto-expiring HTTPS URL so stakeholders can review interim results without needing access to a private repository.

## Why Firebase Hosting Preview Channels First

| Target | Fit for Temporary Artifact Previews | Key Properties |
| :--- | :--- | :--- |
| **Firebase Hosting Preview Channel** *(Primary)* | **Best default** | Auto-expires (`1d`–`30d`, default `14d`), serves HTTPS on `https://<project>--<channel>-<hash>.web.app`, automatically adds `x-robots-tag: noindex`, supports `Accept-Ranges: bytes` for audio/video scrubbing, leaves live sites and git untouched. |
| **GCS Static Prefix** *(Fallback)* | Good when Firebase CLI/Hosting is unavailable | Single `gcloud storage cp -r` to `gs://<bucket>/previews/<slug>/`; requires manual deletion afterward and URLs end in `/index.html`. |
| **Permanent Portfolio / Production Site** | Avoid for interim shares | Creates route and binary-asset churn on permanent sites. |

See [`references/hosting-adapters.md`](references/hosting-adapters.md) for full CLI flags, headless CI auth (`FIREBASE_TOKEN` / `GOOGLE_APPLICATION_CREDENTIALS`), and GCS fallback commands.

## Workflow

### Step 1: Run the Preflight Privacy & Asset Audit (Mandatory)

Never upload an internal report or walkthrough directory raw. First run [`scripts/preflight-preview.py`](scripts/preflight-preview.py) against the artifact directory, passing any private repository names or internal run-tag patterns to block:

```bash
python3 scripts/preflight-preview.py <artifact-dir> \
  --private-repo <private-repo-name> \
  --deny-regex 'runs/202[0-9]-'
```

Fix every `[FAIL]` before proceeding:
- Replace links to private repositories with public documentation, companion sample repos, or remove the link.
- Replace raw internal experiment IDs or run directory names with reader-facing study titles.
- Remove any local filesystem paths (`/Users/...`, `/home/...`, `file://`).
- Compress uncompressed `.wav` media into `.m4a` (AAC 48–96 kbps) and large screenshots into `.webp` so total bundle size stays lean (ideally `< 25 MB`).
- Re-run `scripts/preflight-preview.py` until it exits `0` (`[PASS]`).

### Step 2: Select Target Project, Channel Slug, and TTL

1. Discover authenticated Firebase Hosting projects without prompting interactively:
   ```bash
   firebase projects:list --non-interactive --json
   ```
2. Pick a project with an enabled Hosting site (confirm with the user if multiple active sites exist).
3. Choose a short lowercase channel slug (`^[a-z0-9-]{3,32}$`, e.g., `genkit-walkthrough`) and expiration (`--expires 14d` default; Firebase allows `1h`–`30d`).

### Step 3: Deploy with Zero-Footprint Temporary Config

Do not commit `firebase.json` into the repository or leave config clutter inside the artifact bundle. Write a minimal `firebase.json` inside `<artifact-dir>`, deploy the preview channel, and remove `firebase.json` immediately after:

```json
{
  "hosting": {
    "public": ".",
    "ignore": ["firebase.json", ".firebaserc", "**/.*"],
    "headers": [
      {
        "source": "assets/**",
        "headers": [
          { "key": "Cache-Control", "value": "public, max-age=86400" }
        ]
      }
    ]
  }
}
```

Deploy to the preview channel (never run `firebase deploy --only hosting`, which overwrites the live site):

```bash
firebase hosting:channel:deploy <channel-slug> \
  --project <project-id> \
  --expires 14d \
  --non-interactive \
  --config <artifact-dir>/firebase.json
```

Immediately delete `<artifact-dir>/firebase.json` after the deploy completes.

### Step 4: Verify Live HTTPS Delivery & Media Scrubbing

Confirm the preview URL serves HTML and media assets cleanly:

```bash
curl -sI https://<preview-url>/ | head -n 8
curl -sI https://<preview-url>/assets/<sample-media-file> | head -n 12
```

Verify:
- `HTTP/2 200` and `content-type: text/html; charset=utf-8` on `/`
- `x-robots-tag: noindex` present (prevents search engine indexing of temporary previews)
- `HTTP/2 200` and `accept-ranges: bytes` on audio/video assets (required for waveform playhead seeking)

### Step 5: Report URL, Expiry, and Early-Teardown Command

Always return:
1. The verified HTTPS preview URL
2. The exact expiration timestamp printed by Firebase CLI
3. Summary of any privacy scrubs applied before upload
4. The exact one-line command to take the preview down early:
   ```bash
   firebase hosting:channel:delete <channel-slug> --project <project-id> --force
   ```

## Guardrails

- **Never deploy to the live channel** (`firebase deploy --only hosting`) when the user asked for a temporary or interim preview. Always use `firebase hosting:channel:deploy` with an explicit `--expires` TTL.
- **Never skip Step 1 (`preflight-preview.py`)**: internal experiment reports routinely contain private GitHub links, `/Users/` paths, or raw run hashes.
- **Never commit `firebase.json` or `reports/` artifacts** into a repo where report directories are gitignored.
- **Use non-interactive flags (`--non-interactive`)** and prefer existing `firebase` login, `FIREBASE_TOKEN`, or `GOOGLE_APPLICATION_CREDENTIALS` rather than launching interactive OAuth prompts in headless environments.
