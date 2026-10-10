import os
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from tests.conftest import FIXTURES, requires_ffmpeg

pytestmark = requires_ffmpeg

OUTPUT_720 = {"preset": "desktop", "tier": "720p", "width": 1280, "height": 720, "fps": 30}


@pytest.fixture
def assets(client: TestClient) -> dict[str, str]:
    audio = client.post(
        "/api/v1/assets/audio", files={"file": ("tone.mp3", (FIXTURES / "tone-20s.mp3").read_bytes())}
    ).json()
    lyrics = client.post(
        "/api/v1/assets/lyrics", files={"file": ("tone.lrc", (FIXTURES / "tone-20s.lrc").read_bytes())}
    ).json()
    return {"audioId": audio["id"], "lyricsId": lyrics["id"]}


def request_body(assets: dict[str, str], **overrides) -> dict:
    body = {**assets, "clip": {"startMs": 2000, "endMs": 4000}, "offsetMs": 0, "output": OUTPUT_720}
    body.update(overrides)
    return body


def wait_for(client: TestClient, job_id: str, statuses: set[str], timeout_s: float = 60) -> dict:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        job = client.get(f"/api/v1/renders/{job_id}").json()
        if job["status"] in statuses:
            return job
        time.sleep(0.1)
    raise AssertionError(f"job {job_id} never reached {statuses}")


def test_render_download_and_delete(client: TestClient, assets: dict[str, str], settings: Settings) -> None:
    body = request_body(
        assets,
        defaultEffect={"motion": "wave", "intensity": 0.5, "speed": 1, "enterMs": 200, "exitMs": 200},
        lineOverrides={"evt_1": {"motion": "wobble", "intensity": 1, "speed": 2, "enterMs": 0, "exitMs": 0}},
    )
    created = client.post("/api/v1/renders", json=body)
    assert created.status_code == 202
    job = created.json()
    assert job["status"] in {"queued", "processing"}
    assert job["downloadUrl"] is None

    done = wait_for(client, job["jobId"], {"completed", "failed"})
    assert done["status"] == "completed", done
    assert done["progress"] == 100
    assert done["downloadUrl"] == f"/api/v1/renders/{job['jobId']}/download"

    download = client.get(done["downloadUrl"])
    assert download.status_code == 200
    assert download.headers["content-type"] == "video/mp4"
    assert 'filename="lyra-tone-0m02s-0m04s.mp4"' in download.headers["content-disposition"]
    assert download.content[4:8] == b"ftyp"

    assert client.delete(f"/api/v1/renders/{job['jobId']}").status_code == 204
    assert client.get(f"/api/v1/renders/{job['jobId']}").status_code == 404
    assert not (settings.data_dir / "renders" / job["jobId"]).exists()


def test_cancel_running_render(client: TestClient, assets: dict[str, str], settings: Settings) -> None:
    body = request_body(
        assets,
        clip={"startMs": 0, "endMs": 20000},
        output={"preset": "desktop", "tier": "1080p", "width": 1920, "height": 1080, "fps": 30},
    )
    job = client.post("/api/v1/renders", json=body).json()
    wait_for(client, job["jobId"], {"processing"})
    time.sleep(0.3)
    from app.main import app

    pid = app.state.job_manager.jobs[job["jobId"]].process.pid

    assert client.delete(f"/api/v1/renders/{job['jobId']}").status_code == 204
    cancelled = client.get(f"/api/v1/renders/{job['jobId']}").json()
    assert cancelled["status"] == "cancelled"
    assert not (settings.data_dir / "renders" / job["jobId"]).exists()
    assert client.get(f"/api/v1/renders/{job['jobId']}/download").status_code == 409
    # Worker and ffmpeg share a process group; the whole group must be gone.
    with pytest.raises(ProcessLookupError):
        os.killpg(pid, 0)


def test_jobs_queue_beyond_concurrency(client: TestClient, assets: dict[str, str]) -> None:
    first = client.post("/api/v1/renders", json=request_body(assets)).json()
    second = client.post("/api/v1/renders", json=request_body(assets)).json()
    assert client.get(f"/api/v1/renders/{second['jobId']}").json()["status"] == "queued"
    assert wait_for(client, first["jobId"], {"completed"})["status"] == "completed"
    assert wait_for(client, second["jobId"], {"completed"})["status"] == "completed"


