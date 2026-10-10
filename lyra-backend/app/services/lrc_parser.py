"""Line-synchronized LRC parsing. Rules: docs/lrc-parsing/README.md."""

import re
from dataclasses import dataclass

from app.models.lyrics import LyricEvent, LyricsMetadata, ParsedLyrics, ParseWarning

DEFAULT_FINAL_HOLD_MS = 5000
MAX_METADATA_LENGTH = 200

# A run of leading time tags, then the lyric text.
_TIMED_LINE = re.compile(r"^((?:\[\d+:\d+(?:[.:]\d+)?\])+)(.*)$")
_TIME_TAG = re.compile(r"\[(\d+):(\d+)(?:[.:](\d+))?\]")
_META_TAG = re.compile(r"^\[([A-Za-z#][A-Za-z0-9#_-]*):(.*)\]$")
_WORD_TAG = re.compile(r"<\d+:\d+(?:[.:]\d+)?>")
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
_OFFSET_VALUE = re.compile(r"^[+-]?\d+$")

_KNOWN_TAGS = {"ti": "title", "ar": "artist", "al": "album", "by": "author"}


class LrcParseError(ValueError):
    """The file cannot be used as lyrics. `line` is 1-based when known."""

    def __init__(self, message: str, line: int | None = None) -> None:
        super().__init__(message if line is None else f"Line {line}: {message}")
        self.message = message
        self.line = line


@dataclass
class _RawEvent:
    start_ms: int
    text: str


def parse_lrc(
    content: bytes | str,
    *,
    audio_duration_ms: int | None = None,
    max_final_hold_ms: int | None = None,
) -> ParsedLyrics:
    """Parse LRC content into sorted, normalized lyric events.

    The final event ends at `audio_duration_ms` when known, otherwise
    DEFAULT_FINAL_HOLD_MS after it starts; `max_final_hold_ms` caps either.
    """
    text = _decode(content)
    metadata = LyricsMetadata()
    raw_events: list[_RawEvent] = []
    warnings: list[ParseWarning] = []
    saw_word_tags = False

    for line_no, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue

        timed = _TIMED_LINE.match(stripped)
        if timed:
            stamps, lyric = timed.groups()
            if _WORD_TAG.search(lyric):
                saw_word_tags = True
                lyric = _WORD_TAG.sub("", lyric)
            lyric = _clean(lyric)
            for match in _TIME_TAG.finditer(stamps):
                raw_events.append(_RawEvent(_to_ms(match, line_no), lyric))
            continue

        meta = _META_TAG.match(stripped)
        if meta:
            _apply_tag(metadata, meta.group(1), meta.group(2), line_no, warnings)
            continue

        warnings.append(ParseWarning(line=line_no, message="Ignored line without a timestamp"))

    if saw_word_tags:
        warnings.append(
            ParseWarning(line=None, message="Word-level timestamps were ignored; Lyra syncs whole lines")
        )
    if not any(event.text for event in raw_events):
        raise LrcParseError("No timestamped lyric lines found")

    events = _build_events(
        raw_events, metadata.offset_ms, audio_duration_ms, max_final_hold_ms, warnings
    )
    return ParsedLyrics(metadata=metadata, events=events, warnings=warnings)


def _decode(content: bytes | str) -> str:
    if isinstance(content, str):
        return content.removeprefix("﻿")
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise LrcParseError("File is not valid UTF-8 text; re-save it as UTF-8") from exc


def _to_ms(match: re.Match[str], line_no: int) -> int:
    minutes, seconds, fraction = match.groups()
    if int(seconds) >= 60:
        raise LrcParseError(f"Invalid timestamp {match.group(0)}: seconds must be below 60", line_no)
    # ".5" -> 500, ".05" -> 50, ".1234" -> 123
    millis = int((fraction or "0").ljust(3, "0")[:3])
    return (int(minutes) * 60 + int(seconds)) * 1000 + millis


def _apply_tag(
    metadata: LyricsMetadata,
    key: str,
    value: str,
    line_no: int,
    warnings: list[ParseWarning],
) -> None:
    key = key.lower()
    value = _clean(value)[:MAX_METADATA_LENGTH]
    if key == "offset":
        if _OFFSET_VALUE.match(value):
            metadata.offset_ms = int(value)
        else:
            warnings.append(ParseWarning(line=line_no, message=f"Ignored invalid offset '{value}'"))
    elif key in _KNOWN_TAGS:
        setattr(metadata, _KNOWN_TAGS[key], value or None)
    else:
        metadata.tags[key] = value


def _build_events(
    raw_events: list[_RawEvent],
    offset_ms: int,
    audio_duration_ms: int | None,
    max_final_hold_ms: int | None,
    warnings: list[ParseWarning],
) -> list[LyricEvent]:
    # Positive offset = lyrics appear earlier.
    for event in raw_events:
        event.start_ms = max(0, event.start_ms - offset_ms)
    # Stable: ties keep file order, then left-to-right tag order.
    raw_events.sort(key=lambda event: event.start_ms)

    events: list[LyricEvent] = []
    tie_count = 0
    for index, event in enumerate(raw_events):
        if index + 1 < len(raw_events):
            end_ms = raw_events[index + 1].start_ms
            if end_ms == event.start_ms:
                tie_count += 1
        else:
            end_ms = (
                audio_duration_ms
                if audio_duration_ms is not None
                else event.start_ms + DEFAULT_FINAL_HOLD_MS
            )
            if max_final_hold_ms is not None:
                end_ms = min(end_ms, event.start_ms + max_final_hold_ms)
            end_ms = max(end_ms, event.start_ms)
        events.append(
            LyricEvent(id=f"evt_{index}", start_ms=event.start_ms, end_ms=end_ms, text=event.text)
        )

    if tie_count:
        warnings.append(
            ParseWarning(
                line=None,
                message=f"{tie_count} event(s) share a timestamp with the next one and will not be shown",
            )
        )
    return events


def _clean(value: str) -> str:
    return _CONTROL_CHARS.sub("", value).strip()
