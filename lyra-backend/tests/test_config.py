import pytest

from app.core.config import Settings


def test_defaults() -> None:
    settings = Settings(_env_file=None)
    assert settings.debug is False
    assert settings.max_concurrent_renders == 1
    assert settings.ffmpeg_path == "ffmpeg"


def test_cors_origins_from_comma_separated_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LYRA_CORS_ORIGINS", "http://a.test, http://b.test,")
    settings = Settings(_env_file=None)
    assert settings.cors_origins == ["http://a.test", "http://b.test"]


def test_rejects_non_positive_limits(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LYRA_MAX_AUDIO_MB", "0")
    with pytest.raises(ValueError):
        Settings(_env_file=None)
