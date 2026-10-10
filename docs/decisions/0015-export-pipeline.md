# 0015 — Export pipeline details

- **Status:** Accepted
- **Date:** 2026-10-10

## Context
Step 7 implements ADR 0005's process model. Several smaller choices shape correctness, safety and the API contract. Full mechanics: [`docs/rendering/`](../rendering/README.md).

## Decision
- **Bundled font in `shared/fonts/`:** Inter SemiBold TTF (SIL OFL, licence alongside). Pillow can't rely on system fonts portably, and the step 9 Canvas preview must use the same file (ADR 0003).
- **Re-parse lyrics at submit:** the spec gets events with the final event anchored to the audio duration, so the worker needs no asset lookups.
- **Self-contained `job.json`:** the worker reads only its job directory plus the absolute paths in the spec. It can be run by hand (`python -m app.render <dir>`) for debugging.
- **Exact durations:** video = `frames / fps`; audio is trimmed with input `-ss` and the same `-t`, so the streams can't drift. fps comes from `shared/output-presets.json` (30) and the API rejects any other value.
- **Verification before publish:** ffprobe checks codecs, size and duration. The output is renamed into place only after it passes, so `completed` always means a valid file.
- **Static frame cache:** in step 7 one frame per active event is drawn and reused. Step 9 replaces this with per-frame drawing for effects.
- **Minimum clip 500 ms**, enforced by the API (`invalid_clip`) and mirrored in the frontend (`MIN_CLIP_MS`).
- **Lazy job manager:** created on first use from the request's (possibly overridden) settings and stored on `app.state`. The lifespan shuts it down, killing workers so no ffmpeg outlives the API.
- **DELETE semantics:** a queued or processing job → `cancelled` (still visible to GET); a finished job → forgotten (404). Files are removed in both cases. Always `204`.
- **Download name:** `lyra-<audio-stem>-<MmSSs>-<MmSSs>.mp4`, ASCII-only stem (≤ 60 characters), sent via `Content-Disposition`.
- **Error surface:** the worker writes only fixed, user-safe messages to `error.json`. ffmpeg stderr and tracebacks stay in log files.
- **Frontend:** the export dialog reads job state from TanStack Query, polling every 1 s while the job is active. The job ID lives in `editorStore`, so closing the dialog keeps tracking, and the trigger button shows "Exporting N%". A rights reminder is shown before every export (spec §10).

## Consequences
- The backend reads `shared/` by relative path; any container image must include it (KI-004).
- Job state is in memory only (ADR 0005). A restarted API forgets jobs and wipes `data/renders/`.
