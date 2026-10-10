# Rendering pipeline

Living document. Describes how `POST /api/v1/renders` becomes an MP4. Decisions: [ADR 0005](../decisions/0005-render-job-execution.md) (process model), [ADR 0015](../decisions/0015-export-pipeline.md) (pipeline details). Timing, layout and effect rules are specified in the [animation contract](../animation-contract/README.md); this page describes the machinery.

## Flow

```
POST /renders ─► validate (assets, preset, clip, ffmpeg present)
              ─► re-parse LRC with the audio duration
              ─► JobManager.submit: data/renders/<jobId>/job.json, status "queued"
monitor loop ─► python -m app.render <jobDir>   (own process group)
worker       ─► for each frame: source time → active event → effect state → RGB frame → ffmpeg stdin
             ─► ffmpeg: H.264 + AAC + faststart → output.partial.mp4
             ─► ffprobe verification → rename to output.mp4 → exit 0
monitor loop ─► status "completed", progress 100, downloadUrl set
```

## Timing (animation contract v1 §2)

| Quantity | Formula |
|---|---|
| Frame count | `roundHalfUp((endMs - startMs) * fps / 1000)`, minimum 1 |
| Video duration | `frames / fps` (also used for the audio `-t`, so the two streams match) |
| Frame source time | `startMs + i * 1000 / fps` (lyric lookup always uses **source** time) |
| Active event | Last event with `startMs ≤ t + offsetMs`, if `t + offsetMs < endMs`; otherwise none. Positive offset = lyrics earlier. |

A clip starting partway through a line shows that line on frame 0. This is tested in `tests/test_renderer.py`.

## Static text layout (animation contract v1 §3)

| Rule | Value |
|---|---|
| Font | `shared/fonts/inter/Inter-SemiBold.ttf` (OFL) |
| Base size | `roundHalfUp(68 × min(width, height) / 1080)` — 68 px at every 1080p preset, 45 px at 720p |
| Horizontal margins | 8 % of the width on each side |
| Wrapping | Greedy by words, measured with the font. Words wider than a line are split by character. |
| Line height | 1.25 × font size; the block is centred vertically |
| Fit | If lines × line height > 80 % of the height, shrink by 10 % steps, down to 50 % of the base size |
| Colours | Background `#111827`, text `#FFFFFF` (configurable in step 10) |
| Anchor | Each line is drawn centred (`anchor="mm"`) at the frame's horizontal centre |

## Frame drawing (contract v1 §6)

`FrameRenderer.frame_at(t)` in `app/services/renderer.py`:

1. Find the active event. No event, or a break → the cached background frame.
2. Layout per event (wrap, font, line x, baselines, per-glyph x), cached for the current event only.
3. Pick the effect: `lineOverrides[event.id]`, else `defaultEffect`. Evaluate it (`app/services/effects.py`).
4. **Static fast path:** opacity 1 with no motion → one cached frame per event.
5. Otherwise draw onto a transparent RGBA layer **cropped to the text block**, with padding for wave displacement, descenders and the rotated line ends:
   - `wave` draws code point by code point at prefix-advance x plus `glyphDy`; other motions draw whole lines (equivalent under the contract, and kerning stays exact).
   - Opacity scales the layer's alpha with a lookup table.
   - Rotation: `layer.rotate(−degrees, BILINEAR, center=(cx, cy))`. Pillow is counter-clockwise-positive; bilinear looked identical to bicubic at 1080p and is ~40 % faster.
   - The layer is pasted at its offset plus `(dx, dy)`, **rounded to whole pixels** (the preview draws sub-pixel, so they can differ by ≤ 0.5 px).

## FFmpeg invocation

```
ffmpeg -hide_banner -loglevel error -y
  -f rawvideo -pix_fmt rgb24 -s WxH -framerate FPS -i pipe:0
  -ss START_S -t DURATION_S -i <audio>
  -map 0:v:0 -map 1:a:0
  -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p
  -c:a aac -b:a 192k -t DURATION_S -movflags +faststart -f mp4 output.partial.mp4
```

