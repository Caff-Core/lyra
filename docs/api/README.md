# API reference

Living document. Conventions (versioning, camelCase, error envelope) are in [ADR 0011](../decisions/0011-api-conventions.md). Live OpenAPI docs are at `/docs` while the backend runs.

All errors use `{"error": {"code", "message", "details"}}`.

## `GET /api/v1/health`

Always `200`. `status` is `ok`, or `degraded` when ffmpeg/ffprobe are missing.

```json
{ "status": "ok", "version": "0.1.0", "ffmpeg": { "available": true, "version": "7.1.5" }, "ffprobe": { "available": true, "version": "7.1.5" } }
```

## `POST /api/v1/assets/audio`

Multipart form with a single field, `file`. Accepts `.mp3`, `.wav`, `.m4a`. → `201`

```json
{
  "id": "aud_8bce6287…", "filename": "tone-20s.mp3", "sizeBytes": 80474,
  "durationMs": 20062, "container": "mp3", "codec": "mp3",
  "sampleRate": 22050, "channels": 1, "createdAt": "2026-10-10T19:32:41Z"
}
```

| Status | `code` | When |
|---|---|---|
| 413 | `file_too_large` | Over `LYRA_MAX_AUDIO_MB` (`details.maxBytes`) |
| 415 | `unsupported_media_type` | Wrong extension, or content signature doesn't match it |
| 422 | `invalid_audio` | ffprobe can't decode it, finds no audio stream, or no duration |
| 422 | `audio_too_long` | Over `LYRA_MAX_AUDIO_DURATION_S` (`details.durationMs`, `details.maxDurationMs`) |
| 503 | `ffmpeg_unavailable` | ffprobe not installed or not found |

## `POST /api/v1/assets/lyrics`

Multipart form with a single field, `file`. Accepts `.lrc` (UTF-8). → `201`

```json
{
  "id": "lrc_f2e78b16…", "filename": "tone-20s.lrc", "sizeBytes": 230, "createdAt": "…",
  "metadata": { "title": "Lyra Test Tone", "artist": "Lyra", "album": null, "author": "Lyra fixtures", "offsetMs": 0, "tags": {} },
  "events": [{ "id": "evt_0", "startMs": 0, "endMs": 4000, "text": "Lyra test tone begins" }],
  "warnings": []
}
```

Without an audio reference, the final event ends 5 s after it starts. Use the GET below with `audioId` to anchor it to the audio's end.

| Status | `code` | When |
|---|---|---|
| 413 | `file_too_large` | Over `LYRA_MAX_LYRICS_KB` |
| 415 | `unsupported_media_type` | Not `.lrc` |
| 422 | `invalid_lrc` | Parse failure; `details.line` is the 1-based line, or `null` |

Parsing rules: [`docs/lrc-parsing/`](../lrc-parsing/README.md).

## `GET /api/v1/assets/lyrics/{lyricsId}?audioId={audioId}`

Re-parses the stored LRC and returns the same shape as the upload response. With `audioId`, the final event ends at that audio's `durationMs`.

| Status | `code` | When |
|---|---|---|
| 404 | `asset_not_found` | Unknown, malformed or expired lyrics or audio ID |

## `POST /api/v1/renders`

Queues an MP4 export. Body (the project):

```json
{
  "audioId": "aud_…", "lyricsId": "lrc_…",
  "clip": { "startMs": 6000, "endMs": 15000 },
  "offsetMs": 0,
  "output": { "preset": "mobile", "tier": "1080p", "width": 1080, "height": 1920, "fps": 30 },
  "defaultEffect": { "motion": "wave", "intensity": 0.35, "speed": 1.0, "enterMs": 250, "exitMs": 250 },
  "lineOverrides": { "evt_3": { "motion": "wobble", "intensity": 0.6, "speed": 1.5, "enterMs": 0, "exitMs": 400 } }
}
```

`defaultEffect` and `lineOverrides` are optional. Defaults: `{motion: "none", intensity: 0.35, speed: 1, enterMs: 250, exitMs: 250}` and `{}`. Ranges are in [animation contract v1 §4](../animation-contract/v1.md); out-of-range values are rejected, not clamped.

→ `202`, with a job (same shape as GET below).

| Status | `code` | When |
|---|---|---|
| 404 | `asset_not_found` | Audio or lyrics unknown or expired |
| 422 | `invalid_clip` | Ends after the audio, shorter than 500 ms, or longer than `LYRA_MAX_CLIP_DURATION_S` |
| 422 | `invalid_output` | width/height/fps don't match the preset and tier in `shared/output-presets.json` |
| 422 | `invalid_override` | A `lineOverrides` key isn't an event ID of these lyrics (`details.eventIds`) |
| 422 | `validation_error` | Schema violations (negative start, `offsetMs` outside ±5000, unknown preset, effect values out of range) |
| 503 | `ffmpeg_unavailable` | ffmpeg or ffprobe missing |

## `GET /api/v1/renders/{jobId}`

```json
{ "jobId": "job_…", "status": "processing", "progress": 42, "downloadUrl": null, "error": null, "createdAt": "…" }
```

`status`: `queued` | `processing` | `completed` | `failed` | `cancelled`. `progress` is 0–100 and reaches 100 only when completed. `downloadUrl` is set only when completed. `error` is `{code, message}` when failed (`ffmpeg_failed`, `output_invalid`, `internal_error`). Poll every 1–2 s. `404 render_not_found` for unknown or forgotten jobs.

## `GET /api/v1/renders/{jobId}/download`

The MP4 (`video/mp4`, attachment named `lyra-<song>-<start>-<end>.mp4`). `409 render_not_ready` unless completed.

## `DELETE /api/v1/renders/{jobId}`

`204`. A queued or processing job is cancelled (GET then shows `cancelled`); a finished job is forgotten (GET then 404). Files are deleted either way.

Pipeline details: [`docs/rendering/`](../rendering/README.md).

## Not provided (by design)

- **Audio download or streaming:** the browser plays the user's local `File` through an object URL; the server never sends audio back (ADR 0013).

## Changelog

- 2026-10-10 — Health (step 3); asset uploads and lyrics fetch (step 5); renders (step 7); effects in render requests (step 9).
