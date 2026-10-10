"""Audio inspection with ffprobe. Never pass user input as anything but a path argument."""

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

PROBE_TIMEOUT_S = 15


class FfprobeUnavailableError(Exception):
    pass


class InvalidMediaError(Exception):
    pass


@dataclass(frozen=True)
class AudioProbe:
    duration_ms: int
    container: str
    codec: str
    sample_rate: int | None
    channels: int | None


def probe_audio(path: Path, ffprobe_path: str) -> AudioProbe:
    """Decode container/stream info; raise InvalidMediaError if not usable audio."""
    binary = shutil.which(ffprobe_path)
    if binary is None:
        raise FfprobeUnavailableError
    try:
        result = subprocess.run(
            [
                binary,
                "-v", "error",
                "-print_format", "json",
                "-show_format",
                "-show_streams",
                "--",
                str(path),
            ],
            capture_output=True,
            text=True,
            timeout=PROBE_TIMEOUT_S,
            check=True,
        )
        data = json.loads(result.stdout)
    except (subprocess.SubprocessError, json.JSONDecodeError) as exc:
        raise InvalidMediaError("The file could not be decoded as audio") from exc

    audio = next(
        (s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None
    )
    if audio is None:
        raise InvalidMediaError("The file contains no audio stream")

    fmt = data.get("format", {})
    try:
        duration_ms = round(float(fmt.get("duration") or audio.get("duration")) * 1000)
    except (TypeError, ValueError) as exc:
        raise InvalidMediaError("The audio duration could not be determined") from exc
    if duration_ms <= 0:
        raise InvalidMediaError("The audio has no duration")

    return AudioProbe(
        duration_ms=duration_ms,
        container=str(fmt.get("format_name", "unknown")),
        codec=str(audio.get("codec_name", "unknown")),
        sample_rate=_int_or_none(audio.get("sample_rate")),
        channels=_int_or_none(audio.get("channels")),
    )


def _int_or_none(value: object) -> int | None:
    try:
        return int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


@dataclass(frozen=True)
class OutputProbe:
    video_codec: str | None
    audio_codec: str | None
    width: int | None
    height: int | None
    duration_s: float
    frame_rate: str | None


def probe_output(path: Path, ffprobe_path: str) -> OutputProbe:
    """Inspect a rendered MP4."""
    binary = shutil.which(ffprobe_path)
    if binary is None:
        raise FfprobeUnavailableError
    try:
        result = subprocess.run(
            [binary, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", "--", str(path)],
            capture_output=True,
            text=True,
            timeout=PROBE_TIMEOUT_S,
            check=True,
        )
        data = json.loads(result.stdout)
        streams = data.get("streams", [])
        video = next((s for s in streams if s.get("codec_type") == "video"), {})
        audio = next((s for s in streams if s.get("codec_type") == "audio"), {})
        return OutputProbe(
            video_codec=video.get("codec_name"),
            audio_codec=audio.get("codec_name"),
            width=_int_or_none(video.get("width")),
            height=_int_or_none(video.get("height")),
            duration_s=float(data["format"]["duration"]),
            frame_rate=video.get("r_frame_rate"),
        )
    except (subprocess.SubprocessError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        raise InvalidMediaError("The rendered file could not be inspected") from exc
