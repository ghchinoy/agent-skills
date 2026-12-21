---
name: app-security-hardening
description: "Audits web applications, API backends, and cloud control planes for application-layer trust-boundary and behavioral invariants: fail-closed auth defaults, production dev-bypass guards (K_SERVICE/GAE_ENV/NODE_ENV), cryptographic proxy JWT verification, read-only impersonation, non-enumerating 403s, CWE-863 lifecycle revocation symmetry, GET-before-PATCH clobber guards, non-silent no-op mutations, and transport-level testing. Use for deep pre-release security reviews or as an optional specialist delegated by repo-health-audit."
license: Apache-2.0
metadata:
  version: "1.3.0"
---

# Application Security & Trust-Boundary Hardening Skill

## Overview

Supply-chain scanners (`pip-audit`, `npm audit`, `govulncheck`) catch vulnerable third-party packages, but miss **application-layer trust-boundary and state-integrity bugs** in your own code. `app-security-hardening` provides a structured, read-only-first audit across six behavioral security axes distilled from real production control-plane reviews.

Orchestrator skills (such as `repo-health-audit` in deep or pre-release mode, or PR review workflows) can opt into this specialist whenever a repository contains an HTTP API, auth middleware, cloud IAM/REST integration, or administrative control plane.

## Bundled Resources

- [Application Hardening Invariants & Verification Patterns](references/hardening-checklist.md) (`references/hardening-checklist.md`) — Detailed audit rubric, CWE mappings, code anti-patterns vs. hardened patterns, and transport-level test recipes.

## Six Behavioral Audit Axes

### 1. Fail-Closed Authentication & Production Bypass Guards
- **Fail-closed defaults**: Auth enforcement flags (e.g., `REQUIRE_IAP`, `REQUIRE_AUTH`) must default to **enabled** (`1` / `true`). Missing config must fail closed with HTTP `401`, never fall back to a dev user.
- **Cloud runtime bypass guard**: When cloud runtime markers are present (`K_SERVICE` on Cloud Run, `GAE_ENV` on App Engine, `AWS_EXECUTION_ENV`, or `NODE_ENV=production`), refuse or log-and-override local dev auth bypasses (`REQUIRE_AUTH=0`) unless an explicit emergency testing override is set.
- **Cryptographic assertion verification**: Never trust unsigned proxy identity headers (such as `X-Goog-Authenticated-User-Email` or `X-Forwarded-User`) in production. Cryptographically verify signed assertions (e.g., ES256 `X-Goog-IAP-JWT-Assertion` against Google's JWK endpoint) checking algorithm, signature, issuer, audience, expiration, and subject/email claim.
- **Health check separation**: Keep liveness probes (`/api/health`) unauthenticated and side-effect-free while enforcing auth on all operational routes.

### 2. Impersonation, Anti-Lockout & Identity Metadata Scoping
- **Read-only preview / impersonation**: Restrict preview headers (`X-Impersonate-User`) strictly to safe read-only HTTP methods (`GET`, `HEAD`, `OPTIONS`) and return HTTP `403` on all mutating methods (`POST`, `PUT`, `PATCH`, `DELETE`), even when sent by non-admins.
- **Anchor guardrails to real identity**: Compute anti-lockout protections and audit log `actor` fields strictly from `caller.real_email` (the verified token identity), never the impersonated email.
- **Least-exposure metadata & non-enumerating errors**: Populate sensitive admin rosters (`super_admins`, `known_managers`, `protected_services`) in `/api/me` only for verified admins (returning empty collections `[]` to preserve client schema compatibility), and never enumerate admin emails in HTTP `403` error responses.

### 3. Lifecycle Revocation Symmetry (CWE-863)
- Trace every **grant** path (`POST`, `PUT`, enroll, promote) alongside every **delete / unenroll / re-enroll** path (`DELETE`, upsert with smaller role list):
  - Does unenrolling or deleting a resource revoke derived login/IAM access for users who no longer manage any active resource?
  - Are `is_new` and `previous_members` computed **atomically inside the store lock** so concurrent updates cannot skip revocations?
  - Does revocation use a removal-safe normalizer (not an allowlist-restricted grant validator) so tightening domain allowlists never blocks revoking legacy members?

### 4. Cloud API Mutation Integrity & Connection Safety
- **GET-before-PATCH clobber protection**: Any GET-merge-PATCH flow (such as Cloud IAP `:iapSettings`) must treat only `200 OK` as existing state and `404 Not Found` as empty `{}`; all other statuses (`403`, `429`, `5xx`) must **abort immediately** so a transient read failure never overwrites existing settings with an empty payload.
- **IAM policy version & duplicate consolidation**: Request and write IAM Policy `version: 3` (`requestedPolicyVersion: 3`), preserve conditional bindings, other role bindings, and `etag` optimistic concurrency, and consolidate duplicate unconditional bindings so revocations cannot leave stale grants behind.
- **Upfront config validation & pooled sessions**: Validate required project/region/resource identifiers *before* constructing URLs or making HTTP calls; cache credentials under a lock and reuse thread-local HTTP sessions rather than recreating sessions per request.

### 5. Non-Silent Failures, Partial-Sync Isolation & Unique IDs
- **Block silent no-op mutations**: Revoking a non-existent principal must return HTTP `404` with **zero** audit log entries, and unchanged single-binding IAM policies should skip redundant `setIamPolicy` writes.
- **Isolate multi-step side effects**: Wrap independent downstream IAM sync steps in separate `try/except` blocks, log warnings, and return structured `sync_warnings` to the UI rather than swallowing errors or aborting remaining steps.
- **Collision-free IDs & strict input validation**: Use UUIDs (`uuid4`) for audit/event IDs instead of `len(list) + timestamp`, validate identifiers/regions with anchored regexes (`re.fullmatch`), normalize principal prefixes canonically (`user:`, `group:`, `serviceAccount:`, `domain:`), and reject broad public principals (`allUsers`, `allAuthenticatedUsers`) on grant paths.

### 6. Boundary-Level Testing & Documentation Parity
- **Test at the transport boundary**: Mock `HTTPAdapter.send` / HTTP transport or CLI binaries rather than monkeypatching the application's own helper functions so serialization, status handling, headers, and retries are genuinely exercised.
- **Keep docs & env examples in sync**: Whenever auth defaults or required env vars change, verify `.env.example`, `README.md` configuration tables, and `deploy.sh` usage headers match.

## Workflow

1. **Read-Only Code & Config Sweep**: Inspect auth middleware, settings/config loader, mutation routes, state store, cloud REST clients, and `.env.example`/`README.md` against the six axes in [Application Hardening Invariants & Verification Patterns](references/hardening-checklist.md).
2. **Classify Findings (P0 / P1 / P2)**:
   - **P0**: Unsigned header trust, fail-open auth default, CWE-863 missing revocation, GET-failure-to-PATCH clobbering, mutating impersonation.
   - **P1**: Admin email leaks in 403s, silent no-op 200s, unisolated partial sync warnings, missing upfront config validation, doc/default drift.
   - **P2**: Session pooling / JWK HTTP response caching optimizations.
3. **Remediate with Boundary Tests**: Apply fixes with targeted unit/transport tests covering both positive and negative (spoofed, expired, wrong-alg, non-200 GET, mixed-case lockout) paths, and verify all repo lint/type/test gates pass.
