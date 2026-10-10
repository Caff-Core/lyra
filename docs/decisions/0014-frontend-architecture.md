# 0014 — Frontend architecture: file-based routing, split stores, audio clock

- **Status:** Accepted
- **Date:** 2026-10-10

## Context
Step 6 builds the editor, and the owner plans more pages later. The spec requires smooth playback without re-rendering the tree at frame rate, preview/export timing parity, and one source of truth for configuration.

## Decision
- **Routing:** TanStack Router with **file-based routes** via `@tanstack/router-plugin` (Vite). The generated `src/routeTree.gen.ts` is committed, as TanStack recommends, so typecheck works without a dev run. It's excluded from ESLint and Prettier. A root route provides the shell and a 404. Router devtools load lazily in dev only.
- **State split:**
  - `editorStore` (Zustand) holds the *project*.
  - `playerStore` (Zustand) holds playback.
  - TanStack Query holds server data.
  - Components subscribe to narrow selectors.
- **Clock:** the `<audio>` element is the only clock. A rAF loop runs only while playing and writes to the store only when the active lyric changes. The `timeupdate` event drives the readouts.
- **Shared presets:** output presets moved to `shared/output-presets.json`. The frontend imports it through the `@shared` alias and validates it with zod at load. The backend will read the same file in step 7. This implements ADR 0009 with a single source of truth.
- **API client:** axios plus zod-validated responses. All failures normalize to `ApiError { code, message, status, details }`, using the backend error envelope (ADR 0011).
- **Playback stays client-side:** the browser plays the user's local file (ADR 0013), so uploads and playback run in parallel.
- **Accessibility baseline:**
  - Every control has a label, including per-thumb slider labels added to the shadcn `Slider`.
  - The active lyric uses `aria-current`, an accent border and bold text, and a screen-reader-only "now playing" label, so it doesn't rely on colour alone.
  - Auto-scroll respects `prefers-reduced-motion`.
  - Space and arrow shortcuts are ignored while a control has focus.

## Alternatives considered
- **Code-based routes:** fine for one page, but every new page would mean hand-editing the tree.
- **A single store, or React context for currentTime:** re-renders at frame rate.
- **Duplicating presets as TS constants and Python constants:** drift risk.

## Consequences
- The shadcn `Slider` wrapper was patched: scalar values rendered two thumbs. A regression test covers it.
- Upload limits shown in the UI are hard-coded copies of the backend defaults (KI-003).
