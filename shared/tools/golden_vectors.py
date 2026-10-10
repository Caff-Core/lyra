#!/usr/bin/env python3
"""Reference implementation of the Lyra animation contract v1 and generator
for shared/golden-vectors.json.

Standard library only and deliberately independent of lyra-backend, so the
backend and frontend are both checked against a third implementation.

    python3 shared/tools/golden_vectors.py          # rewrite golden-vectors.json
    python3 shared/tools/golden_vectors.py --check  # exit 1 if the file is stale

Contract: docs/animation-contract/v1.md
"""

import json
import math
import sys
from bisect import bisect_right
from pathlib import Path

CONTRACT_VERSION = 1
OUTPUT = Path(__file__).resolve().parents[1] / "golden-vectors.json"

# ---- Constants (contract §3-§5) ----
REFERENCE_SHORT_SIDE = 1080
WAVE_AMPLITUDE_EM = 0.25
WAVE_BASE_HZ = 1.0
WAVE_PHASE_STEP_RAD = 0.5
WOBBLE_MAX_ANGLE_RAD = 6 * math.pi / 180
WOBBLE_SWAY_EM = 0.08
WOBBLE_BASE_HZ = 0.8


def round_half_up(x: float) -> int:
    """Contract §1: the only rounding used anywhere. Never Python round()/banker's."""
    return math.floor(x + 0.5)


# ---- Timing (contract §2) ----


def frame_count(clip_start_ms: int, clip_end_ms: int, fps: int) -> int:
    return max(1, round_half_up((clip_end_ms - clip_start_ms) * fps / 1000))


def frame_source_time_ms(clip_start_ms: int, frame: int, fps: int) -> float:
    return clip_start_ms + frame * 1000 / fps


def active_index(events: list[dict], time_ms: float, offset_ms: int) -> int:
    u = time_ms + offset_ms
    i = bisect_right([e["startMs"] for e in events], u) - 1
    if i < 0 or u >= events[i]["endMs"]:
        return -1
    return i


# ---- Layout scaling (contract §3) ----


def font_size_px(font_size: float, width: int, height: int) -> int:
    return max(1, round_half_up(font_size * min(width, height) / REFERENCE_SHORT_SIDE))


# ---- Effects (contract §4-§5) ----


