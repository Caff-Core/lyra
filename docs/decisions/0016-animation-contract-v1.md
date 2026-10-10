# 0016 — Animation contract v1 and an independent reference implementation

- **Status:** Accepted
- **Date:** 2026-10-10

## Context
ADR 0003 requires golden vectors shared by both runtimes. Generating them from the backend would only prove the backend agrees with itself. Several numeric details silently differ between Python and JavaScript, and the effect formulas weren't fixed yet. Spec: [`docs/animation-contract/v1.md`](../animation-contract/v1.md).

## Decision
- **Third implementation as the oracle:** `shared/tools/golden_vectors.py` is stdlib-only and imports nothing from either app. It generates `shared/golden-vectors.json`. The backend suite also runs it with `--check` to catch a stale file.
- **Round half up everywhere** (`floor(x + 0.5)`). Python `round()` is banker's rounding and disagrees with JS on exact `.5`. The vectors include exact-half cases, and the backend `frame_count` was fixed to match.
- **`fontSize` is in px at a 1080 short side,** so a project looks the same at 720p and 1080p and across presets. The default 68 reproduces step 7's output.
- **Smoothstep fades** over `min(entry, exit)`. They look softer than linear, stay deterministic, and overlapping fades on short lines degrade gracefully.
- **Motion phase from the line's appearance** (`s = elapsed / 1000`): every line starts the same way, and wobble starts at rest.
- **Clockwise-positive rotation in screen space,** with the Pillow sign flip written down explicitly, because Pillow and Canvas use opposite conventions.
- **Vertical placement through the font's ascent/descent metrics,** not Canvas `textBaseline = "middle"`, which uses the em square.
- **Glyph = code point,** positioned by prefix advance and indexed across wrapped lines as if joined by single spaces.
- **Versioning:** any output change = a new contract version + regenerated vectors + both runtimes in one commit. Purely additive options may extend the current version.

## Alternatives considered
- **Vectors generated from the backend:** circular.
- **Linear fades** (the spec's example): harsher, and no simpler to test.
- **Absolute media time as motion phase** (the spec's example): lines would start at arbitrary phases, so the same line looks different depending on when it plays.

## Consequences
- Step 9 must pass the effect vectors in both runtimes before the preview and export can be considered matching.
- Wrap points and glyph x depend on font measurement and aren't vectorised. They're covered by per-runtime tests and step 10 snapshots; the export is authoritative.
