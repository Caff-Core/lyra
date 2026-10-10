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

## Not provided (by design)

- **Audio download or streaming:** the browser plays the user's local `File` through an object URL; the server never sends audio back (ADR 0013).

## Changelog

- 2026-10-10 — Health (step 3); asset uploads and lyrics fetch (step 5).
