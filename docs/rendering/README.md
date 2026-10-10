# Rendering pipeline

Living document. Describes how `POST /api/v1/renders` becomes an MP4. Decisions: [ADR 0005](../decisions/0005-render-job-execution.md) (process model), [ADR 0015](../decisions/0015-export-pipeline.md) (pipeline details). Timing, layout and effect rules are specified in the [animation contract](../animation-contract/README.md); this page describes the machinery.

## Flow

```
POST /renders ─► validate (assets, preset, clip, ffmpeg present)
              ─► re-parse LRC with the audio duration
              ─► JobManager.submit: data/renders/<jobId>/job.json, status "queued"
monitor loop ─► python -m app.render <jobDir>   (own process group)
worker       ─► for each frame: source time → active event → cached RGB frame → ffmpeg stdin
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

Frames are cached per active event (static text = identical frames), and only the last frame is kept in memory.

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

## Performance (reference)

About 3.3 s wall time for a 14 s 1080×1920 clip on the dev machine (≈130 fps, static text). Frame caching means encoding dominates. Effects (step 9) remove that cache, so expect it to become slower.

## Changelog

- 2026-10-10 — Static export pipeline (step 7).
- 2026-10-10 — Timing and layout now defined by the animation contract v1; frame count uses round-half-up (step 8).
