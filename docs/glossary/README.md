# Glossary

Agreed vocabulary. Use these terms exactly in code, API schemas and docs.

| Term | Meaning |
|---|---|
| **Project** | The editor configuration (assets, clip, output, style, effects, overrides, offset). Lives only in the browser (Zustand) and is sent whole to `POST /api/v1/renders`. The server stores no projects. |
| **Asset** | An uploaded file (audio or lyrics), stored server-side under an opaque, server-generated ID (`aud_…`, `lrc_…`). Expires after the retention period. |
| **Lyric event** (event) | One timestamp occurrence from the LRC. `[00:10.00][00:20.00]Chorus` produces two events. Each has `id`, `startMs`, `endMs` and `text`. |
| **Event ID** | Deterministic: `evt_{index}`, where `index` is the event's position after a stable sort by `startMs`. The same file always yields the same IDs. |
| **Line** | The lyric text of an event. Not an identity — two events may share a line. |
| **Line override** | Per-event replacement of the default effect, keyed by event ID. |
| **Clip** | The single contiguous range `[startMs, endMs)` of the source audio that gets exported. |
| **Source time** | Time in the original song (ms). Used for lyric lookup and effect evaluation. |
| **Local time** | `sourceTime - clip.startMs`. Used for export frame indexing. |
| **Offset nudge** (`offsetMs`) | Project-level shift applied to all events, in addition to the LRC `[offset:]` tag. Positive = lyrics appear earlier. |
| **Effect** | Two independent layers: **motion** (`none` \| `wave` \| `wobble`, with `intensity` and `speed`) and **fade** (`enterMs`, `exitMs`). They combine freely. Wire format: `{motion, intensity, speed, enterMs, exitMs}` (contract v1 §4). |
| **Animation contract** | Versioned spec (`docs/animation-contract/vN.md`) of timing, layout and effect math that preview and export must both implement. |
| **Display time** | `u = sourceTime + offsetMs`; what lyric lookup and effects evaluate against. |
| **Output preset** | A named video size (e.g. Desktop 16:9, Mobile 9:16) and resolution tier. See ADR 0009. |
| **Preview** | Canvas 2D rendering in the browser, driven by the audio clock. Must match export timing and math; small font rasterization differences are acceptable. |
| **Export** / **Render job** | Server-side generation of the final MP4. States: `queued`, `processing`, `completed`, `failed`, `cancelled`. |
| **Golden vectors** | Shared fixture (`shared/golden-vectors.json`) of effect inputs and expected outputs, asserted by both test suites. |

## Changelog

- 2026-10-10 — Initial glossary from the architect session.
- 2026-10-10 — Added animation contract and display time; effect wire format (step 8).
