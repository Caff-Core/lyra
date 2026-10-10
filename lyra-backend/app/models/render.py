from datetime import datetime
from typing import Literal

from pydantic import Field

from app.core.shared import PresetId, Tier
from app.models.base import ApiModel
from app.services.effects import EffectParams

JobStatus = Literal["queued", "processing", "completed", "failed", "cancelled"]

OFFSET_LIMIT_MS = 5000
MIN_CLIP_MS = 500


class ClipRange(ApiModel):
    start_ms: int = Field(ge=0)
    end_ms: int = Field(gt=0)


class OutputSpec(ApiModel):
    preset: PresetId
    tier: Tier
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    fps: int = Field(gt=0)


class RenderRequest(ApiModel):
    """The project as sent by the editor (docs/glossary: Project)."""

    audio_id: str
    lyrics_id: str
    clip: ClipRange
    offset_ms: int = Field(default=0, ge=-OFFSET_LIMIT_MS, le=OFFSET_LIMIT_MS)
    output: OutputSpec
    default_effect: EffectParams = EffectParams()
    # Keyed by event id (evt_N); every key must exist in the lyrics.
    line_overrides: dict[str, EffectParams] = Field(default_factory=dict, max_length=2000)


class RenderErrorInfo(ApiModel):
    code: str
    message: str


class RenderJobResponse(ApiModel):
    job_id: str
    status: JobStatus
    progress: int
    download_url: str | None
    error: RenderErrorInfo | None
    created_at: datetime
