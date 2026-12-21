# Frontend Resilience & WCAG 2.2 Reference

Concrete implementation patterns for `frontend-resilience-a11y`.

---

## 1. AbortController + Monotonic Sequence Guard Pattern

```tsx
function isAbortError(err: unknown): boolean {
  return (
    (err instanceof DOMException || err instanceof Error) &&
    err.name === 'AbortError'
  );
}

const accessReqSeqRef = useRef(0);

const loadDetails = useCallback(async (id: string, signal?: AbortSignal) => {
  const reqId = ++accessReqSeqRef.current;
  setLoading(true);
  try {
    const data = await apiFetch(`/api/items/${encodeURIComponent(id)}`, { signal });
    if (signal?.aborted || reqId !== accessReqSeqRef.current) return;
    setData(data);
  } catch (err: unknown) {
    if (signal?.aborted || isAbortError(err) || reqId !== accessReqSeqRef.current) return;
    setBanner({ type: 'error', text: err instanceof Error ? err.message : String(err) });
  } finally {
    if (reqId === accessReqSeqRef.current) setLoading(false);
  }
}, [apiFetch]);
```

- Always invoke manual refresh handlers via arrow wrapper: `onClick={() => void loadDetails(selected)}`, never `onClick={loadDetails}` (which passes the `MouseEvent` as the second argument if zero-arg).

---

## 2. Hardened `apiFetch` (204 + Non-JSON 2xx Handling)

```tsx
const res = await fetch(path, { ...init, headers });
if (res.status === 204) return {};

let data: unknown = null;
let parseError: unknown = null;
try {
  data = await res.json();
} catch (err) {
  parseError = err;
}
if (!res.ok) {
  const detail = (data as { detail?: string } | null)?.detail;
  throw new Error(detail || `Request failed (${res.status})`);
}
if (parseError !== null) {
  throw new Error(`Invalid JSON response from server (${res.status})`);
}
return data;
```

---

## 3. Write-Only Modal Secret Hygiene

```tsx
const closeSecretModal = useCallback(() => {
  setClientSecret('');
  setShowModal(false);
}, []);
```

Wire `closeSecretModal` to **all three** close triggers (backdrop `onClick`, header `IconButton` `onClick`, and footer `Cancel` button `onClick`), and call `setClientSecret('')` inside the submit handler's `finally` block.

---

## 4. WCAG 2.2 `FormField` & Compile-Time `IconButton` Primitives

- **`FormField.tsx`**: Accepts `{ id?, label, children: (controlId: string) => React.ReactNode }`, resolves `const controlId = id ?? useId()`, and renders `<label htmlFor={controlId}>{label}</label>` alongside `{children(controlId)}`.
- **`IconButton.tsx`**: Enforces non-empty `ariaLabel` at TypeScript compile time:
  ```tsx
  export interface IconButtonProps<T extends string = string>
    extends Omit<React.ButtonHTMLAttributes<HTMLButtonElement>, 'aria-label' | 'children'> {
    ariaLabel: T extends '' ? never : T;
    icon: React.ReactNode;
  }
  ```
  Defaults `type = 'button'`, clones valid React element icons with `{ 'aria-hidden': true }`, and applies a `:focus-visible` outline (`2px solid var(--accent-primary)`).

---

## 5. Verification Checklist

- `tsc -b` rejects `<IconButton icon={<X />} />` (`TS2741`) and `<IconButton ariaLabel="" icon={<X />} />` (`TS2322`).
- Clicking every visible `<label>` focuses its associated `<input>` or `<select>`, and labels remain visible after typing.
- `axe-core` audit across main views and open modals reports `0` `label`, `select-name`, and `button-name` violations.
- Rapidly switching sidebar items aborts in-flight requests with `0` flashed error banners and no stale state overwrites.
