from typing import Annotated

from fastapi import Depends

from app import __version__
from app.core.config import Settings, get_settings
from app.models.health import HealthResponse
from app.services.ffmpeg import check_binary
from app.utils.helpers import create_router

router = create_router("health")


@router.get("", response_model=HealthResponse, response_model_by_alias=True)
def get_health(settings: Annotated[Settings, Depends(get_settings)]) -> HealthResponse:
    """Liveness plus FFmpeg availability. Always 200; `degraded` if FFmpeg is missing."""
    ffmpeg = check_binary(settings.ffmpeg_path)
    ffprobe = check_binary(settings.ffprobe_path)
    status = "ok" if ffmpeg.available and ffprobe.available else "degraded"
    return HealthResponse(
        status=status, version=__version__, ffmpeg=ffmpeg, ffprobe=ffprobe
    )
