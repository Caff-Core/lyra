# 0017 — Effects implementation in preview and exporter

- **Status:** Accepted
- **Date:** 2026-10-10

## Context
Step 9 implements contract v1 effects in both runtimes. They have to match the contract, stay fast enough at 1080p, and be provably the same in preview and export.

## Decision
- **Contract code is isolated:** `effects.py` / `effects.ts` contain only §4–§5 math and are tested against every golden effect vector. Drawing lives separately (`renderer.py` / `frame.ts`).
- **Per-glyph drawing only for `wave`:** other motions move the whole block, so whole lines are drawn. Equivalent under the contract, and kerning stays exact.
- **Exporter composition on a cropped RGBA layer** (block + padding for wave, descenders and rotated ends). This took wobble from 2.1× to 0.87× real time at 1080p. Rotation uses **bilinear** resampling: visually identical to bicubic in side-by-side crops and ~40 % faster.
- **Static fast path:** frames with opacity 1 and no motion reuse one cached frame per event, so "none" with no fade costs nothing extra.
- **Offsets snap to whole pixels in the exporter** (sub-pixel in Canvas). Up to 0.5 px of difference is accepted.
- **Preview at full output resolution** (CSS-scaled), so frames can be compared pixel for pixel with the export. Modern Canvas handles 1080p text redraws at 60 fps.
- **Paused preview redraws only on change**, and the rAF loop runs only while playing.
- **Request shape:** `defaultEffect` and `lineOverrides` (contract wire format) go in the render request. Unknown override event IDs → `422 invalid_override`. Lyrics changes clear overrides on the client.
- **Default effect** is now `none` with a 250 ms fade (contract default), so exports fade lines in and out by default, which step 7 didn't do.
- **Minimal UI in step 9:** a three-way motion picker so effects are usable now. Sliders and per-line overrides are step 10.

## Verification
Golden vectors pass in both runtimes. The browser-vs-export check at four frames gave bounding boxes within 1–2 px and centroids within 3 px at 1920×1080, for wave and wobble (details in `docs/rendering/`).

## Consequences
- Long wobble/wave exports run at roughly real time. A 5-minute clip takes about 4–5 minutes; more speed (e.g. multiprocessing frames) can come later if needed.
- The parity check is manual until the step 11 Playwright suite automates it.
