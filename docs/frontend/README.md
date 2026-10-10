# Frontend guide

Living document for `lyra-frontend/`. Decisions and their reasoning: [ADR 0014](../decisions/0014-frontend-architecture.md).

## Stack

React 19 + TypeScript (strict) + Vite · Tailwind v4 + shadcn/ui (base-ui primitives, `base-mira` style) · TanStack Router (file-based) · TanStack Query · Zustand · zod · axios · Vitest + Testing Library.

## Layout

```text
src/
├── routes/                 # File-based routes → src/routeTree.gen.ts (generated, committed)
│   ├── __root.tsx          # App shell: header, <Outlet/>, toaster, 404, devtools (dev only)
│   └── index.tsx           # "/" → EditorPage
├── router.tsx              # createAppRouter(); registers router types
├── components/
│   ├── AppHeader.tsx       # Brand, main nav, theme toggle
│   ├── editor/             # Editor feature components
│   └── ui/                 # shadcn components (owned code — edit freely)
├── hooks/                  # useLyrics, useAudioUpload/useLyricsUpload, useRender*, useTransportShortcuts
├── lib/
│   ├── api.ts              # axios client, zod response schemas, ApiError, render endpoints
│   ├── project.ts          # buildRenderRequest(): project → POST /renders body, or why it's blocked
│   ├── presets.ts          # Output presets, loaded from shared/output-presets.json
│   ├── timing.ts           # Pure time math: active event lookup, clip validation, m:ss.xx format/parse
│   └── query-client.ts
└── stores/
    ├── editorStore.ts      # The project (assets, clip, offset, output)
    └── playerStore.ts      # Playback (audio element, isPlaying, currentTimeMs, activeIndex)
```

## Adding a page

1. Create `src/routes/<name>.tsx` exporting `export const Route = createFileRoute("/<name>")({ component: … })`. Nested folders become nested paths; `$param` segments are path params.
2. Run `bun run dev` or `bun run build`. The Vite plugin regenerates `src/routeTree.gen.ts`. Commit it.
3. Add a `<Link to="/<name>">` to `AppHeader`'s nav if it should be reachable from the header.

Keep test files **out of** `src/routes/` (put route tests next to `router.tsx`). The router context provides `queryClient` for loaders.

## State and the playback clock

- **Project state** (`editorStore`) changes only on user edits. It is the payload sent to the render API in step 7.
- **Playback** (`playerStore`): the `<audio>` element owned by `AudioEngine` is the clock.
  - While playing, a `requestAnimationFrame` loop reads `audio.currentTime`, publishes `activeIndex` **only when it changes**, and enforces "Play clip" stop points.
  - `currentTimeMs` updates at the browser's `timeupdate` rate (~4 Hz) and is meant for readouts only.
  - Anything frame-accurate (the step 9 Canvas preview) must read `audio.currentTime` directly. Never accumulate time across frames.
- **Server state** (lyrics) goes through TanStack Query: `["lyrics", lyricsId, audioId]`. When the audio is ready, lyrics are re-fetched with `audioId` so the final event ends at the audio end.
- Audio plays from a local object URL of the user's file (ADR 0013). It's revoked when replaced or removed.

## Export

`ExportDialog` holds the trigger button and the dialog.
- `buildRenderRequest()` turns the project into the API body, or returns the reason it's blocked (no audio, no lyrics, or a clip error); the button is disabled with that reason as its title.
- `useRenderJob()` polls `GET /renders/{id}` every 1 s while the job is `queued`/`processing`.
- The job ID lives in `editorStore.renderJobId`, so the dialog can be closed mid-render; the trigger then reads "Exporting N%".
- The download is a plain `<a download>` to the API's absolute URL (`apiUrl()`).

## Timing conventions

- All times are integer ms in **source time**.
- Offset nudge: positive = lyrics earlier. An event is active when `start ≤ t + offset < end` (`findActiveEventIndex`). This must match the backend renderer.
- Text time inputs accept `m:ss`, `m:ss.xx`, `ss`, `ss.x`.

## Keyboard

| Key | Action | Notes |
|---|---|---|
| Space | Play/pause | Ignored while a control has focus (buttons and sliders handle their own keys) |
| ← / → | Seek ∓5 s | Same |
| D | Toggle dark/light theme | From the theme provider |
| Arrow / PageUp / PageDown on sliders | Fine / coarse adjust | base-ui slider |

## Testing

- `bun run test` runs unit tests (`lib/*`), component tests (`LyricList`, `Slider`) and route rendering (`router.test.tsx`, memory history).
- `src/test/setup.ts` stubs the jsdom gaps: `matchMedia`, `ResizeObserver`, `scrollIntoView`, object URLs.
- base-ui range inputs aren't in jsdom's accessibility tree. Query `input[type="range"]` in unit tests; real browsers expose them normally.
- `bun run typecheck` is `tsc -b`. Plain `tsc --noEmit` checks nothing with project references.

## Changelog

- 2026-10-10 — Initial editor (step 6): routing, stores, upload, playback, lyric list, clip range, nudge, video-size picker.
- 2026-10-10 — Export dialog (step 7).
