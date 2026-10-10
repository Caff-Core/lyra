"""Animation contract v1, timing and scaling parts (docs/animation-contract/v1.md).

Mirrored by lyra-frontend/src/lib/timing.ts and layout.ts; both are checked
against shared/golden-vectors.json.
"""

import math
from bisect import bisect_right
from collections.abc import Sequence

from app.models.lyrics import LyricEvent

CONTRACT_VERSION = 1
REFERENCE_SHORT_SIDE = 1080
DEFAULT_FONT_SIZE = 68


def round_half_up(x: float) -> int:
    """The only rounding in the contract. Python's round() is banker's rounding."""
    return math.floor(x + 0.5)


def frame_count(clip_start_ms: int, clip_end_ms: int, fps: int) -> int:
    return max(1, round_half_up((clip_end_ms - clip_start_ms) * fps / 1000))


def frame_source_time_ms(clip_start_ms: int, frame_index: int, fps: int) -> float:
    """Source (song) time of a frame: lyric lookup uses source time (spec §4.3)."""
    return clip_start_ms + frame_index * 1000 / fps


def find_active_index(
    starts: Sequence[int], events: Sequence[LyricEvent], time_ms: float, offset_ms: int
) -> int:
    """Active when start <= t + offset < end; positive offset = lyrics earlier."""
    t = time_ms + offset_ms
    index = bisect_right(starts, t) - 1
    if index < 0 or t >= events[index].end_ms:
        return -1
    return index


def font_size_px(font_size: float, width: int, height: int) -> int:
    """`font_size` is px at a 1080 short side; scales with the output."""
    return max(1, round_half_up(font_size * min(width, height) / REFERENCE_SHORT_SIDE))
