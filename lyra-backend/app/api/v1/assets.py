from typing import Annotated

from fastapi import Depends, Query, UploadFile

from app.core.config import Settings, get_settings
from app.models.assets import AudioAssetResponse, LyricsAssetResponse
from app.services import assets
from app.services.storage import AssetStore
from app.utils.helpers import create_router

router = create_router("assets")

SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_asset_store(settings: SettingsDep) -> AssetStore:
    return AssetStore(settings.data_dir / "assets")


StoreDep = Annotated[AssetStore, Depends(get_asset_store)]


# Sync handlers: ffprobe and file copies run in FastAPI's threadpool.
@router.post("/audio", status_code=201, response_model=AudioAssetResponse)
def upload_audio(file: UploadFile, store: StoreDep, settings: SettingsDep) -> AudioAssetResponse:
    """Upload .mp3/.wav/.m4a audio; validated with ffprobe."""
    return assets.save_audio(store, settings, file.filename, file.file)


@router.post("/lyrics", status_code=201, response_model=LyricsAssetResponse)
def upload_lyrics(file: UploadFile, store: StoreDep, settings: SettingsDep) -> LyricsAssetResponse:
    """Upload an .lrc file; returns parsed events and warnings."""
    return assets.save_lyrics(store, settings, file.filename, file.file)


@router.get("/lyrics/{lyrics_id}", response_model=LyricsAssetResponse)
def get_lyrics(
    lyrics_id: str,
    store: StoreDep,
    audio_id: Annotated[str | None, Query(alias="audioId")] = None,
) -> LyricsAssetResponse:
    """Parsed lyrics. Pass audioId so the final event ends at the audio's end."""
    return assets.get_lyrics(store, lyrics_id, audio_id)
