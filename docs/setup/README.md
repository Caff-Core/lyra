# Setup

Living document. Update it in the same commit as any change to prerequisites, env vars or run commands.

## Prerequisites

| Tool | Version | Purpose |
|---|---|---|
| Python | 3.12+ | Backend |
| [uv](https://docs.astral.sh/uv/) | latest | Backend dependency management |
| [bun](https://bun.sh/) | latest | Frontend dependency management and scripts |
| FFmpeg (`ffmpeg`, `ffprobe`) | 6+ recommended, with libx264 and AAC | Media probing and export. Must be on PATH, or set `LYRA_FFMPEG_PATH` / `LYRA_FFPROBE_PATH`. |

Fedora: `sudo dnf install ffmpeg` (RPM Fusion build includes libx264). macOS: `brew install ffmpeg`.

## Environment

```bash
cp .env.example .env
```

All variables are documented inline in [`.env.example`](../../.env.example).

## Run

```bash
# Backend — http://localhost:8000 (OpenAPI docs at /docs; health at /api/v1/health)
cd lyra-backend
uv sync
uv run fastapi dev app/main.py

# Frontend — http://localhost:5173
cd lyra-frontend
bun install
bun run dev
```

## Test

```bash
cd lyra-backend && uv run pytest
cd lyra-frontend && bun run test        # or: bun run test:watch
```

Frontend also has `bun run lint`, `bun run typecheck` and `bun run build`.
