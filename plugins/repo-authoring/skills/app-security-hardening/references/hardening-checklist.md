# Application Hardening Invariants & Verification Patterns

Reference checklist for `app-security-hardening`.

---

## 1. AuthN / AuthZ Audit Table

| Check | Anti-Pattern | Hardened Pattern |
| :--- | :--- | :--- |
| **Auth default** | `require_auth = env("REQUIRE_AUTH", "0") == "1"` | Default `"1"`; fail closed (`401`) if misconfigured or missing expected audience. |
| **Prod dev-bypass guard** | Allowing `REQUIRE_AUTH=0` on Cloud Run / App Engine | Detect `K_SERVICE` / `GAE_ENV` / `NODE_ENV=production` and enforce auth unless explicit test-only override is set. |
| **Proxy header trust** | Reading unsigned `X-Goog-Authenticated-User-Email` | Verify ES256 `X-Goog-IAP-JWT-Assertion` against Google JWK endpoint (`alg`, signature, `iss`, `aud`, `exp`, `email`). |
| **Impersonation / preview** | Applying `X-Impersonate-User` on `POST`/`PUT`/`DELETE` | Restrict to `GET`, `HEAD`, `OPTIONS`; return HTTP `403` on any mutating method. |
| **Anti-lockout & audit** | Using `caller.email` (may be impersonated) | Always use `caller.real_email` for lockout protection and audit `actor`. |
| **403 & `/api/me` exposure** | Returning admin emails in 403 errors or non-admin `/api/me` | Generic `"Only a Super Admin can perform this action."`; return `[]` for admin lists when `!caller.real_super_admin`. |

---

## 2. Lifecycle Revocation & State Integrity (CWE-863)

Verify symmetry across every CRUD operation on resources that grant derived access:

1. **Create / Enroll (`POST`)**: Grants derived access; computes `is_new` and `previous_managers` atomically inside the store lock so re-enrollment drops removed managers.
2. **Update (`PUT` / `PATCH`)**: Diffs `previous_managers - new_managers` atomically and revokes derived access for any user no longer holding an active role elsewhere.
3. **Delete / Unenroll (`DELETE`)**: Pops the resource inside the lock, returns `(region, previous_managers)`, and runs the same derived-access revocation pass (surfacing `sync_warnings` on partial failure).
4. **Removal normalizer**: Use a dedicated removal normalizer (`normalize_iam_member_for_removal`) that does **not** enforce current grant allowlists (`ALLOWED_DOMAINS`), preserves canonical casing for special principals (`allUsers`, `allAuthenticatedUsers`), and normalizes `user:`, `group:`, `serviceAccount:`, and `domain:`.

---

## 3. Cloud API Client Hardening Patterns

- **Pre-read error handling (`setIamPolicy` / `:iapSettings`)**:
  - `200 OK` → merge into existing JSON (strip read-only fields such as `clientSecretSha256`).
  - `404 Not Found` → start from `{}`.
  - Any other status (`403`, `429`, `500`, `503`) → log error and `raise RuntimeError(...)` **before** issuing `PATCH` / `POST`.
- **IAM Policy v3**:
  - Request `{"options": {"requestedPolicyVersion": 3}}` on `:getIamPolicy`.
  - Consolidate duplicate unconditional bindings for the managed role into one canonical binding.
  - Preserve conditional bindings, all other role bindings, and `etag`.
  - Skip `:setIamPolicy` when `current_set == original_members and unconditional_binding_count <= 1`.
- **Thread-safe session reuse**:
  - Cache ADC credentials process-wide under a `threading.Lock` with a monotonically increasing `generation` counter.
  - Store `AuthorizedSession` in `threading.local()` keyed to `generation`, closing stale sessions when `clear_session_cache()` increments `generation`.

---

## 4. Boundary-Level Test Checklist

Prefer transport-level tests over helper monkeypatching:
- **JWT auth tests**: valid ES256 token + conflicting unsigned header (JWT wins), unsigned header without JWT (`401`), missing `aud` fail-closed (`401`), bad signature (`401`), expired (`401`), missing `exp` (`401`), wrong `aud`/`iss` (`401`), `HS256` alg confusion (`401`), `/api/health` remains `200`.
- **HTTP transport tests**: patch `requests.adapters.HTTPAdapter.send` + `google.auth.default` to verify exact request URLs, JSON payloads (`requestedPolicyVersion: 3`), no `PATCH` after `403`/`429`/`500`/`503` `GET`, duplicate binding consolidation, and thread-local session reuse across a `ThreadPoolExecutor`.
- **Revocation tests**: revoking a missing member returns `404` with `0` audit entries; mixed-case protected admin returns `400`; unenrolling a service revokes stale managers while keeping multi-service managers and Super Admins.
