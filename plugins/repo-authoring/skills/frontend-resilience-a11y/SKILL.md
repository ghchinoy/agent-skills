---
name: frontend-resilience-a11y
description: Audits React/Vite/TypeScript SPAs and web dashboards for async race conditions (AbortController and sequence guards), stale-state mutation safety, hardened fetch JSON/204 handling, React ErrorBoundary recovery, write-only modal secret cleanup, CSS class integrity, and WCAG 2.2 Level A/AA form labeling and icon-button accessibility primitives. Use for frontend hardening reviews or as an optional specialist delegated by repo-health-audit.
license: Apache-2.0
metadata:
  version: "1.3.0"
---

# Frontend Resilience, Secret Hygiene & WCAG 2.2 Accessibility Skill

## Overview

`frontend-resilience-a11y` is a focused frontend specialist for React / Vite / TypeScript SPAs and web dashboards. While `node-security-audit` covers npm CVEs and Node runtime floors, this skill audits the **runtime reliability, client-side secret hygiene, and WCAG 2.2 accessibility** of the UI code itself.

Orchestrators (such as `repo-health-audit` in deep/pre-release mode or UI PR reviewers) can opt into this specialist whenever a repository contains a `frontend/`, `web/`, or React/TSX application—and pair it with `a11y-debugging` when live Chrome DevTools MCP browser verification is available.

## Bundled Resources

- [Frontend Resilience & WCAG 2.2 Reference](references/resilience-and-a11y-checklist.md) (`references/resilience-and-a11y-checklist.md`) — Concrete code patterns for `AbortController` + sequence refs, `apiFetch` hardening, modal secret clearing, `ErrorBoundary`, `FormField`, `IconButton`, and Playwright/`axe-core` verification.

## Five Frontend Audit Axes

### 1. Async Cancellation & Stale-State Race Guards
- **AbortController + sequence refs**: Every data-loading `useEffect` (`loadBootstrap`, `loadDetails`, `loadAudit`) must create an `AbortController`, pass `signal` to `fetch`, abort on cleanup (`return () => controller.abort()`), and track a per-loader monotonic sequence ref (`++reqSeqRef.current`) so late responses never overwrite newer state or prematurely clear loading indicators.
- **Silent abort handling**: Ignore `AbortError` (`err.name === 'AbortError'` or `signal?.aborted`) instead of flashing transient error banners during rapid tab/service switches.
- **State-transition gating**: When switching user context or impersonation (`impersonateEmail`), clear detail state immediately and wait for bootstrap (`bootstrappedContext === currentContext`) before issuing resource-scoped fetches to prevent spurious `403` error banners.
- **Mutation target guards**: Before firing `PUT`/`POST`/`DELETE` mutations that read cached detail state (`accessData`), verify `accessData.service === selectedService` so rapid selection changes cannot mutate the wrong resource.
- **Manual refresh buttons**: Wrap `onClick={() => void loadAudit()}` instead of passing `onClick={loadAudit}` directly (which accidentally forwards the React `MouseEvent` as the `signal` parameter!).

### 2. Hardened `fetch` Parsing & Defensive Array Guards
- Return `{}` immediately on HTTP `204 No Content`.
- On non-OK responses, surface `data?.detail` or status code; on non-204 `2xx` responses with invalid JSON (e.g., an upstream HTML proxy/login redirect), **throw an `Error`** rather than silently returning `{}` via `.catch(() => ({}))`.
- Guard backend array fields (`Array.isArray(res?.added)`, `Array.isArray(res?.removed)`, `Array.isArray(res?.sync_warnings)`) and optional arrays (`me?.super_admins?.includes(...)`) so scoped or partial responses never throw `TypeError`.

### 3. Client-Side Secret Hygiene & CSS / Modal Integrity
- **Write-only secret cleanup**: Clear sensitive modal inputs (e.g., `clientSecret`, API keys) via a single `closeModal()` helper wired to **every** close path (backdrop click, `X` close button, `Cancel` button, `Escape`), AND clear in the `finally` block of submit handlers so failed submissions never retain secrets in React state.
- **CSS class & layout integrity**: Verify every modal/card `className` actually exists in the stylesheet (catching unstyled `.modal` vs `.modal-panel` typos) and wrap long copyable URIs/tokens (`wordBreak: 'break-all'`).
- **Surface backend warnings**: Inspect `sync_warnings` / partial-failure arrays on every mutation response rather than displaying unconditional green success banners.

### 4. Render-Error Recovery (`ErrorBoundary`)
- Wrap `<App />` in a React `ErrorBoundary` (`getDerivedStateFromError` + `componentDidCatch`) rendering a clear recovery card with a `Reload` action so an unexpected runtime error never produces a blank white screen.

### 5. WCAG 2.2 Level A & AA Primitives
- **Persistent visible labels (SC 1.3.1, 3.3.2, 4.1.2)**: Replace placeholder-only `<input>`s and `<span>`-labeled `<select>`s with a shared `FormField` primitive pairing `<label htmlFor={controlId}>` to `<input id={controlId}>` (using `React.useId()` fallback).
- **Compile-time accessible icon buttons (SC 4.1.2, ARIA14)**: Replace bare icon `<button>`s with an `IconButton` primitive requiring a non-empty `ariaLabel` at compile time (`ariaLabel: T extends '' ? never : T`), defaulting `type="button"`, cloning decorative icons with `aria-hidden="true"`, and styling `:focus-visible` keyboard focus rings.
- **Cross-PR preservation check**: When refactoring modal close buttons to `IconButton`, preserve existing cleanup handlers (such as `closeOAuthModal`) rather than regressing to bare `setShowModal(false)`.

## Workflow

1. **Static Source Sweep**: Inspect `frontend/src/App.tsx`, `main.tsx`, components, and stylesheets against the five axes in [Frontend Resilience & WCAG 2.2 Reference](references/resilience-and-a11y-checklist.md).
2. **Verify Typecheck & Build**: Run `npm run build` (`tsc -b && vite build`) to confirm strict TypeScript checking (including non-empty `ariaLabel` enforcement).
3. **Browser / Accessibility Verification (when available)**: Run Playwright / headless Chrome or delegate to `a11y-debugging` to confirm `0` `axe-core` `select-name`, `button-name`, and `label` violations across primary views and modals, and verify rapid navigation aborts cleanly with zero console errors.
