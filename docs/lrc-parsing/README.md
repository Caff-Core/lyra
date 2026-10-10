# LRC parsing rules

Living document. It describes exactly what `app/services/lrc_parser.py::parse_lrc()` accepts and produces. Update it in the same commit as any behaviour change. The reasoning is in [ADR 0012](../decisions/0012-lrc-parsing-rules.md).

## Input

- UTF-8, with or without a BOM. Other encodings are rejected: `File is not valid UTF-8 text; re-save it as UTF-8`.
- Any line endings (`\n`, `\r\n`, `\r`). Leading and trailing whitespace on each line is ignored.

## Line types

| Line | Example | Result |
|---|---|---|
| Timed lyric | `[00:12.50]Walking` | One event per time tag |
| Multi-timed lyric | `[00:10.00][00:30.00]Chorus` | One event per tag, same text |
| Timed blank (break) | `[00:20.00]` | Event with `text: ""` — ends the previous line on screen |
| Metadata tag | `[ar:Artist]` | Stored in `metadata` (see below) |
| Blank line | | Skipped silently |
| Anything else | `Credits: me` | Skipped, with a warning that includes the line number |

## Timestamps

Format: `[m+:ss]`, optionally followed by `.f+` or `:f+`. Minutes may have any number of digits.

| Tag | ms |
|---|---|
| `[01:02]` | 62000 |
| `[01:02.5]` | 62500 |
| `[01:02.05]` | 62050 |
| `[01:02.505]` | 62505 |
| `[01:02.5059]` | 62505 (truncated, not rounded) |
| `[01:02:50]` | 62500 (colon variant) |

Seconds ≥ 60 is a hard error, reported with its line number (`Line 7: Invalid timestamp [00:75.00]: seconds must be below 60`).

Enhanced-LRC word tags (`<00:12.50>`) inside the text are **removed** and a single warning is added. Lyra syncs whole lines only.

## Metadata

| Tag | Field |
|---|---|
| `ti` | `title` |
| `ar` | `artist` |
| `al` | `album` |
| `by` | `author` |
| `offset` | `offsetMs` (integer, optional sign) |
| anything else | `tags[key]` (key lower-cased) |

Tag keys are case-insensitive. Values have control characters stripped and are truncated to 200 characters.

## Offset sign convention

`[offset:N]` is in milliseconds. **Positive N makes lyrics appear earlier**:

```
effectiveStartMs = max(0, rawStartMs - N)
```

It applies to every event, wherever the tag appears in the file. An unparseable value is ignored with a warning. If the tag appears more than once, the last one wins.

The project-level `offsetMs` nudge (ADR 0006) is separate. It's applied at preview and render time on top of these already-offset times, using the same sign convention.

## Ordering, IDs and end times

1. Events are stably sorted by effective start. Ties keep file order, then left-to-right tag order.
2. IDs are `evt_{index}` in sorted order, so re-parsing the same file always gives the same IDs.
3. `endMs` = the next event's `startMs`. A tied earlier event therefore has zero duration and is never shown; a warning reports how many.
4. The final event ends at `audioDurationMs` if known, otherwise `startMs + 5000`. An optional `maxFinalHoldMs` caps either. `endMs` is never less than `startMs`.

## Rejection

The file is rejected with `No timestamped lyric lines found` when there is no timed event with non-empty text. That covers empty files, metadata-only files, untimed text and breaks only.

## Output shape (camelCase on the wire)

```json
{
  "metadata": { "title": "Song", "artist": "Artist", "album": null, "author": null, "offsetMs": 0, "tags": {} },
  "events": [{ "id": "evt_0", "startMs": 12500, "endMs": 16200, "text": "Walking through the rain" }],
  "warnings": [{ "line": 4, "message": "Ignored line without a timestamp" }]
}
```

## Changelog

- 2026-10-10 — Initial rules (step 4).
