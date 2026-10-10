import subprocess
from pathlib import Path

import pytest
from PIL import Image

from app.core.shared import DEFAULT_FONT_PATH, load_output_presets
from app.models.lyrics import LyricEvent
from app.services.media_probe import probe_output
from app.services.contract import DEFAULT_FONT_SIZE, find_active_index, font_size_px, frame_count, frame_source_time_ms
from app.services.effects import EffectParams
from app.services.renderer import FrameRenderer, RenderSpec, RenderStyle, render
from app.services.text_layout import MARGIN_X_RATIO, layout_text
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
    def test_default_font_size_uses_shorter_side(self) -> None:
        assert font_size_px(DEFAULT_FONT_SIZE, 1920, 1080) == 68
        assert font_size_px(DEFAULT_FONT_SIZE, 1080, 1920) == 68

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
        assert block.font_size < font_size_px(DEFAULT_FONT_SIZE, 640, 360)


NO_FADE = EffectParams(enter_ms=0, exit_ms=0)


def frame(renderer: FrameRenderer, time_ms: float) -> Image.Image:
    spec = renderer.spec
    return Image.frombytes("RGB", (spec.width, spec.height), renderer.frame_at(time_ms))


def text_bbox(image: Image.Image) -> tuple[int, int, int, int] | None:
    """Bounding box of bright (text) pixels."""
    return image.convert("L").point(lambda v: 255 if v > 128 else 0).getbbox()


class TestFrames:
    def test_blank_break_and_text_frames(self) -> None:
        renderer = FrameRenderer(make_spec(default_effect=NO_FADE))
        assert frame(renderer, 500).getcolors() == [(640 * 360, (0x11, 0x18, 0x27))]  # before any line
        assert frame(renderer, 4000).getcolors() == [(640 * 360, (0x11, 0x18, 0x27))]  # break
        assert max(frame(renderer, 2000).convert("L").getdata()) > 200  # white text drawn

    def test_static_frames_are_cached_per_event(self) -> None:
        renderer = FrameRenderer(make_spec(default_effect=NO_FADE))
        assert renderer.frame_at(1500) is renderer.frame_at(2500)

    def test_fade_in_and_out(self) -> None:
        renderer = FrameRenderer(make_spec(default_effect=EffectParams(enter_ms=500, exit_ms=500)))
        brightness = [max(frame(renderer, t).convert("L").getdata()) for t in (1000, 1250, 2000, 2900)]
        assert brightness[0] < 40  # first frame of the line: opacity 0
        assert brightness[0] < brightness[1] < brightness[2]
        assert brightness[3] < brightness[2]

    def test_wave_moves_glyphs_vertically(self) -> None:
        renderer = FrameRenderer(make_spec(default_effect=EffectParams(motion="wave", intensity=1, enter_ms=0, exit_ms=0)))
        static = text_bbox(frame(FrameRenderer(make_spec(default_effect=NO_FADE)), 1250))
        waved = text_bbox(frame(renderer, 1250))  # s = 0.25: glyph 0 at +A (down)
        assert static and waved
        assert waved[3] > static[3]  # bottom pushed down by the wave

    def test_wobble_rotates_clockwise(self) -> None:
        effect = EffectParams(motion="wobble", intensity=1, speed=1, enter_ms=0, exit_ms=0)
        spec = make_spec(events=[LyricEvent(id="evt_0", start_ms=0, end_ms=5000, text="WWWWWWWWWWWW")], default_effect=effect)
        image = frame(FrameRenderer(spec), 312.5).convert("L")  # s = 0.3125: sin(2π·0.8·s) = 1, max tilt
        # Clockwise on screen: the right end is lower than the left end.
        width = image.width
        def ink_center_y(x0: int, x1: int) -> float:
            ys = [y for y in range(image.height) for x in range(x0, x1) if image.getpixel((x, y)) > 128]
            return sum(ys) / len(ys)
        assert ink_center_y(width // 2 + 100, width // 2 + 200) > ink_center_y(width // 2 - 200, width // 2 - 100)

    def test_line_override_beats_default(self) -> None:
        spec = make_spec(
            default_effect=EffectParams(enter_ms=1000, exit_ms=0),
            line_overrides={"evt_0": NO_FADE},
        )
        assert max(frame(FrameRenderer(spec), 1000).convert("L").getdata()) > 200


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
        spec = make_spec(clip_start_ms=2000, clip_end_ms=4000, default_effect=NO_FADE)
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
