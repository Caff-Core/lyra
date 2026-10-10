"""Static text layout shared by every frame. Rules: docs/rendering/README.md."""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

# Fractions of the frame, chosen so 1080p desktop gets ~68 px text (spec §6 example).
FONT_SIZE_RATIO = 0.063  # of the shorter side
MARGIN_X_RATIO = 0.08  # each side, of the width
MAX_TEXT_HEIGHT_RATIO = 0.8  # of the height
LINE_HEIGHT = 1.25  # x font size
SHRINK_STEP = 0.9
MIN_FONT_RATIO = 0.5  # never shrink below half the base size


@dataclass(frozen=True)
class TextBlock:
    lines: tuple[str, ...]
    font_size: int
    line_height_px: float


@lru_cache(maxsize=32)
def load_font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size)


def base_font_size(width: int, height: int) -> int:
    return max(8, round(min(width, height) * FONT_SIZE_RATIO))


def wrap(text: str, font: ImageFont.FreeTypeFont, max_width: float) -> list[str]:
    """Greedy word wrap; words wider than the line are broken by character."""
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}" if current else word
        if font.getlength(candidate) <= max_width:
            current = candidate
            continue
        if current:
            lines.append(current)
        current = ""
        while font.getlength(word) > max_width and len(word) > 1:
            cut = len(word) - 1
            while cut > 1 and font.getlength(word[:cut]) > max_width:
                cut -= 1
            lines.append(word[:cut])
            word = word[cut:]
        current = word
    if current:
        lines.append(current)
    return lines


def layout_text(text: str, width: int, height: int, font_path: Path) -> TextBlock:
    """Wrap within the side margins; shrink the font until the block fits vertically."""
    max_width = width * (1 - 2 * MARGIN_X_RATIO)
    max_height = height * MAX_TEXT_HEIGHT_RATIO
    base = base_font_size(width, height)
    size = base
    while True:
        font = load_font(font_path, size)
        lines = wrap(text, font, max_width)
        line_height = size * LINE_HEIGHT
        fits = len(lines) * line_height <= max_height
        next_size = int(size * SHRINK_STEP)
        if fits or next_size < base * MIN_FONT_RATIO:
            return TextBlock(tuple(lines), size, line_height)
        size = next_size
