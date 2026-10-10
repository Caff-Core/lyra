"""Effect evaluation, animation contract v1 §4-§5 (docs/animation-contract/v1.md).

Mirrored by lyra-frontend/src/lib/effects.ts; both are checked against
shared/golden-vectors.json.
"""

import math
from dataclasses import dataclass
from typing import Literal

from pydantic import Field

from app.models.base import ApiModel

Motion = Literal["none", "wave", "wobble"]

WAVE_AMPLITUDE_EM = 0.25
WAVE_BASE_HZ = 1.0
WAVE_PHASE_STEP_RAD = 0.5
WOBBLE_MAX_ANGLE_RAD = 6 * math.pi / 180
WOBBLE_SWAY_EM = 0.08
WOBBLE_BASE_HZ = 0.8


class EffectParams(ApiModel):
    """Wire format: {motion, intensity, speed, enterMs, exitMs} (contract §4)."""

    motion: Motion = "none"
    intensity: float = Field(default=0.35, ge=0, le=1)
    speed: float = Field(default=1.0, ge=0.25, le=3)
    enter_ms: int = Field(default=250, ge=0, le=2000)
    exit_ms: int = Field(default=250, ge=0, le=2000)


@dataclass(frozen=True)
class EffectState:
    opacity: float
    rotation: float  # radians, clockwise-positive on screen
    dx: float
    dy: float
    glyph_dy: tuple[float, ...]

    @property
    def is_static(self) -> bool:
        """Full opacity and no motion: the frame equals the plain text frame."""
        return (
            self.opacity == 1.0
            and self.rotation == 0.0
            and self.dx == 0.0
            and self.dy == 0.0
            and not any(self.glyph_dy)
        )


def smoothstep(x: float) -> float:
    c = min(1.0, max(0.0, x))
    return c * c * (3 - 2 * c)


def evaluate(
    effect: EffectParams,
    start_ms: int,
    end_ms: int,
    time_ms: float,
    offset_ms: int,
    font_px: float,
    glyph_count: int,
) -> EffectState:
    u = time_ms + offset_ms
    if not (start_ms <= u < end_ms):
        return EffectState(0.0, 0.0, 0.0, 0.0, (0.0,) * glyph_count)

    elapsed = u - start_ms
    remaining = end_ms - u
    entry = elapsed / effect.enter_ms if effect.enter_ms > 0 else 1.0
    leave = remaining / effect.exit_ms if effect.exit_ms > 0 else 1.0
    opacity = smoothstep(min(entry, leave))

    s = elapsed / 1000
    rotation = dx = 0.0
    glyph_dy: tuple[float, ...] = (0.0,) * glyph_count
    if effect.motion == "wave":
        amplitude = effect.intensity * WAVE_AMPLITUDE_EM * font_px
        omega = 2 * math.pi * WAVE_BASE_HZ * effect.speed
        glyph_dy = tuple(
            amplitude * math.sin(omega * s + g * WAVE_PHASE_STEP_RAD) for g in range(glyph_count)
        )
    elif effect.motion == "wobble":
        phase = math.sin(2 * math.pi * WOBBLE_BASE_HZ * effect.speed * s)
        rotation = effect.intensity * WOBBLE_MAX_ANGLE_RAD * phase
        dx = effect.intensity * WOBBLE_SWAY_EM * font_px * phase
    return EffectState(opacity, rotation, dx, 0.0, glyph_dy)


def glyph_count(lines: tuple[str, ...] | list[str]) -> int:
    """Contract §3.4: code points across lines joined by single spaces."""
    return sum(len(line) for line in lines) + max(0, len(lines) - 1)
