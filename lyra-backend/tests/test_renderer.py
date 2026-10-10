import subprocess
from pathlib import Path

import pytest
from PIL import Image

from app.core.shared import DEFAULT_FONT_PATH, load_output_presets
from app.models.lyrics import LyricEvent
from app.services.media_probe import probe_output
from app.services.renderer import (
    FrameRenderer,
    RenderSpec,
    RenderStyle,
    find_active_index,
    frame_count,
    frame_source_time_ms,
    render,
)
from app.services.text_layout import MARGIN_X_RATIO, base_font_size, layout_text
from tests.conftest import FIXTURES, requires_ffmpeg

EVENTS = [
    LyricEvent(id="evt_0", start_ms=1000, end_ms=3000, text="One"),
    LyricEvent(id="evt_1", start_ms=3000, end_ms=5000, text=""),
    LyricEvent(id="evt_2", start_ms=5000, end_ms=8000, text="Two"),
]
STARTS = [e.start_ms for e in EVENTS]


def make_spec(**overrides) -> RenderSpec:
    values = dict(
        job_id="job_test",
        audio_path=FIXTURES / "tone-20s.mp3",
        events=EVENTS,
        clip_start_ms=0,
        clip_end_ms=2000,
        offset_ms=0,
        width=640,
        height=360,
        fps=30,
        style=RenderStyle(font_path=DEFAULT_FONT_PATH),
        ffmpeg_path="ffmpeg",
        ffprobe_path="ffprobe",
    )
    values.update(overrides)
    return RenderSpec(**values)


class TestTiming:
    # Same table as lyra-frontend/src/lib/timing.test.ts — keep in sync until golden vectors (step 8).
    @pytest.mark.parametrize(
        ("time_ms", "expected"),
        [(0, -1), (999, -1), (1000, 0), (2999, 0), (3000, 1), (5000, 2), (7999, 2), (8000, -1)],
    )
    def test_find_active_index(self, time_ms: int, expected: int) -> None:
        assert find_active_index(STARTS, EVENTS, time_ms, 0) == expected

    def test_offset_sign_matches_frontend(self) -> None:
        assert find_active_index(STARTS, EVENTS, 500, 500) == 0
        assert find_active_index(STARTS, EVENTS, 7500, 500) == -1
        assert find_active_index(STARTS, EVENTS, 1000, -500) == -1
        assert find_active_index(STARTS, EVENTS, 1500, -500) == 0

    def test_frame_count_and_times(self) -> None:
        assert frame_count(30_000, 90_000, 30) == 1800
        assert frame_count(0, 1001, 30) == 30
        assert frame_source_time_ms(30_000, 0, 30) == 30_000
        assert frame_source_time_ms(30_000, 15, 30) == 30_500


class TestLayout:
    def test_base_font_size_uses_shorter_side(self) -> None:
        assert base_font_size(1920, 1080) == 68
        assert base_font_size(1080, 1920) == 68

    @pytest.mark.parametrize("preset", ["desktop", "mobile", "square", "portrait"])
    def test_long_lines_wrap_within_margins(self, preset: str) -> None:
        width, height = load_output_presets().dimensions(preset, "1080p")  # type: ignore[arg-type, misc]
        text = "Everything will be alright when the morning comes around again tonight"
        block = layout_text(text, width, height, DEFAULT_FONT_PATH)
        from app.services.text_layout import load_font

        font = load_font(DEFAULT_FONT_PATH, block.font_size)
        max_width = width * (1 - 2 * MARGIN_X_RATIO)
        assert " ".join(block.lines) == text
        assert all(font.getlength(line) <= max_width for line in block.lines)
        if preset == "mobile":
            assert len(block.lines) > 1

    def test_unbreakable_word_is_split(self) -> None:
        block = layout_text("A" * 200, 640, 360, DEFAULT_FONT_PATH)
        assert "".join(block.lines) == "A" * 200
        assert len(block.lines) > 1

    def test_shrinks_to_fit_height(self) -> None:
        text = " ".join(["word"] * 400)
        block = layout_text(text, 640, 360, DEFAULT_FONT_PATH)
        assert block.font_size < base_font_size(640, 360)


class TestFrames:
    def test_blank_and_text_frames(self) -> None:
        renderer = FrameRenderer(make_spec())
        blank = Image.frombytes("RGB", (640, 360), renderer.frame_for_event(-1))
        text = Image.frombytes("RGB", (640, 360), renderer.frame_for_event(0))
        assert blank.getcolors() == [(640 * 360, (0x11, 0x18, 0x27))]
        assert max(text.convert("L").getdata()) > 200  # white text drawn

    def test_frames_are_cached_per_event(self) -> None:
        renderer = FrameRenderer(make_spec())
        assert renderer.frame_for_event(0) is renderer.frame_for_event(0)


def extract_frame(video: Path, at_s: float, out: Path) -> Image.Image:
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", f"{at_s}", "-i", str(video), "-frames:v", "1", str(out)],
        check=True,
    )
    return Image.open(out).convert("L")


@requires_ffmpeg
class TestRender:
    def test_clip_mid_lyric_shows_line_immediately(self, tmp_path: Path) -> None:
        # Clip starts at 2.0 s, halfway through "One" (1-3 s): first frame must show it.
        spec = make_spec(clip_start_ms=2000, clip_end_ms=4000)
        output = render(spec, tmp_path)
        first = extract_frame(output, 0, tmp_path / "first.png")
        later = extract_frame(output, 1.5, tmp_path / "later.png")  # source 3.5 s: break
        assert max(first.getdata()) > 200
        assert max(later.getdata()) < 80

    def test_output_streams_and_duration(self, tmp_path: Path) -> None:
        spec = make_spec(clip_start_ms=4000, clip_end_ms=6500)
        output = render(spec, tmp_path)
        info = probe_output(output, "ffprobe")
        assert (info.video_codec, info.audio_codec) == ("h264", "aac")
        assert (info.width, info.height) == (640, 360)
        assert info.frame_rate == "30/1"
        assert info.duration_s == pytest.approx(2.5, abs=0.1)
        assert not (tmp_path / "output.partial.mp4").exists()
        assert '"framesWritten": 75' in (tmp_path / "progress.json").read_text()
