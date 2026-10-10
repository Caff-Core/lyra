"""Validate a render request and turn it into a worker spec."""

import re
import shutil
from pathlib import PurePath

from app.core.config import Settings
from app.core.errors import AppError
from app.core.shared import DEFAULT_FONT_PATH, load_output_presets
from app.models.render import MIN_CLIP_MS, RenderJobResponse, RenderRequest
from app.services.jobs import Job, JobManager
from app.services.lrc_parser import parse_lrc
from app.services.renderer import RenderSpec, RenderStyle
from app.services.storage import AssetStore

MAX_DOWNLOAD_STEM = 60


def submit_render(
    request: RenderRequest, store: AssetStore, manager: JobManager, settings: Settings
) -> Job:
    if shutil.which(settings.ffmpeg_path) is None or shutil.which(settings.ffprobe_path) is None:
        raise AppError(
            503,
            "ffmpeg_unavailable",
            "FFmpeg is not installed or not on PATH; install it or set LYRA_FFMPEG_PATH",
        )

    audio = store.load_meta(request.audio_id)
    if audio is None or audio.kind != "audio" or audio.duration_ms is None:
        raise AppError(404, "asset_not_found", "Audio not found or expired; upload it again")
    lyrics = store.load_meta(request.lyrics_id)
    if lyrics is None or lyrics.kind != "lyrics":
        raise AppError(404, "asset_not_found", "Lyrics not found or expired; upload them again")

    output = request.output
    presets = load_output_presets()
    expected = presets.dimensions(output.preset, output.tier)
    if expected != (output.width, output.height) or output.fps != presets.fps:
        raise AppError(
            422,
            "invalid_output",
            "Output size must match a video size preset",
            {"expected": {"width": expected[0], "height": expected[1], "fps": presets.fps} if expected else None},
        )

    clip = request.clip
    max_clip_ms = settings.max_clip_duration_s * 1000
    clip_problem = None
    if clip.end_ms > audio.duration_ms:
        clip_problem = "Clip ends after the end of the audio"
    elif clip.end_ms - clip.start_ms < MIN_CLIP_MS:
        clip_problem = f"Clip must be at least {MIN_CLIP_MS / 1000:g} s long"
    elif clip.end_ms - clip.start_ms > max_clip_ms:
        clip_problem = f"Clip can be at most {settings.max_clip_duration_s // 60} minutes long"
    if clip_problem:
        raise AppError(422, "invalid_clip", clip_problem, {"durationMs": audio.duration_ms, "maxClipMs": max_clip_ms})

    # Stored lyrics were validated on upload; re-parse so the final event ends at the audio end.
    events = parse_lrc(store.file_path(lyrics).read_bytes(), audio_duration_ms=audio.duration_ms).events
    unknown = sorted(set(request.line_overrides) - {event.id for event in events})
    if unknown:
        raise AppError(
            422, "invalid_override", "Line overrides refer to lines that don't exist", {"eventIds": unknown[:20]}
        )
    audio_path = store.file_path(audio)

    def build_spec(job_id: str) -> RenderSpec:
        return RenderSpec(
            job_id=job_id,
            audio_path=audio_path,
            events=events,
            clip_start_ms=clip.start_ms,
            clip_end_ms=clip.end_ms,
            offset_ms=request.offset_ms,
            width=output.width,
            height=output.height,
            fps=output.fps,
            style=RenderStyle(font_path=DEFAULT_FONT_PATH),
            default_effect=request.default_effect,
            line_overrides=request.line_overrides,
            ffmpeg_path=settings.ffmpeg_path,
            ffprobe_path=settings.ffprobe_path,
        )

    return manager.submit(build_spec, download_name(audio.filename, clip.start_ms, clip.end_ms))


def download_name(audio_filename: str, start_ms: int, end_ms: int) -> str:
    """e.g. 'My Song.mp3', 30000, 90000 -> 'lyra-My-Song-0m30s-1m30s.mp4'."""
    stem = re.sub(r"[^A-Za-z0-9_-]+", "-", PurePath(audio_filename).stem).strip("-")
    stem = stem[:MAX_DOWNLOAD_STEM] or "clip"
    return f"lyra-{stem}-{_mmss(start_ms)}-{_mmss(end_ms)}.mp4"


def _mmss(ms: int) -> str:
    seconds = ms // 1000
    return f"{seconds // 60}m{seconds % 60:02d}s"


def job_response(job: Job) -> RenderJobResponse:
    return RenderJobResponse(
        job_id=job.id,
        status=job.status,
        progress=job.progress,
        download_url=f"/api/v1/renders/{job.id}/download" if job.status == "completed" else None,
        error=job.error,
        created_at=job.created_at,
    )
