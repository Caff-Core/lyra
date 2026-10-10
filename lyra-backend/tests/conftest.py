import shutil
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import app

FIXTURES = Path(__file__).resolve().parents[2] / "shared" / "fixtures"

requires_ffmpeg = pytest.mark.skipif(
    shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None,
    reason="ffmpeg/ffprobe not installed",
)


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(_env_file=None, data_dir=tmp_path / "data")


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    app.dependency_overrides[get_settings] = lambda: settings
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def generated_audio(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    """WAV and M4A variants of the fixture tone, generated on demand."""
    if shutil.which("ffmpeg") is None:
        pytest.skip("ffmpeg not installed")
    out = tmp_path_factory.mktemp("audio")
    source = FIXTURES / "tone-20s.mp3"
    files = {"wav": out / "tone.wav", "m4a": out / "tone.m4a"}
    for target in files.values():
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(source), "-t", "5", str(target)],
            check=True,
        )
    return files