Always an argument array, never a shell string. ffmpeg's stderr goes to `ffmpeg.log` in the job directory and never to the API response.

## Verification

Before the rename, ffprobe must report `h264` video, `aac` audio, the requested width × height, and a duration within ±0.15 s of `frames / fps`. On mismatch the job fails with `output_invalid`.

Clips ending at the very end of a song can carry up to ~0.1 s less audio than video. Encoder padding makes the reported source duration slightly longer than the real samples. That's within tolerance and inaudible.

## Job directory (`data/renders/<jobId>/`)

| File | Written by | Purpose |
|---|---|---|
| `job.json` | API | `RenderSpec`: everything the worker needs (resolved paths, events, clip, output, style) |
| `progress.json` | worker | `{framesWritten, totalFrames}`, atomically replaced about every 0.25 s |
| `error.json` | worker | User-safe `{code, message}` on failure |
| `output.partial.mp4` → `output.mp4` | ffmpeg / worker | Result, renamed only after verification |
| `ffmpeg.log`, `worker.log` | ffmpeg / worker | Diagnostics, server-side only |

## Job lifecycle

| From | Event | To |
|---|---|---|
| — | `POST /renders` | `queued` |
| `queued` | slot free (`LYRA_MAX_CONCURRENT_RENDERS`, default 1) | `processing` |
| `processing` | worker exit 0 and `output.mp4` present | `completed` (progress 100) |
| `processing` | non-zero exit | `failed` (`error` from `error.json`, else `internal_error`) |
| `queued` / `processing` | `DELETE` | `cancelled`: process group gets SIGTERM, then SIGKILL after 3 s; directory removed |
| `completed` / `failed` / `cancelled` | `DELETE` | forgotten (404 afterwards); directory removed |
| finished | older than `LYRA_RETENTION_HOURS` | swept |
| any | API shutdown | running jobs killed; the next startup wipes `data/renders/` |

## Performance (reference, dev machine)

| Clip | Effect | Wall time | vs real time |
|---|---|---|---|
| 14 s, 1080×1920 | none (cached frames) | 3.3 s | 0.24× |
| 20 s, 1920×1080 | wave, intensity 0.6 | 14.2 s | 0.71× |
| 20 s, 1920×1080 | wobble, intensity 0.6 | 17.3 s | 0.87× |

Worst case for a 5-minute clip is about 4–5 minutes. Rotation dominated wobble until the text layer was cropped to the block and switched to bilinear resampling (42 s → 17 s).

## Preview/export parity check (step 9)

Method: render frames 3, 9, 36 and 60 of a 0:04–0:07 clip in the browser preview (`canvas.toDataURL` at full resolution) and in the exported MP4 (`ffmpeg -vf select=eq(n\,N)`), then compare text masks (luminance > 128).

| Motion | Text-mask IoU | Centroid offset | Bounding boxes |
|---|---|---|---|
| wave | 0.89–0.90 | 1.0–1.8 px | within 1 px |
| wobble | 0.82–0.83 | 1.7–2.9 px | within 2 px |

Frame 3 (100 ms into a line) is mid-fade in both. The preview's peak luminance is exactly the contract value (smoothstep(0.4) = 0.352 → 105); the export reads 116 after H.264/yuv420 encoding. IoU below 1 comes from anti-aliasing and compression at glyph edges (contract §9), not from misplacement. Automating this check is part of the step 11 Playwright suite.

## Changelog

- 2026-10-10 — Static export pipeline (step 7).
- 2026-10-10 — Timing and layout now defined by the animation contract v1; frame count uses round-half-up (step 8).
- 2026-10-10 — Effects (fade, wave, wobble), cropped-layer composition, performance and parity results (step 9).
