# Workspace Guardrails Skill Template (`<repo>-guardrails`)

Create **one** consolidated custom skill inside the Stitch workspace (`stitch_create` with `resource: "skill"`) rather than scattered micro-skills. Stitch loads it automatically alongside its system-default skills on every investigation, solution spec, and coding task in that workspace.

## Inspection Before Creation

Check existing workspace skills first so you update an existing custom skill instead of duplicating it:

```bash
stitch find skills -w <WORKSPACE_ID>
```

Never edit read-only system default skills (`isReadOnly: true`).

## Drop-In Template

Replace bracketed placeholders with concrete, verifiable invariants for your repository:

```markdown
# <Repo Name> Architecture & Review Guardrails

Apply these repository-specific invariants whenever discovering insights, authoring solution specs, or implementing PRs for `<owner>/<repo>`.

## 1. Platform & Surface Scope
- Target platforms: <e.g., Android Pixel only; do not file Flutter Web insights/PRs>.
- Primary web/UI surface: <e.g., Go-embedded Lit SPA under service/web/>.

## 2. Backend & Runtime Constraints
- **Compute lifecycle**: <e.g., Cloud Run --min-instances=0 request-scoped CPU; never detach critical persistence into fire-and-forget goroutines>.
- **Client transport quirks**: <e.g., Native mobile WebSockets omit Origin headers; CORS/WS origin checks must permit missing Origin while rejecting untrusted browser Origin values>.
- **API & error contracts**: <e.g., Preserve exact 401/403 JSON payloads parsed by mobile clients; return uniform 404 anti-enumeration and sanitized HTTP/WS error messages>.
- **Database & storage integrity**: <e.g., Handle both context.Canceled and wrapped gRPC codes.Canceled; add codes.FailedPrecondition fallbacks for new composite indexes; delete storage objects only after DB deletion succeeds>.

## 3. Web Frontend & Design System
- **Security headers & CSP**: <e.g., Preserve per-request CSP nonces, SHA-384 SRI, zero inline handlers, no immutable caching on 404s, omit COOP/COEP if OAuth popups require window.opener>.
- **Upstream component boundaries**: <e.g., Do not replace shared design-system components with local CSS/DOM hacks; route missing component semantics to the upstream library workspace first>.

## 4. Client / Mobile Guardrails
- **Accessibility & CI guards**: <e.g., Every IconButton requires a non-empty tooltip enforced by accessibility_guard_test.dart; all colors/SnackBars use theme tokens with WCAG 2.2 AA contrast>.
- **Transport & secrets**: <e.g., Release builds enforce HTTPS/WSS; gate localhost cleartext hints on debug mode; keep local Firebase/config outputs gitignored>.

## 5. Infrastructure & Provisioning
- **Safe defaults**: <e.g., Never enable destructive retention/lifecycle policies by default; require explicit opt-in flags to delete or clear user rules>.
- **Tooling constraints**: <e.g., Keep infra scripts in portable bash + gcloud + curl; preserve dry-run default and data-preservation flags in teardown scripts>.
```

## Updating Over Time

Whenever a Stitch Loop PR review catches a **reusable** architectural constraint (not a one-off typo), append a single crisp bullet to `<repo>-guardrails` via `stitch_edit` (`resource: "skill"`, `id: "<repo>-guardrails"`) so future waves inherit it automatically.
