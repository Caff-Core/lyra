# Lyra — AI Coding Agent Project Specification

> **Purpose:** Build Lyra, a browser-based lyric video editor that synchronizes timestamped LRC lyrics with uploaded audio, lets users select a portion of the song, customize animated lyrics, preview the result, and export a playable MP4.

## 1. Product overview

Lyra is a web application for creating short or full-length lyric videos without a traditional video editor. A user uploads an audio file and a matching `.lrc` file, chooses a start and end time, selects a visual style and text effects, previews the synchronized result, then exports a video containing the trimmed audio and animated lyrics.

**Primary users:** creators making social clips, musicians, and people who want simple lyric videos.

**Product principles:** accurate synchronization; preview/export consistency; approachable controls; responsive editing; reliable exports; privacy-aware file handling.

### MVP success criteria

1. Upload one supported audio file and one valid LRC file.
2. Parse and display timestamped lyric lines in a timeline/list.
3. Play audio and show the correct lyric at its timestamp.
4. Choose a start/end range and render only that section, with correct timing offsets.
5. Apply line-level fade, wave, or wobble animations and global text/background styling.
6. Preview animations in the browser and export a synchronized H.264/AAC MP4.
7. Show render progress and provide a downloadable file or an actionable error.

## 2. Technology stack

| Layer | Technology | Role |
|---|---|---|
| Frontend | React, TypeScript, Vite | Editor interface |
| UI | Tailwind CSS, shadcn/ui, Lucide icons | Components and styling |
| Frontend state | Zustand (or React state for MVP) | Editor project and playback state |
| Audio playback | HTMLAudioElement / Web Audio API | Play, pause, seek, optional waveform |
| Preview | Canvas 2D (recommended) | Time-driven lyric drawing and effects |
| Backend | Python 3.12+, FastAPI, Pydantic | Validation, uploads, project config, render API |
| Rendering | FFmpeg and Pillow/NumPy (or equivalent deterministic frame generator) | Video/audio composition and encoding |
| Job execution | In-process development worker initially; separate worker/queue for production | Long-running exports |
| Database | None for MVP; PostgreSQL later | Persistent projects, user accounts, job metadata |
| Storage | Local temporary directories in development; object storage later | Uploaded assets and outputs |
| Tests | pytest, Vitest/React Testing Library, Playwright | Unit, integration, and end-to-end tests |

**Key implementation constraint:** the frontend preview and Python export must implement the *same documented effect formulas*, easing, timing and layout conventions. Use deterministic time `t` instead of frame-to-frame incremental state. A browser preview may be approximate for font rasterization; export must match its timing and positioning closely.

## 3. User workflow

1. Open Lyra and start a project.
2. Upload an audio file (`.mp3`, `.wav`, `.m4a`; actual codec must be probed) and matching `.lrc`.
3. Lyra validates both files and parses the LRC timestamps.
4. See an audio player, optional waveform, synchronized lyric list and editable clip range.
5. Select a preset aspect ratio (16:9, 9:16, or 1:1), background, font, color and size.
6. Apply a default effect to all lines and optionally override individual lines.
7. Play/seek in the browser to preview lyrics and animations.
8. Export MP4, watch progress, then download the result.

## 4. MVP features and behavior

### 4.1 Asset upload

- Drag/drop and file picker for audio and `.lrc`.
- Display filename, duration, upload status, validation errors.
- Check MIME/signature where practical, extension, size limits and decoded media with `ffprobe`.
- Initial configurable limits: audio 100 MB, LRC 1 MB, duration 15 minutes. Treat these as product defaults, not guarantees.
- Store uploads under server-generated opaque IDs, never user-supplied filesystem paths.

### 4.2 LRC parsing and timing

Support standard lines like:

```lrc
[ar:Example Artist]
[ti:Example Song]
[offset:0]
[00:12.50]Walking through the rain
[00:16.20]Thinking of yesterday
[00:20.80]Everything will be alright
```

- Parse `[mm:ss.xx]` and common precision variants; normalize to integer milliseconds.
- Allow multiple timestamps on one lyric line, e.g. `[00:10.00][00:20.00]Chorus`.
- Ignore or separately capture metadata tags (`ar`, `ti`, `al`, `by`, `offset`). Apply `[offset:...]` consistently and document its sign convention; use tests for positive and negative offsets.
- Sort events by timestamp, retaining stable ordering for ties; skip or explicitly represent empty lines as lyric breaks.
- Reject malformed files with useful errors; handle UTF-8 with BOM.
- Line duration is next lyric start minus current start, with the final line ending at audio end (or a configurable max hold).
- MVP is **line-synchronized**, not word-synchronized. Do not claim word-by-word karaoke without enhanced timestamps or alignment.
- A clip from 30 s to 90 s uses `localTime = originalTime - 30 s`. A line that started before the clip but remains active at 30 s must be visible at the clip start.

