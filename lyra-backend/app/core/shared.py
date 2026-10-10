"""Access to the repo-level shared/ contracts (presets, fonts, fixtures)."""

from functools import lru_cache
from typing import Literal

from pydantic import BaseModel

from app.core.config import BACKEND_ROOT

SHARED_DIR = BACKEND_ROOT.parent / "shared"
DEFAULT_FONT_PATH = SHARED_DIR / "fonts" / "inter" / "Inter-SemiBold.ttf"

PresetId = Literal["desktop", "mobile", "square", "portrait"]
Tier = Literal["1080p", "720p"]


class PresetTiers(BaseModel):
    model_config = {"populate_by_name": True}

    p1080: tuple[int, int]
    p720: tuple[int, int]

    def for_tier(self, tier: Tier) -> tuple[int, int]:
        return self.p1080 if tier == "1080p" else self.p720


class OutputPreset(BaseModel):
    id: PresetId
    label: str
    aspect: str
    tiers: PresetTiers


class OutputPresets(BaseModel):
    version: Literal[1]
    fps: int
    presets: list[OutputPreset]

    def dimensions(self, preset: PresetId, tier: Tier) -> tuple[int, int] | None:
        for item in self.presets:
            if item.id == preset:
                return item.tiers.for_tier(tier)
        return None


@lru_cache
def load_output_presets() -> OutputPresets:
    """shared/output-presets.json — same file the frontend uses (ADR 0009, 0014)."""
    import json

    raw = json.loads((SHARED_DIR / "output-presets.json").read_text(encoding="utf-8"))
    for preset in raw["presets"]:
        tiers = preset["tiers"]
        preset["tiers"] = {"p1080": tiers["1080p"], "p720": tiers["720p"]}
    return OutputPresets.model_validate(raw)
