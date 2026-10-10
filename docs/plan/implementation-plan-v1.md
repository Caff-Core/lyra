# Implementation Plan — Lyra MVP (v1)

- **Status:** Agreed 2026-10-10
- **Supersedes:** —
- **Source:** [`../spec/LYRA_SPEC.md`](../spec/LYRA_SPEC.md), refined in an architect session. Decisions are recorded in [`../decisions/`](../decisions/).

## What we are building

A single-user, local-first web app for making lyric videos. The user uploads audio and an `.lrc` file, picks one clip range, chooses an output preset (desktop, mobile, square, portrait), sets style and line-level effects, previews on a Canvas synced to the audio clock, and exports a real H.264/AAC MP4. The FastAPI backend parses and validates the files and renders frames with Pillow/NumPy, piped into an `ffmpeg` subprocess. Effect formulas are implemented in both TypeScript and Python, and a shared golden-vector fixture keeps them in agreement.

## Steps

| # | Step | Done when |
|---|---|---|
| 1 | Monorepo restructure: single git repo at `lyra/`, root `.gitignore`, `.env.example`, README, docs layout | Repo initialised, docs index in place |
| 2 | Fix dependencies: remove `moviepy` and PyPI `ffmpeg`; add `pydantic-settings`, dev `pytest` and `httpx`; frontend add `@tanstack/react-query`, `vitest`, `@testing-library/react` | Both projects install and start |
| 3 | Backend core: `core/config.py` with settings, `/api/v1/health` including an ffmpeg check, consistent error JSON | Health endpoint green, tests pass |
| 4 | `parse_lrc()`: normalized ms, multi-timestamps, metadata, offset, BOM, blank lines as breaks, final-event end | Full pytest coverage of spec §11 parser cases |
| 5 | Upload endpoints: audio (validated with `ffprobe`), lyrics (returns events), `GET` lyrics; synthetic 20 s fixture | API tests pass with fixture and corrupt files |
| 6 | Frontend editor: upload panel, audio player, lyric list (active highlight, click to seek), clip range selector, offset nudge, output preset picker; Zustand store and API client | Manual flow works in the browser |
| 7 | Static export: render subprocess, frame generator, ffmpeg pipe, exact audio trim; status polling, progress, download, cancel | **Phase 1:** a downloaded MP4 is in sync and passes `ffprobe` checks |
| 8 | Animation contract `docs/animation-contract/v1.md` and `shared/golden-vectors.json` | Contract reviewed |
| 9 | Effects in both runtimes (fade, wave, wobble) passing the golden vectors; Canvas preview from rAF reading `audio.currentTime` | Both suites pass the vectors |
| 10 | Style panel, effect panel, line overrides; wrapping and safe margins per preset; snapshot tests at fixed timestamps | **Phase 2:** effects match in preview and export |
| 11 | Polish: responsive layout, accessibility, waveform (optional), Dockerfile, setup docs | **MVP definition of done** (spec §13) |

## Assumptions

- `ffmpeg` and `ffprobe` are on PATH; the backend returns an actionable error if not.
- One or two open-licence bundled fonts to start (Inter plus one display face).
- Export defaults: 30 fps; audio ≤ 15 min, clip ≤ 5 min (configurable).
- LRC `[offset:]`: positive values make lyrics appear earlier (common convention); documented and tested.
- API routes are versioned under `/api/v1/…` (existing scaffold) rather than the spec's `/api/…`.