### 4.3 Clip selection

- Start/end time inputs plus draggable range controls.
- Validate `0 <= start < end <= audioDuration`.
- Seek and preview at original song time; export frames use local clip time while lyric lookup uses original time.
- Export audio is precisely trimmed to the same source range as the video.

### 4.4 Text effects

**MVP effects:**

- `none`: static text.
- `fade`: opacity transition at lyric entry/exit.
- `wave`: periodic vertical displacement of characters.
- `wobble`: periodic translation and/or rotation of characters or the line.

Each effect must expose a small, validated set of parameters: `intensity`, `speed`, `enterMs`, `exitMs` as appropriate. Defaults should be usable without manual tuning. Use a fixed seed or deterministic formulas if randomness is introduced.

Example formulas (illustrative; choose one canonical implementation and test both runtimes):

- Wave character displacement: `dy = amplitudePx * sin(2π * frequencyHz * t + characterIndex * phaseStep)`.
- Wobble rotation: `angle = maxAngleRad * sin(2π * frequencyHz * t + phase)`.
- Fade entry: `opacity = clamp((lineElapsedMs / enterMs), 0, 1)`; fade exit uses remaining line duration. Combine with `min(entryOpacity, exitOpacity)`.

Animations must remain tied to media time after pausing or seeking. Avoid accumulating motion based on requestAnimationFrame counts.

### 4.5 Appearance

- Solid-color background initially; gradient/image backgrounds later.
- Text content sourced from LRC, with font family from an approved bundled font list, size, color, alignment and vertical placement.
- Optional text shadow/outline for contrast.
- Canvas dimensions: 1920×1080 (16:9), 1080×1920 (9:16), 1080×1080 (1:1), with optional lower-resolution export preset.
- Ensure wrapping and safe margins; use explicit font metrics or a shared text layout contract.

### 4.6 Timeline and editor

- Audio play/pause, seek, current time/duration, selection start/end.
- Scrollable lyric list with timestamps; highlight active line.
- Click a lyric to seek to it.
- Apply a global effect; optionally override a selected lyric event.
- Keep controls accessible by keyboard and labels; avoid relying on color alone.

### 4.7 Export

- Output MP4 with H.264 video and AAC audio, `yuv420p` pixel format, fast-start metadata (`+faststart`).
- Default 30 frames per second; choose 24/30/60 later if needed.
- FFmpeg handles encoding/muxing. Do not block the FastAPI event loop while rendering.
- Show `queued`, `processing`, `completed`, `failed`, `cancelled` states and progress percent where measurable.
- Generate a temporary downloadable artifact and delete it according to a retention policy (e.g. 24 hours).
- Handle cancellation and subprocess cleanup; avoid orphaned files/processes.

## 5. Suggested frontend screens

**Editor page layout:** top bar (project name, export), left sidebar (assets, style, effects), central 16:9 or 9:16 preview, bottom playback controls/timeline, right or collapsible lyric list. On small screens, use tabs/panels instead of squeezing all controls into columns.

**Suggested React components:**

```text
AppShell
UploadPanel
AudioPlayer
ClipRangeSelector
LyricTimeline
LyricList
PreviewCanvas
StylePanel
EffectPanel
ExportDialog
RenderProgress
```

Use shadcn/ui components such as Button, Card, Tabs, Slider, Select, Input, Dialog, Progress, Tooltip, ScrollArea, Toast/Sonner. Use React Query/TanStack Query for server requests if useful. Keep playback `currentTime` updated without re-rendering the entire component tree at animation-frame frequency; render canvas via refs and `requestAnimationFrame`.

## 6. Data contracts

All timestamps use **integer milliseconds**, never floating-point seconds in persistent/API project models. IDs are opaque strings/UUIDs.

Example project configuration:

```json
{
  "assetId": "aud_123",
  "lyricsId": "lrc_123",
  "clip": { "startMs": 30000, "endMs": 90000 },
  "output": { "width": 1920, "height": 1080, "fps": 30 },
  "style": {
    "backgroundColor": "#111827",
    "fontFamily": "Inter",
    "fontSize": 68,
    "textColor": "#FFFFFF",
    "verticalPosition": 0.55,
    "textAlign": "center"
  },
  "defaultEffect": {
    "type": "wave",
    "intensity": 0.35,
    "speed": 1.0,
    "enterMs": 250,
    "exitMs": 250
  },
  "lineOverrides": {
    "line_3": { "type": "fade", "intensity": 1.0, "speed": 1.0, "enterMs": 400, "exitMs": 400 }
  }
}
```

