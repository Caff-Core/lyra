"""Frame generation and FFmpeg encoding for one render job (ADR 0005).

Runs inside the worker process (`python -m app.render <job_dir>`), never in the API.
"""

import json
import logging
import math
import os
import subprocess
import time
from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw
from pydantic import BaseModel

from app.models.lyrics import LyricEvent
from app.services.media_probe import InvalidMediaError, probe_output
from app.services.text_layout import layout_text, load_font

logger = logging.getLogger(__name__)

SPEC_FILE = "job.json"
PROGRESS_FILE = "progress.json"
ERROR_FILE = "error.json"
OUTPUT_FILE = "output.mp4"
PARTIAL_FILE = "output.partial.mp4"
LOG_FILE = "ffmpeg.log"
PROGRESS_INTERVAL_S = 0.25
# Allowed difference between expected and probed duration.
DURATION_TOLERANCE_S = 0.15


class RenderStyle(BaseModel):
    background_color: str = "#111827"
    text_color: str = "#FFFFFF"
    font_path: Path


class RenderSpec(BaseModel):
    """Everything the worker needs; written by the API as job.json."""

    job_id: str
    audio_path: Path
    events: list[LyricEvent]
    clip_start_ms: int
    clip_end_ms: int
    offset_ms: int
    width: int
    height: int
    fps: int
    style: RenderStyle
    ffmpeg_path: str
    ffprobe_path: str


class RenderFailure(Exception):
    """User-safe failure; `message` is shown in the UI."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


# ---- Timing (must match lyra-frontend/src/lib/timing.ts) ----


def frame_count(clip_start_ms: int, clip_end_ms: int, fps: int) -> int:
    return max(1, round((clip_end_ms - clip_start_ms) * fps / 1000))


def frame_source_time_ms(clip_start_ms: int, frame_index: int, fps: int) -> float:
    """Source (song) time of a frame: lyric lookup uses source time (spec §4.3)."""
    return clip_start_ms + frame_index * 1000 / fps


def find_active_index(starts: Sequence[int], events: Sequence[LyricEvent], time_ms: float, offset_ms: int) -> int:
    """Active when start <= t + offset < end; positive offset = lyrics earlier."""
    t = time_ms + offset_ms
    index = bisect_right(starts, t) - 1
    if index < 0 or t >= events[index].end_ms:
        return -1
    return index


# ---- Drawing ----


@dataclass
class FrameRenderer:
    """Draws frames. Static text means one frame per event, so frames are cached."""

    spec: RenderSpec

    def __post_init__(self) -> None:
        self._cache: dict[int, bytes] = {}

    def frame_for_event(self, index: int) -> bytes:
        cached = self._cache.get(index)
        if cached is None:
            text = self.spec.events[index].text if index >= 0 else ""
            cached = self.draw(text).tobytes()
            # Only the previous frame is reused while playing forward; keep memory flat.
            self._cache = {index: cached}
        return cached

    def draw(self, text: str) -> Image.Image:
        spec = self.spec
        image = Image.new("RGB", (spec.width, spec.height), spec.style.background_color)
        if not text:
            return image
        block = layout_text(text, spec.width, spec.height, spec.style.font_path)
        font = load_font(spec.style.font_path, block.font_size)
        draw = ImageDraw.Draw(image)
        center_x = spec.width / 2
        center_y = spec.height / 2
        count = len(block.lines)
        for i, line in enumerate(block.lines):
            y = center_y + (i - (count - 1) / 2) * block.line_height_px
            draw.text((center_x, y), line, font=font, fill=spec.style.text_color, anchor="mm")
        return image


# ---- Encoding ----


def ffmpeg_command(spec: RenderSpec, output: Path, duration_s: float) -> list[str]:
    return [
        spec.ffmpeg_path,
        "-hide_banner",
        "-loglevel", "error",
        "-y",
        # Video: raw RGB frames on stdin.
        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{spec.width}x{spec.height}",
        "-framerate", str(spec.fps),
        "-i", "pipe:0",
        # Audio: the exact clip interval of the source.
        "-ss", f"{spec.clip_start_ms / 1000:.3f}",
        "-t", f"{duration_s:.6f}",
        "-i", str(spec.audio_path),
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-t", f"{duration_s:.6f}",
        "-movflags", "+faststart",
        "-f", "mp4",
        str(output),
    ]


def write_json_atomic(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    os.replace(tmp, path)


def render(spec: RenderSpec, job_dir: Path) -> Path:
    """Render the MP4 into job_dir and return its path. Raises RenderFailure."""
    total = frame_count(spec.clip_start_ms, spec.clip_end_ms, spec.fps)
    duration_s = total / spec.fps
    partial = job_dir / PARTIAL_FILE
    progress_path = job_dir / PROGRESS_FILE
    starts = [event.start_ms for event in spec.events]
    renderer = FrameRenderer(spec)

    write_json_atomic(progress_path, {"framesWritten": 0, "totalFrames": total})
    with (job_dir / LOG_FILE).open("wb") as log:
        process = subprocess.Popen(
            ffmpeg_command(spec, partial, duration_s),
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=log,
        )
        assert process.stdin is not None
        last_report = time.monotonic()
        try:
            for i in range(total):
                t = frame_source_time_ms(spec.clip_start_ms, i, spec.fps)
                process.stdin.write(renderer.frame_for_event(find_active_index(starts, spec.events, t, spec.offset_ms)))
                now = time.monotonic()
                if now - last_report >= PROGRESS_INTERVAL_S:
                    write_json_atomic(progress_path, {"framesWritten": i + 1, "totalFrames": total})
                    last_report = now
            process.stdin.close()
        except BrokenPipeError:
            pass  # ffmpeg exited early; its exit code explains why.
        return_code = process.wait()

    if return_code != 0:
        logger.error("ffmpeg exited with %s for job %s", return_code, spec.job_id)
        raise RenderFailure("ffmpeg_failed", "Video encoding failed. Check the audio file and try again.")

    verify_output(spec, partial, duration_s)
    output = job_dir / OUTPUT_FILE
    os.replace(partial, output)
    write_json_atomic(progress_path, {"framesWritten": total, "totalFrames": total})
    return output


def verify_output(spec: RenderSpec, path: Path, duration_s: float) -> None:
    """Spec §4.7/§11: H.264 + AAC, expected size, duration within tolerance."""
    try:
        info = probe_output(path, spec.ffprobe_path)
    except InvalidMediaError as exc:
        raise RenderFailure("output_invalid", "The rendered video could not be verified.") from exc
    problems = []
    if info.video_codec != "h264":
        problems.append(f"video codec {info.video_codec}")
    if info.audio_codec != "aac":
        problems.append(f"audio codec {info.audio_codec}")
    if (info.width, info.height) != (spec.width, spec.height):
        problems.append(f"size {info.width}x{info.height}")
    if not math.isclose(info.duration_s, duration_s, abs_tol=DURATION_TOLERANCE_S):
        problems.append(f"duration {info.duration_s:.3f}s vs {duration_s:.3f}s")
    if problems:
        logger.error("Output verification failed for %s: %s", spec.job_id, ", ".join(problems))
        raise RenderFailure("output_invalid", "The rendered video did not match the requested settings.")