@pytest.mark.parametrize(
    ("overrides", "status", "code"),
    [
        ({"clip": {"startMs": 0, "endMs": 30000}}, 422, "invalid_clip"),
        ({"clip": {"startMs": 1000, "endMs": 1200}}, 422, "invalid_clip"),
        ({"clip": {"startMs": 3000, "endMs": 2000}}, 422, "invalid_clip"),
        ({"clip": {"startMs": -1, "endMs": 2000}}, 422, "validation_error"),
        ({"offsetMs": 9000}, 422, "validation_error"),
        ({"output": {**OUTPUT_720, "width": 1300}}, 422, "invalid_output"),
        ({"output": {**OUTPUT_720, "fps": 60}}, 422, "invalid_output"),
        ({"output": {**OUTPUT_720, "preset": "ultrawide"}}, 422, "validation_error"),
        ({"defaultEffect": {"motion": "spin"}}, 422, "validation_error"),
        ({"defaultEffect": {"motion": "wave", "intensity": 1.5}}, 422, "validation_error"),
        ({"defaultEffect": {"motion": "wave", "speed": 0.1}}, 422, "validation_error"),
        ({"lineOverrides": {"evt_99": {"motion": "wave"}}}, 422, "invalid_override"),
        ({"audioId": "aud_" + "0" * 32}, 404, "asset_not_found"),
        ({"lyricsId": "../../etc"}, 404, "asset_not_found"),
    ],
)
def test_rejects_invalid_requests(
    client: TestClient, assets: dict[str, str], overrides: dict, status: int, code: str
) -> None:
    response = client.post("/api/v1/renders", json=request_body(assets, **overrides))
    assert response.status_code == status, response.text
    assert response.json()["error"]["code"] == code


def test_clip_longer_than_limit(client: TestClient, assets: dict[str, str], settings: Settings) -> None:
    settings.max_clip_duration_s = 1
    response = client.post("/api/v1/renders", json=request_body(assets))
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_clip"


def test_unknown_job(client: TestClient) -> None:
    for path in ["job_" + "0" * 32, "not-a-job"]:
        assert client.get(f"/api/v1/renders/{path}").status_code == 404
        assert client.delete(f"/api/v1/renders/{path}").status_code == 404


def test_ffmpeg_missing(client: TestClient, assets: dict[str, str], settings: Settings) -> None:
    settings.ffmpeg_path = "lyra-no-such-binary"
    response = client.post("/api/v1/renders", json=request_body(assets))
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "ffmpeg_unavailable"


def test_failed_render_reports_error(client: TestClient, assets: dict[str, str], settings: Settings) -> None:
    # Break the stored audio after upload: ffmpeg fails, the job reports a safe error.
    audio_dir = settings.data_dir / "assets" / assets["audioId"]
    (audio_dir / "source.mp3").write_bytes(b"ID3" + b"\x00" * 100)
    job = client.post("/api/v1/renders", json=request_body(assets)).json()
    failed = wait_for(client, job["jobId"], {"failed", "completed"})
    assert failed["status"] == "failed"
    assert failed["error"]["code"] == "ffmpeg_failed"
    assert str(Path(audio_dir)) not in failed["error"]["message"]


def test_shutdown_kills_running_render(settings: Settings) -> None:
    from app.core.config import get_settings
    from app.main import app

    app.dependency_overrides[get_settings] = lambda: settings
    with TestClient(app) as client:
        audio = client.post(
            "/api/v1/assets/audio", files={"file": ("t.mp3", (FIXTURES / "tone-20s.mp3").read_bytes())}
        ).json()
        lyrics = client.post(
            "/api/v1/assets/lyrics", files={"file": ("t.lrc", (FIXTURES / "tone-20s.lrc").read_bytes())}
        ).json()
        body = request_body(
            {"audioId": audio["id"], "lyricsId": lyrics["id"]},
            clip={"startMs": 0, "endMs": 20000},
            output={"preset": "desktop", "tier": "1080p", "width": 1920, "height": 1080, "fps": 30},
        )
        job = client.post("/api/v1/renders", json=body).json()
        wait_for(client, job["jobId"], {"processing"})
        pid = app.state.job_manager.jobs[job["jobId"]].process.pid
    app.dependency_overrides.clear()

    with pytest.raises(ProcessLookupError):
        os.killpg(pid, 0)