Example normalized lyric event:

```json
{
  "id": "line_3",
  "startMs": 20800,
  "endMs": 25100,
  "text": "Everything will be alright"
}
```

Do not assume IDs stay stable across reparsing unless generated deterministically or stored with the project.

## 7. Proposed FastAPI endpoints

| Method | Route | Behavior |
|---|---|---|
| `POST` | `/api/assets/audio` | Multipart upload; returns audio asset ID, duration and metadata |
| `POST` | `/api/assets/lyrics` | Multipart upload; returns lyrics ID, metadata and normalized lines |
| `GET` | `/api/assets/lyrics/{lyrics_id}` | Fetch parsed lyric events |
| `POST` | `/api/renders` | Validate project config, enqueue export; returns job ID |
| `GET` | `/api/renders/{job_id}` | Job state, progress, error and download availability |
| `GET` | `/api/renders/{job_id}/download` | Download completed MP4 |
| `DELETE` | `/api/renders/{job_id}` | Request cancellation / cleanup |
| `GET` | `/api/health` | Health status |

Example render response:

```json
{
  "jobId": "job_123",
  "status": "queued",
  "progress": 0,
  "downloadUrl": null,
  "error": null
}
```

MVP can poll `GET /api/renders/{job_id}` every 1–2 seconds. WebSockets or Server-Sent Events can be introduced later for progress. Return consistent error JSON, validate with Pydantic, and generate OpenAPI documentation automatically.

## 8. Rendering design

**Recommended MVP strategy:** Python generates deterministic RGBA frames of the selected text at time `t` using Pillow and NumPy, then streams or pipes frames to FFmpeg, which combines them with the trimmed audio and encodes MP4. Optimize later using cached text glyphs/layers, FFmpeg filters, or a dedicated rendering pipeline.

Render algorithm:

1. Validate asset ownership/existence, clip bounds, dimensions, effect settings, and audio duration.
2. Load parsed lyrics and resolve the active line at source time `clip.startMs + frameIndex * 1000 / fps`.
3. Calculate effects from that exact source/media time and the line's start/end time.
4. Draw the background, text shadow/outline, and transformed glyphs into the frame.
5. Encode frames at a constant frame rate.
6. Trim and mux audio to the exact clip interval; verify resulting duration, streams, and synchronization with `ffprobe`.
7. Atomically mark the job complete and expose its output.

Important: browser CSS effects cannot simply be sent to FFmpeg and expected to render identically. Specify an effect model and implement it in both preview and exporter, with visual regression tests on representative timestamps. Prefer a small number of consistent effects over many mismatched ones.

**Alternative for later:** browser-based rendering via Remotion or a headless Chromium pipeline could reuse React animation logic, but adds a Node rendering service. Do not introduce this complexity without a reason.

## 9. Backend structure

```text
lyra/
├── frontend/
│   ├── src/
│   │   ├── components/editor/
│   │   ├── components/ui/
│   │   ├── hooks/
│   │   ├── lib/api.ts
│   │   ├── lib/animation.ts
│   │   ├── stores/editorStore.ts
│   │   └── types/
│   ├── package.json
│   └── vite.config.ts
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/{assets,lyrics,renders}.py
│   │   ├── schemas/{project,lyrics,render}.py
│   │   ├── services/{lrc_parser,media_probe,renderer}.py
│   │   ├── jobs/manager.py
│   │   └── core/config.py
│   ├── tests/
│   └── pyproject.toml
├── docs/
│   └── animation-contract.md
├── .env.example
├── .gitignore
└── README.md
```

## 10. Nonfunctional requirements

- **Security:** validate uploads, enforce size/duration limits, restrict CORS origins, sanitize metadata, never interpolate filenames into shell commands, use subprocess argument arrays, reject unsafe file paths, and apply rate limits/quotas before public deployment.
- **Privacy:** uploads may contain copyrighted/private media; don't publish them. Clearly state retention. Do not assume users have distribution rights; show a reminder before export/public sharing.
- **Performance:** smooth playback and preview; rendering occurs outside request handlers. Avoid generating a full-resolution frame on every frontend React render.
- **Reliability:** cleanup temporary files after success, failure, timeout, or cancellation; guard concurrent job counts; limit CPU/memory consumption.
- **Compatibility:** recent Chrome, Firefox, Edge and Safari; account for browser audio autoplay restrictions.
- **Observability:** structured logs with job IDs, render duration, FFmpeg exit status and meaningful errors without leaking filesystem paths.
- **Accessibility:** keyboard-operable transport and range controls, focus states, semantic labels, reduced-motion option for the editor UI.
- **Deployment:** Docker for API/worker with FFmpeg and bundled fonts; static frontend hosting; production object storage and durable queue if scaling.

