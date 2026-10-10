from app.models.base import ApiModel


class LyricEvent(ApiModel):
    """One timestamp occurrence. Empty `text` marks a lyric break."""

    id: str
    start_ms: int
    end_ms: int
    text: str


class LyricsMetadata(ApiModel):
    title: str | None = None
    artist: str | None = None
    album: str | None = None
    author: str | None = None
    offset_ms: int = 0
    # Any other [key:value] tags, e.g. "length", "re", "ve".
    tags: dict[str, str] = {}


class ParseWarning(ApiModel):
    line: int | None
    message: str


class ParsedLyrics(ApiModel):
    metadata: LyricsMetadata
    events: list[LyricEvent]
    warnings: list[ParseWarning]