def smoothstep(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def evaluate(effect: dict, event: dict, time_ms: float, offset_ms: int, font_px: float, glyph_count: int) -> dict:
    u = time_ms + offset_ms
    start, end = event["startMs"], event["endMs"]
    zero = {"opacity": 0.0, "rotation": 0.0, "dx": 0.0, "dy": 0.0, "glyphDy": [0.0] * glyph_count}
    if not (start <= u < end):
        return zero

    elapsed = u - start
    remaining = end - u
    enter, exit_ = effect["enterMs"], effect["exitMs"]
    entry = elapsed / enter if enter > 0 else 1.0
    leave = remaining / exit_ if exit_ > 0 else 1.0
    opacity = smoothstep(min(entry, leave))

    s = elapsed / 1000
    intensity, speed = effect["intensity"], effect["speed"]
    rotation = dx = dy = 0.0
    glyph_dy = [0.0] * glyph_count
    if effect["motion"] == "wave":
        amplitude = intensity * WAVE_AMPLITUDE_EM * font_px
        omega = 2 * math.pi * WAVE_BASE_HZ * speed
        glyph_dy = [amplitude * math.sin(omega * s + i * WAVE_PHASE_STEP_RAD) for i in range(glyph_count)]
    elif effect["motion"] == "wobble":
        phase = math.sin(2 * math.pi * WOBBLE_BASE_HZ * speed * s)
        rotation = intensity * WOBBLE_MAX_ANGLE_RAD * phase
        dx = intensity * WOBBLE_SWAY_EM * font_px * phase
    return {"opacity": opacity, "rotation": rotation, "dx": dx, "dy": dy, "glyphDy": glyph_dy}


# ---- Vector sets ----

TIMING_EVENTS = [
    {"id": "evt_0", "startMs": 1000, "endMs": 3000, "text": "One"},
    {"id": "evt_1", "startMs": 3000, "endMs": 5000, "text": ""},
    {"id": "evt_2", "startMs": 5000, "endMs": 5000, "text": "Tied"},
    {"id": "evt_3", "startMs": 5000, "endMs": 8000, "text": "Two"},
]


def active_event_vectors() -> list[dict]:
    cases = []
    for time_ms in [0, 999, 1000, 1000.5, 2999.9, 3000, 4999, 5000, 7999, 8000, 20000]:
        for offset in [0, 500, -500, 5000]:
            cases.append({"timeMs": time_ms, "offsetMs": offset, "expected": active_index(TIMING_EVENTS, time_ms, offset)})
    return [{"events": TIMING_EVENTS, "cases": cases}]


def frame_timing_vectors() -> list[dict]:
    out = []
    for start, end, fps in [(0, 2000, 30), (30000, 90000, 30), (1000, 1050, 30), (0, 1016, 30), (0, 1017, 30), (0, 1001, 24),
                            # Exact .5 frame counts: half-up gives 3 and 2; banker's rounding would give 2 and 2.
                            (0, 100, 25), (0, 60, 25)]:
        n = frame_count(start, end, fps)
        frames = sorted({0, 1, n // 2, n - 1})
        out.append({
            "clipStartMs": start,
            "clipEndMs": end,
            "fps": fps,
            "frameCount": n,
            "samples": [{"frame": f, "sourceTimeMs": frame_source_time_ms(start, f, fps)} for f in frames],
        })
    return out


def font_size_vectors() -> list[dict]:
    out = []
    # 66.5 at 1080 is an exact .5: half-up gives 67, banker's rounding 66.
    for font_size in [68, 40, 120, 67.5, 66.5]:
        for width, height in [(1920, 1080), (1280, 720), (1080, 1920), (720, 1280), (1080, 1080), (720, 720), (1080, 1350), (720, 900)]:
            out.append({"fontSize": font_size, "width": width, "height": height, "expectedPx": font_size_px(font_size, width, height)})
    return out


def effect_vectors() -> list[dict]:
    base_event = {"startMs": 10000, "endMs": 14000}
    effects = {
        "none-nofade": {"motion": "none", "intensity": 0.35, "speed": 1.0, "enterMs": 0, "exitMs": 0},
        "fade-default": {"motion": "none", "intensity": 0.35, "speed": 1.0, "enterMs": 250, "exitMs": 250},
        "fade-long": {"motion": "none", "intensity": 0.35, "speed": 1.0, "enterMs": 2000, "exitMs": 2000},
        "wave-default": {"motion": "wave", "intensity": 0.35, "speed": 1.0, "enterMs": 250, "exitMs": 250},
        "wave-max-fast": {"motion": "wave", "intensity": 1.0, "speed": 3.0, "enterMs": 0, "exitMs": 0},
        "wave-zero-intensity": {"motion": "wave", "intensity": 0.0, "speed": 1.0, "enterMs": 0, "exitMs": 0},
        "wobble-default": {"motion": "wobble", "intensity": 0.35, "speed": 1.0, "enterMs": 250, "exitMs": 250},
        "wobble-slow": {"motion": "wobble", "intensity": 1.0, "speed": 0.25, "enterMs": 0, "exitMs": 0},
    }
    times = [9999, 10000, 10062.5, 10125, 10250, 10500, 11000, 11250, 12000, 13750, 13875, 13999, 14000]
    out = []
    for name, effect in effects.items():
        cases = []
        for t in times:
            for offset in [0, 250]:
                cases.append({"timeMs": t, "offsetMs": offset, "expected": evaluate(effect, base_event, t, offset, 68, 6)})
        out.append({"name": name, "effect": effect, "event": base_event, "fontPx": 68, "glyphCount": 6, "cases": cases})
    # Short line: shorter than enter + exit, so the fades overlap.
    short = {"startMs": 0, "endMs": 300}
    fade = effects["fade-default"]
    out.append({
        "name": "fade-short-line",
        "effect": fade,
        "event": short,
        "fontPx": 45,
        "glyphCount": 1,
        "cases": [{"timeMs": t, "offsetMs": 0, "expected": evaluate(fade, short, t, 0, 45, 1)} for t in [0, 75, 150, 225, 299]],
    })
    return out


def build() -> dict:
    return {
        "contractVersion": CONTRACT_VERSION,
        "generatedBy": "shared/tools/golden_vectors.py",
        "tolerance": {"ms": 1e-6, "px": 1e-6, "rad": 1e-9, "opacity": 1e-9},
        "activeEvent": active_event_vectors(),
        "frameTiming": frame_timing_vectors(),
        "fontSize": font_size_vectors(),
        "effects": effect_vectors(),
    }


def serialize(data: dict) -> str:
    return json.dumps(data, indent=2) + "\n"


def main(argv: list[str]) -> int:
    text = serialize(build())
    if "--check" in argv:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != text:
            print(f"{OUTPUT} is stale; run: python3 shared/tools/golden_vectors.py", file=sys.stderr)
            return 1
        print("golden vectors up to date")
        return 0
    OUTPUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
