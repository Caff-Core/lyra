from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Runtime configuration, read from LYRA_* environment variables and .env files."""

    model_config = SettingsConfigDict(
        env_prefix="LYRA_",
        # Later files win: repo-root .env, then lyra-backend/.env.
        env_file=(BACKEND_ROOT.parent / ".env", BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    debug: bool = False
    data_dir: Path = BACKEND_ROOT / "data"
    # Wide open until deployment; see docs/known-issues.
    cors_origins: Annotated[list[str], NoDecode] = ["*"]

    max_audio_mb: int = Field(default=100, gt=0)
    max_lyrics_kb: int = Field(default=1024, gt=0)
    max_audio_duration_s: int = Field(default=900, gt=0)
    max_clip_duration_s: int = Field(default=300, gt=0)
    retention_hours: int = Field(default=24, gt=0)
    max_concurrent_renders: int = Field(default=1, gt=0)

    ffmpeg_path: str = "ffmpeg"
    ffprobe_path: str = "ffprobe"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_origins(cls, value: object) -> object:
        """Accept a comma-separated string, e.g. 'http://a,http://b'."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance; override in tests via dependency_overrides."""
    return Settings()
