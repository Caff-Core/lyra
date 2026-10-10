# 0007 — Dependency choices

- **Status:** Accepted — amended by [0010](0010-test-tooling.md)
- **Date:** 2026-10-10

## Context
The initial scaffold included `moviepy` (a competing rendering approach) and the PyPI package `ffmpeg`, which is neither the FFmpeg binary nor `ffmpeg-python`. Spec §13 asks for a modest dependency count.

## Decision
**Backend**
- Remove `moviepy` and `ffmpeg` (PyPI).
- Call the system `ffmpeg`/`ffprobe` binaries via `subprocess` with argument arrays. The paths can be configured with `LYRA_FFMPEG_PATH` and `LYRA_FFPROBE_PATH`.
- Keep `fastapi[standard]`, `pillow`, `numpy`. Add `pydantic-settings`. Dev: `pytest`, `httpx`.

**Frontend**
- Keep `@tanstack/react-router` (routing), `zustand` (editor state), `zod` (runtime validation of API responses), `axios`.
- Add `@tanstack/react-query` (server state: uploads, job polling).
- Dev: `vitest`, `@testing-library/react`.

## Consequences
- FFmpeg is a documented system prerequisite (see `docs/setup/`).
