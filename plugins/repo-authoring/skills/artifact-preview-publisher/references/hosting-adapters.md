# Ephemeral Artifact Hosting Adapters

Reference commands for publishing temporary static HTML artifact bundles (`index.html` + `assets/`) without modifying live production sites or committing hosting configs.

## 1. Firebase Hosting Preview Channel (Primary)

### Discover Hosting-Enabled Projects
```bash
firebase projects:list --non-interactive --json \
  | jq -r '.result[] | select(.resources.hostingSite != null) | "\(.projectId) (site: \(.resources.hostingSite))"'
```

### Headless / CI Authentication
In containers or remote sessions without a browser, `firebase` authenticates automatically from either:
- `FIREBASE_TOKEN`, or
- `GOOGLE_APPLICATION_CREDENTIALS` pointing to a service account JSON key.

Always pass `--non-interactive` so CLI invocations never stall waiting for interactive prompts.

### Temporary `firebase.json`
Write into `<artifact-dir>/firebase.json`, deploy, and delete immediately afterward:
```json
{
  "hosting": {
    "public": ".",
    "ignore": [
      "firebase.json",
      ".firebaserc",
      "**/.*"
    ],
    "headers": [
      {
        "source": "assets/**",
        "headers": [
          {
            "key": "Cache-Control",
            "value": "public, max-age=86400"
          }
        ]
      }
    ]
  }
}
```

### Deploy, List, and Early Delete
```bash
# Deploy auto-expiring preview (1h–30d; 14d default)
firebase hosting:channel:deploy <channel-slug> \
  --project <project-id> \
  --expires 14d \
  --non-interactive \
  --config <artifact-dir>/firebase.json

# Clean up temporary config right after deploy
rm -f <artifact-dir>/firebase.json

# Inspect active preview channels and expiration timestamps
firebase hosting:channel:list --project <project-id> --non-interactive

# Remove a preview channel before its TTL expires
firebase hosting:channel:delete <channel-slug> --project <project-id> --force
```

### Multi-Site Projects
If a Firebase project hosts multiple sites, add `"site": "<site-id>"` inside the `"hosting"` object of the temporary `firebase.json` so the preview channel targets the intended site without touching unrelated sites.

---

## 2. GCS Static Prefix (Fallback)

Use when `firebase` CLI is unavailable or the target GCP project does not have Firebase Hosting enabled.

### Upload & Verify
```bash
gcloud storage cp -r <artifact-dir>/* \
  gs://<public-bucket>/previews/<slug>/

# Resulting HTTPS URL:
# https://storage.googleapis.com/<public-bucket>/previews/<slug>/index.html

curl -sI "https://storage.googleapis.com/<public-bucket>/previews/<slug>/index.html" | head -n 8
```

### Manual Teardown (GCS Does Not Auto-Expire by Default)
```bash
gcloud storage rm -r "gs://<public-bucket>/previews/<slug>/"
```

Optionally configure a GCS bucket lifecycle rule matching prefix `previews/` with `age: 14` days if you publish temporary previews frequently to GCS.
