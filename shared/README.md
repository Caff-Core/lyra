# shared/

Fixtures consumed by **both** the backend (pytest) and frontend (Vitest) test suites.
Changing a file here changes the contract for both runtimes — update both implementations in the same commit.

## Contents

| Path | What | Notes |
|---|---|---|
| `fixtures/tone-20s.mp3` | 20 s synthetic tone; pitch steps up every 4 s | Regenerate with `fixtures/generate.sh` (needs ffmpeg). Safe to distribute. |
| `fixtures/tone-20s.lrc` | Matching lyrics: metadata, a multi-timestamp line, a break | Lines change on the 4 s pitch steps, so sync can be checked by ear |
| `output-presets.json` | Video size presets and tiers (ADR 0009) | Read by the frontend (`src/lib/presets.ts`, zod-validated) and, from step 7, the backend |
| `fonts/inter/Inter-SemiBold.ttf` | Lyric font used by the renderer (and the Canvas preview from step 9) | SIL OFL 1.1, licence in `OFL.txt` |
| `golden-vectors.json` | *(planned, step 8)* Effect inputs and expected outputs | See ADR 0003 |