## 11. Testing and acceptance scenarios

- Parse basic LRC, duplicate timestamps, metadata, offset, blank lines, UTF-8 BOM, malformed input, and final lyric timing.
- Upload unsupported/corrupt files and verify readable errors.
- Play/seek at lyric boundaries; correct lyric changes on time.
- Export a clip beginning halfway through an active lyric; ensure the line appears immediately.
- Export a clip ending halfway through a lyric; video and audio stop at the chosen end.
- Render `none`, `fade`, `wave`, `wobble` at fixed timestamps and compare output snapshots to expected frames.
- Verify `ffprobe` reports H.264 video, AAC audio, expected resolution, FPS and approximately expected duration (allow codec/frame rounding).
- Check vertical video text wrapping and safe margins.
- Cancel a render; ensure job state and subprocess/file cleanup.
- Attempt invalid ranges and excessive dimensions; ensure API rejects them.
- Confirm preview/export synchronization with a known test audio/LRC fixture.

## 12. Implementation roadmap

### Phase 1 — Working vertical slice

- Scaffold React/TypeScript/Vite/shadcn and FastAPI.
- Implement upload and LRC parser with tests.
- Build audio playback, lyric list and clip selection.
- Export a basic MP4 with static centered lyrics and audio.

**Done when:** a user can upload files, select a clip and download a synchronized MP4.

### Phase 2 — Effects and preview

- Define shared animation contract and effect parameters.
- Build Canvas preview using the audio playback clock.
- Add fade, wave and wobble in preview and renderer.
- Add style controls, line overrides and aspect ratio presets.

**Done when:** effects appear at matching timestamps in preview and export.

### Phase 3 — Product polish

- Timeline waveform, error recovery, export progress, cancellation, responsive layout.
- Performance improvements, test coverage, Docker setup and documentation.

### Phase 4 — Optional future capabilities (not MVP)

- Accounts, PostgreSQL project persistence, saved drafts and cloud storage.
- Word-level karaoke with enhanced LRC or alignment tooling.
- Background images/videos, transitions, templates, fonts and per-word effects.
- Undo/redo, project import/export, social platform presets, multi-track editing.
- Durable queue (e.g. Redis + Celery/RQ), horizontal workers and share links.

## 13. Coding agent instructions

1. **Build incrementally.** First deliver an end-to-end static lyric video, then effects.
2. **Use strict TypeScript and typed Pydantic models.** Keep API schemas explicit.
3. **Keep time in milliseconds.** Convert to seconds only at audio/FFmpeg boundaries.
4. **Do not fake exports or progress.** The downloaded MP4 must contain the requested audio clip and correctly timed lyrics.
5. **Use actual FFmpeg subprocess execution.** Report actionable errors when FFmpeg is absent.
6. **Write tests alongside parsers, timing, effects and API routes.** Include sample synthetic fixtures that are safe to distribute.
7. **Keep MVP dependency count modest.** Avoid PostgreSQL, authentication, Redis and distributed rendering until needed.
8. **Document setup.** Provide installation, environment variables, FFmpeg prerequisites and local run commands for both apps.
9. **Keep a single source of truth for project configuration.** Preview and backend must consume compatible values.
10. **Do not silently expand scope.** Treat the roadmap as prioritized, not a requirement to implement everything at once.

## 14. Initial tasks for the agent

1. Create the monorepo scaffold and `.env.example`.
2. Implement and test `parse_lrc()` with timestamp normalization and metadata support.
3. Implement audio probing and upload endpoints.
4. Implement React upload page, synchronized lyric list and audio controls.
5. Add validated clip selection.
6. Implement static lyric-frame rendering and FFmpeg MP4 export.
7. Add render status polling and download UX.
8. Validate with a synthetic 20-second audio fixture and matching LRC.
9. Only then add the shared animation contract and advanced effects.

## 15. Decisions to confirm later

- Whether Lyra is local-first/single-user or a public multi-user hosted service.
- Maximum export duration and resolution based on available compute.
- Whether users can edit lyric text/timestamps in-app.
- Whether visual background image/video uploads belong in MVP.
- Whether project persistence and user authentication are necessary before launch.

**Definition of done for MVP:** From a clean install, a user can upload a valid audio/LRC pair, choose a segment, preview synchronized line-level animated lyrics, configure appearance/effects, export a real MP4 with matching audio and timing, and download it reliably.
