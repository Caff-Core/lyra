# 0012 — LRC parsing: lenient on noise, strict on corrupt timing

- **Status:** Accepted
- **Date:** 2026-10-10

## Context
Real-world LRC files carry noise (credit lines, unknown tags, enhanced word tags, duplicate timestamps). The spec asks for useful errors on malformed files and a documented offset sign. Full rules: [`docs/lrc-parsing/`](../lrc-parsing/README.md).

## Decision
- **Lenient on noise:** untimed lines, unknown tags, invalid offsets and word tags are skipped or stripped, and returned as `warnings` (with line numbers) for the UI to show.
- **Strict on corrupt data:** non-UTF-8 input, seconds ≥ 60, or no usable timed lyric → `LrcParseError` (the upload API will return a 422).
- **Offset:** positive = lyrics earlier (`start - offset`, clamped at 0). This matches the common LRC convention.
- **Breaks:** blank timed lines become events with empty text instead of being dropped, so silence after a line is respected.
- **Ties:** stable sort; the earlier tied event gets zero duration (never shown). Warn instead of merging or guessing.
- **Final event:** ends at the audio duration when known, otherwise after a 5 s hold, with an optional cap. The lyrics upload may happen before the audio duration is known, so step 5 re-resolves the final end once both assets exist.
- **Parser output models** (`LyricEvent`, `ParsedLyrics`) are `ApiModel`s and are reused directly in API responses.

## Alternatives considered
- **Reject on any unrecognised line:** too brittle for files downloaded from lyric sites.
- **Fall back to Latin-1 or other encodings:** guessing can silently corrupt text. Asking for UTF-8 is clearer.

## Consequences
- The frontend must show parse warnings, not only errors.
