# Lyra

Browser-based lyric video editor: upload audio and a matching `.lrc` file, pick a clip, style and animate the lyrics, preview them in sync, and export an H.264/AAC MP4.

## Repository layout

| Path | Contents |
|---|---|
| `lyra-backend/` | FastAPI API, LRC parsing, media probing, frame renderer and FFmpeg export (Python 3.12, uv) |
| `lyra-frontend/` | React + TypeScript + Vite editor (bun) |
| `shared/` | Cross-runtime fixtures, e.g. golden vectors asserted by both test suites |
| `docs/` | All project documentation — start at [`docs/README.md`](docs/README.md) |

## Quick start

See [`docs/setup/README.md`](docs/setup/README.md) for prerequisites (FFmpeg, uv, bun) and run commands.
