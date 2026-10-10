from fastapi.testclient import TestClient

from app.core.config import Settings
from tests.conftest import requires_ffmpeg


@requires_ffmpeg
def test_health_ok(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["ffmpeg"]["available"] is True
    assert body["ffmpeg"]["version"]
    assert body["ffprobe"]["available"] is True


def test_health_degraded_when_ffmpeg_missing(
    client: TestClient, settings: Settings
) -> None:
    settings.ffmpeg_path = "lyra-no-such-binary"
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "degraded"
    assert body["ffmpeg"] == {"available": False, "version": None}
