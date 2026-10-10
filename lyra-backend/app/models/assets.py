from datetime import datetime
from typing import Literal

from app.models.base import ApiModel
from app.models.lyrics import LyricEvent, LyricsMetadata, ParseWarning

AssetKind = Literal["audio", "lyrics"]


class AssetMeta(ApiModel):
    """Stored as meta.json next to every asset."""

    id: str
    kind: AssetKind
    filename: str
    stored_name: str
    size_bytes: int
    created_at: datetime
    # Audio only.
    duration_ms: int | None = None
    container: str | None = None
    codec: str | None = None
    sample_rate: int | None = None
    channels: int | None = None


class AudioAssetResponse(ApiModel):
    id: str
    filename: str
    size_bytes: int
    duration_ms: int
    container: str
    codec: str
    sample_rate: int | None
    channels: int | None
    created_at: datetime


class LyricsAssetResponse(ApiModel):
    id: str
    filename: str
    size_bytes: int
    created_at: datetime
    metadata: LyricsMetadata
    events: list[LyricEvent]
    warnings: list[ParseWarning]
