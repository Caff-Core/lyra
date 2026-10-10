"""Frame generation and FFmpeg encoding for one render job (ADR 0005).

Runs inside the worker process (`python -m app.render <job_dir>`), never in the API.
"""

import json
import logging
import math
import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel, Field

from app.models.lyrics import LyricEvent
from app.services.contract import DEFAULT_FONT_SIZE, find_active_index, frame_count, frame_source_time_ms, round_half_up
from app.services.effects import EffectParams, EffectState, evaluate, glyph_count
from app.services.media_probe import InvalidMediaError, probe_output
from app.services.text_layout import MARGIN_X_RATIO, layout_text, load_font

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
    font_size: float = DEFAULT_FONT_SIZE
    vertical_position: float = Field(default=0.5, ge=0, le=1)
    text_align: Literal["left", "center", "right"] = "center"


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
    default_effect: EffectParams = EffectParams()
    line_overrides: dict[str, EffectParams] = {}
    ffmpeg_path: str
    ffprobe_path: str


class RenderFailure(Exception):
    """User-safe failure; `message` is shown in the UI."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


# ---- Drawing (animation contract v1 §3, §6) ----


@dataclass(frozen=True)
class LaidOutText:
    """Layout of one event's text, independent of time."""

    lines: tuple[str, ...]
    font: ImageFont.FreeTypeFont
    font_px: int
    line_xs: tuple[float, ...]  # left edge of each line
    baselines: tuple[float, ...]  # absolute baseline y of each line
    # Per line, the x of each code point (line left + prefix advance).
    glyph_xs: tuple[tuple[float, ...], ...]
    top: float  # block top (absolute)
    bottom: float  # block bottom (absolute)
    glyph_count: int


class FrameRenderer:
    """Draws frames per the contract. Frames without motion or fade are cached per event."""

    def __init__(self, spec: RenderSpec) -> None:
        self.spec = spec
        self.starts = [event.start_ms for event in spec.events]
        self._background: bytes | None = None
        self._static: tuple[int, bytes] | None = None
        self._layouts: dict[int, LaidOutText] = {}

    # Public API

    def frame_at(self, time_ms: float) -> bytes:
        spec = self.spec
        index = find_active_index(self.starts, spec.events, time_ms, spec.offset_ms)
        if index < 0 or not spec.events[index].text:
            return self.background()
        event = spec.events[index]
        layout = self.layout(index)
        effect = spec.line_overrides.get(event.id, spec.default_effect)
        state = evaluate(
            effect, event.start_ms, event.end_ms, time_ms, spec.offset_ms, layout.font_px, layout.glyph_count
        )
        if state.is_static:
            if self._static is None or self._static[0] != index:
                self._static = (index, self.draw(layout, state).tobytes())
            return self._static[1]
        return self.draw(layout, state).tobytes()

    def background(self) -> bytes:
        if self._background is None:
            self._background = self._new_background().tobytes()
        return self._background

    # Layout

    def layout(self, index: int) -> LaidOutText:
        cached = self._layouts.get(index)
        if cached is not None:
            return cached
        spec, style = self.spec, self.spec.style
        block = layout_text(spec.events[index].text, spec.width, spec.height, style.font_path, style.font_size)
        font = load_font(style.font_path, block.font_size)
        ascent, descent = font.getmetrics()
        count = len(block.lines)
        cy = style.vertical_position * spec.height
        margin = MARGIN_X_RATIO * spec.width
        line_xs, baselines, glyph_xs = [], [], []
        for k, line in enumerate(block.lines):
            width = font.getlength(line)
            if style.text_align == "left":
                x = margin
            elif style.text_align == "right":
                x = spec.width - margin - width
            else:
                x = (spec.width - width) / 2
            mid_y = cy + (k - (count - 1) / 2) * block.line_height_px
            line_xs.append(x)
            baselines.append(mid_y + (ascent - descent) / 2)
            glyph_xs.append(tuple(x + font.getlength(line[:j]) for j in range(len(line))))
        half = count * block.line_height_px / 2
        laid_out = LaidOutText(
            lines=block.lines,
            font=font,
            font_px=block.font_size,
            line_xs=tuple(line_xs),
            baselines=tuple(baselines),
            glyph_xs=tuple(glyph_xs),
            top=cy - half,
            bottom=cy + half,
            glyph_count=glyph_count(block.lines),
        )
        # Previous events are never revisited while rendering forward.
        self._layouts = {index: laid_out}
        return laid_out

    # Composition (§6)

    def draw(self, layout: LaidOutText, state: EffectState) -> Image.Image:
        spec = self.spec
        frame = self._new_background()
        # Text layer cropped to the block plus room for wave displacement, descenders and
        # rotated line ends; rotating a small layer is what keeps wobble fast.
        cx = spec.width / 2
        cy = spec.style.vertical_position * spec.height
        left_edge = min(layout.line_xs)
        right_edge = max(x + layout.font.getlength(line) for x, line in zip(layout.line_xs, layout.lines))
        wave = max((abs(dy) for dy in state.glyph_dy), default=0.0)
        # Line ends furthest from the rotation centre move the most.
        tilt = abs(math.sin(state.rotation)) * max(cx - left_edge, right_edge - cx)
        pad_y = math.ceil(wave + tilt + layout.font_px)
        pad_x = layout.font_px
        # Keep the rotation centre (cx, cy) inside the layer.
        layer_left = math.floor(min(left_edge, cx)) - pad_x
        layer_right = math.ceil(max(right_edge, cx)) + pad_x
        layer_top = math.floor(layout.top) - pad_y
        layer_bottom = math.ceil(layout.bottom) + pad_y
        layer = Image.new("RGBA", (layer_right - layer_left, layer_bottom - layer_top), (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)
        color = spec.style.text_color

        if any(state.glyph_dy):
            g = 0
            for k, line in enumerate(layout.lines):
                y = layout.baselines[k] - layer_top
                for j, char in enumerate(line):
                    x = layout.glyph_xs[k][j] - layer_left
                    draw.text((x, y + state.glyph_dy[g]), char, font=layout.font, fill=color, anchor="ls")
                    g += 1
                g += 1  # the joining space between lines (§3.4)
        else:
            for k, line in enumerate(layout.lines):
                position = (layout.line_xs[k] - layer_left, layout.baselines[k] - layer_top)
                draw.text(position, line, font=layout.font, fill=color, anchor="ls")

        if state.opacity < 1.0:
            lut = [round_half_up(a * state.opacity) for a in range(256)]
            layer.putalpha(layer.getchannel("A").point(lut))

        if state.rotation:
            # Pillow rotates counter-clockwise for positive angles; the contract is clockwise-positive.
            layer = layer.rotate(
                -math.degrees(state.rotation),
                resample=Image.Resampling.BILINEAR,  # visually equal to bicubic, ~40% faster
                center=(cx - layer_left, cy - layer_top),
            )
        frame.paste(layer, (layer_left + round_half_up(state.dx), layer_top + round_half_up(state.dy)), layer)
        return frame

    def _new_background(self) -> Image.Image:
        return Image.new("RGB", (self.spec.width, self.spec.height), self.spec.style.background_color)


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
                process.stdin.write(renderer.frame_at(frame_source_time_ms(spec.clip_start_ms, i, spec.fps)))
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
