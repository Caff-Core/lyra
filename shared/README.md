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
| `golden-vectors.json` | Contract test vectors: active event, frame timing, font scaling, effects | **Generated**; never hand-edit. Regenerate with `python3 tools/golden_vectors.py`; both test suites assert it |
| `tools/golden_vectors.py` | Stdlib-only reference implementation of the animation contract | Independent of both apps on purpose |
