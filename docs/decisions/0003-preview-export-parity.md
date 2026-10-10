# 0003 — Preview/export parity via dual implementation and golden vectors

- **Status:** Accepted
- **Date:** 2026-10-10

## Context
The browser preview (Canvas 2D, TypeScript) and the export (Pillow/NumPy, Python) must show the same timing and motion. Two implementations of the same formulas will drift unless tested against each other.

## Decision
- Effect math lives in **pure functions** in both languages: `(sourceTimeMs, event, params, glyphIndex) → { dx, dy, rotation, opacity }`. Time is deterministic; there is no frame-to-frame accumulated state.
- `shared/golden-vectors.json` holds inputs and expected outputs at fixed timestamps. pytest and Vitest both assert against it, within a small float tolerance.
- Both runtimes use the **same bundled TTF fonts** (the backend serves them; the frontend loads them via `@font-face`).
- The text wrapping algorithm is specified in `docs/animation-contract/`; each runtime applies it with its own glyph measurements.
- Small rasterization and anti-aliasing differences are accepted. Timing and positions are not allowed to differ.

## Alternatives considered
- **Backend computes layout for the preview:** tighter layout parity, but adds an API round-trip on every style change.
- **Browser renders the export frames (WebCodecs):** a single implementation, but slow, depends on the tab staying open, and contradicts the spec.

## Consequences
- Every effect change touches both runtimes plus the vectors. CI catches drift.
- The contract document is versioned (`v1.md`, `v2.md`…); breaking changes regenerate the vectors.
