# 0009 — User-selectable output presets (video screen size)

- **Status:** Accepted
- **Date:** 2026-10-10

## Context
Users must be able to choose the video screen size for the target platform (desktop, mobile, etc.). The spec lists 16:9, 9:16 and 1:1 with an optional lower-resolution tier.

## Decision
Named presets, selected in the editor, apply to both preview and export:

| Preset | Aspect | 1080p tier | 720p tier | Typical use |
|---|---|---|---|---|
| Desktop | 16:9 | 1920×1080 | 1280×720 | YouTube, desktop players |
| Mobile | 9:16 | 1080×1920 | 720×1280 | Reels, TikTok, Shorts, Stories |
| Square | 1:1 | 1080×1080 | 720×720 | Feed posts |
| Portrait | 4:5 | 1080×1350 | 720×900 | Instagram/Facebook feed |

- The project stores `output: { preset, tier, width, height, fps }`. The backend validates that width and height match a known preset/tier pair; arbitrary dimensions are rejected.
- Font size, safe margins and vertical position scale with the canvas. Exact scaling rules go in the animation contract.
- The preview canvas keeps the preset's aspect ratio and fits it to the available space.

## Alternatives considered
- **Free-form custom dimensions:** deferred. Harder to validate, and layout edge cases multiply.

## Consequences
- Wrapping and safe-margin snapshot tests must cover every preset, especially Mobile (narrow) text wrapping.
