# 0005 — Render jobs run as separate OS processes

- **Status:** Accepted
- **Date:** 2026-10-10

## Context
Frame generation is CPU-bound Python. Running it in a thread inside the API process would compete with request handling for the GIL. Cancellation must reliably kill FFmpeg so no processes are orphaned.

## Decision
- Each render runs as `python -m app.render <job.json>` in its own process group.
- Frames are piped to `ffmpeg` stdin; audio is trimmed to the exact clip interval in the same FFmpeg invocation.
- Progress = frames written ÷ total frames, written to a progress file that the API reads.
- Cancel = kill the process group, then clean up the job directory.
- A job manager in the API process holds an in-memory registry and a FIFO queue limited by `LYRA_MAX_CONCURRENT_RENDERS`.
- Output is moved into place atomically before the job is marked `completed`, then checked with `ffprobe`.

## Alternatives considered
- **Thread or ProcessPool in the API:** harder to cancel cleanly and harder to clean up subprocesses.
- **Redis + RQ/Celery:** unnecessary for single-user use (ADR 0002).

## Consequences
- Job state is lost on API restart. A startup sweep removes leftover job directories.
