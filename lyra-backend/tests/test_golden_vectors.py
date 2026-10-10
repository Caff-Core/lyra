"""Backend side of the animation contract: every vector in shared/golden-vectors.json.

The vectors come from shared/tools/golden_vectors.py (an independent reference);
the frontend runs the same file in src/lib/goldenVectors.test.ts.
"""

import json
import subprocess
import sys

import pytest

from app.models.lyrics import LyricEvent
from app.services.effects import EffectParams, evaluate
from app.services.contract import (
    CONTRACT_VERSION,
    find_active_index,
    font_size_px,
    frame_count,
    frame_source_time_ms,
)
from tests.conftest import FIXTURES

SHARED = FIXTURES.parent
VECTORS = json.loads((SHARED / "golden-vectors.json").read_text(encoding="utf-8"))
TOL = VECTORS["tolerance"]


def test_contract_version_matches() -> None:
    assert VECTORS["contractVersion"] == CONTRACT_VERSION


def test_vectors_are_up_to_date() -> None:
    result = subprocess.run(
        [sys.executable, str(SHARED / "tools" / "golden_vectors.py"), "--check"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("group", VECTORS["activeEvent"])
def test_active_event(group: dict) -> None:
    events = [LyricEvent.model_validate(e) for e in group["events"]]
    starts = [e.start_ms for e in events]
    for case in group["cases"]:
        got = find_active_index(starts, events, case["timeMs"], case["offsetMs"])
        assert got == case["expected"], case


@pytest.mark.parametrize("vector", VECTORS["frameTiming"], ids=lambda v: f"{v['clipEndMs']}@{v['fps']}")
def test_frame_timing(vector: dict) -> None:
    assert frame_count(vector["clipStartMs"], vector["clipEndMs"], vector["fps"]) == vector["frameCount"]
    for sample in vector["samples"]:
        got = frame_source_time_ms(vector["clipStartMs"], sample["frame"], vector["fps"])
        assert got == pytest.approx(sample["sourceTimeMs"], abs=TOL["ms"])


def test_font_size() -> None:
    for vector in VECTORS["fontSize"]:
        assert font_size_px(vector["fontSize"], vector["width"], vector["height"]) == vector["expectedPx"], vector


@pytest.mark.parametrize("vector", VECTORS["effects"], ids=lambda v: v["name"])
def test_effects(vector: dict) -> None:
    effect = EffectParams.model_validate(vector["effect"])
    event = vector["event"]
    for case in vector["cases"]:
        got = evaluate(
            effect,
            event["startMs"],
            event["endMs"],
            case["timeMs"],
            case["offsetMs"],
            vector["fontPx"],
            vector["glyphCount"],
        )
        expected = case["expected"]
        assert got.opacity == pytest.approx(expected["opacity"], abs=TOL["opacity"]), case
        assert got.rotation == pytest.approx(expected["rotation"], abs=TOL["rad"]), case
        assert got.dx == pytest.approx(expected["dx"], abs=TOL["px"]), case
        assert got.dy == pytest.approx(expected["dy"], abs=TOL["px"]), case
        assert got.glyph_dy == pytest.approx(tuple(expected["glyphDy"]), abs=TOL["px"]), case
