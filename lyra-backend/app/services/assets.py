"""Upload validation and persistence for audio and lyrics assets."""

import re
from datetime import datetime, timezone
from pathlib import Path, PurePath
from typing import BinaryIO

from app.core.config import Settings
from app.core.errors import AppError
from app.models.assets import AssetMeta, AudioAssetResponse, LyricsAssetResponse
from app.models.lyrics import ParsedLyrics
from app.services.lrc_parser import LrcParseError, parse_lrc
from app.services.media_probe import FfprobeUnavailableError, InvalidMediaError, probe_audio
from app.services.storage import AssetStore, FileTooLargeError

AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a"}
SNIFF_BYTES = 12
MAX_FILENAME_LENGTH = 255
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def save_audio(
    store: AssetStore, settings: Settings, filename: str | None, source: BinaryIO
) -> AudioAssetResponse:
    display_name = _display_name(filename)
    extension = PurePath(display_name).suffix.lower()
    if extension not in AUDIO_EXTENSIONS:
        raise AppError(
            415,
            "unsupported_media_type",
            f"Audio must be one of: {', '.join(sorted(AUDIO_EXTENSIONS))}",
        )
    head = source.read(SNIFF_BYTES)
    if not _signature_matches(extension, head):
        raise AppError(
            415, "unsupported_media_type", f"File content does not look like {extension} audio"
        )
    source.seek(0)

    asset_id = store.new_id("audio")
    path = _write(
        store,
        asset_id,
        f"source{extension}",
        source,
        settings.max_audio_mb * 1024 * 1024,
        f"Audio exceeds {settings.max_audio_mb} MB",
    )
    try:
        probe = probe_audio(path, settings.ffprobe_path)
        max_ms = settings.max_audio_duration_s * 1000
        if probe.duration_ms > max_ms:
            raise AppError(
                422,
                "audio_too_long",
                f"Audio is longer than {settings.max_audio_duration_s // 60} minutes",
                {"durationMs": probe.duration_ms, "maxDurationMs": max_ms},
            )
    except FfprobeUnavailableError as exc:
        store.delete(asset_id)
        raise AppError(
            503,
            "ffmpeg_unavailable",
            "ffprobe is not installed or not on PATH; install FFmpeg or set LYRA_FFPROBE_PATH",
        ) from exc
    except InvalidMediaError as exc:
        store.delete(asset_id)
        raise AppError(422, "invalid_audio", str(exc)) from exc
    except AppError:
        store.delete(asset_id)
        raise

    meta = AssetMeta(
        id=asset_id,
        kind="audio",
        filename=display_name,
        stored_name=path.name,
        size_bytes=path.stat().st_size,
        created_at=datetime.now(timezone.utc),
        duration_ms=probe.duration_ms,
        container=probe.container,
        codec=probe.codec,
        sample_rate=probe.sample_rate,
        channels=probe.channels,
    )
    store.save_meta(meta)
    return _audio_response(meta)


def save_lyrics(
    store: AssetStore, settings: Settings, filename: str | None, source: BinaryIO
) -> LyricsAssetResponse:
    display_name = _display_name(filename)
    if PurePath(display_name).suffix.lower() != ".lrc":
        raise AppError(415, "unsupported_media_type", "Lyrics must be an .lrc file")

    asset_id = store.new_id("lyrics")
    path = _write(
        store,
        asset_id,
        "source.lrc",
        source,
        settings.max_lyrics_kb * 1024,
        f"Lyrics file exceeds {settings.max_lyrics_kb} KB",
    )
    try:
        content = path.read_bytes()
        _parse(content)
    except AppError:
        store.delete(asset_id)
        raise

    meta = AssetMeta(
        id=asset_id,
        kind="lyrics",
        filename=display_name,
        stored_name=path.name,
        size_bytes=len(content),
        created_at=datetime.now(timezone.utc),
    )
    store.save_meta(meta)
    return lyrics_response(store, meta, audio_duration_ms=None)


def get_lyrics(
    store: AssetStore, lyrics_id: str, audio_id: str | None
) -> LyricsAssetResponse:
    meta = store.load_meta(lyrics_id)
    if meta is None or meta.kind != "lyrics":
        raise AppError(404, "asset_not_found", "Lyrics not found or expired")
    audio_duration_ms = None
    if audio_id is not None:
        audio = store.load_meta(audio_id)
        if audio is None or audio.kind != "audio":
            raise AppError(404, "asset_not_found", "Audio not found or expired")
        audio_duration_ms = audio.duration_ms
    return lyrics_response(store, meta, audio_duration_ms)


def lyrics_response(
    store: AssetStore, meta: AssetMeta, audio_duration_ms: int | None
) -> LyricsAssetResponse:
    parsed = _parse(store.file_path(meta).read_bytes(), audio_duration_ms)
    return LyricsAssetResponse(
        id=meta.id,
        filename=meta.filename,
        size_bytes=meta.size_bytes,
        created_at=meta.created_at,
        metadata=parsed.metadata,
        events=parsed.events,
        warnings=parsed.warnings,
    )


def _parse(content: bytes, audio_duration_ms: int | None = None) -> ParsedLyrics:
    try:
        return parse_lrc(content, audio_duration_ms=audio_duration_ms)
    except LrcParseError as exc:
        raise AppError(422, "invalid_lrc", str(exc), {"line": exc.line}) from exc


def _write(
    store: AssetStore,
    asset_id: str,
    stored_name: str,
    source: BinaryIO,
    max_bytes: int,
    too_large: str,
) -> Path:
    try:
        return store.write_upload(asset_id, stored_name, source, max_bytes)
    except FileTooLargeError as exc:
        raise AppError(413, "file_too_large", too_large, {"maxBytes": max_bytes}) from exc


def _audio_response(meta: AssetMeta) -> AudioAssetResponse:
    assert meta.duration_ms is not None
    return AudioAssetResponse(
        id=meta.id,
        filename=meta.filename,
        size_bytes=meta.size_bytes,
        duration_ms=meta.duration_ms,
        container=meta.container or "unknown",
        codec=meta.codec or "unknown",
        sample_rate=meta.sample_rate,
        channels=meta.channels,
        created_at=meta.created_at,
    )


def _display_name(filename: str | None) -> str:
    """Basename only, no control chars; used for display, never for paths."""
    name = PurePath((filename or "").replace("\\", "/")).name
    name = _CONTROL_CHARS.sub("", name).strip()
    if len(name) > MAX_FILENAME_LENGTH:
        suffix = PurePath(name).suffix[:16]
        name = name[: MAX_FILENAME_LENGTH - len(suffix)] + suffix
    return name or "upload"


def _signature_matches(extension: str, head: bytes) -> bool:
    if extension == ".wav":
        return head[:4] == b"RIFF" and head[8:12] == b"WAVE"
    if extension == ".m4a":
        return head[4:8] == b"ftyp"
    if extension == ".mp3":
        # ID3 tag, or a raw MPEG audio frame sync (11 set bits).
        return head[:3] == b"ID3" or (len(head) >= 2 and head[0] == 0xFF and head[1] & 0xE0 == 0xE0)
    return False
