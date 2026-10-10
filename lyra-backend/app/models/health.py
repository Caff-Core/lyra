from typing import Literal

from app.models.base import ApiModel


class BinaryStatus(ApiModel):
    available: bool
    version: str | None = None


class HealthResponse(ApiModel):
    status: Literal["ok", "degraded"]
    version: str
    ffmpeg: BinaryStatus
    ffprobe: BinaryStatus
