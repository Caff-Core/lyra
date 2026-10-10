from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from tests.conftest import FIXTURES, requires_ffmpeg

MP3 = FIXTURES / "tone-20s.mp3"
LRC = FIXTURES / "tone-20s.lrc"


def upload(client: TestClient, kind: str, name: str, content: bytes):
    return client.post(f"/api/v1/assets/{kind}", files={"file": (name, content)})


def stored_assets(settings: Settings) -> list[Path]:
    root = settings.data_dir / "assets"
    return list(root.iterdir()) if root.exists() else []


def error_code(response) -> str:
    return response.json()["error"]["code"]


@requires_ffmpeg
class TestAudioUpload:
    def test_mp3_fixture(self, client: TestClient, settings: Settings) -> None:
        response = upload(client, "audio", "tone-20s.mp3", MP3.read_bytes())
        assert response.status_code == 201
        body = response.json()
        assert body["id"].startswith("aud_")
        assert body["filename"] == "tone-20s.mp3"
        assert body["sizeBytes"] == MP3.stat().st_size
        assert 19_900 <= body["durationMs"] <= 20_200
        assert body["codec"] == "mp3"
        assert body["channels"] == 1
        asset_dir = settings.data_dir / "assets" / body["id"]
        assert sorted(p.name for p in asset_dir.iterdir()) == ["meta.json", "source.mp3"]

    @pytest.mark.parametrize("kind", ["wav", "m4a"])
    def test_other_formats(
        self, client: TestClient, generated_audio: dict[str, Path], kind: str
    ) -> None:
        response = upload(client, "audio", f"tone.{kind}", generated_audio[kind].read_bytes())
        assert response.status_code == 201, response.text
        assert 4_900 <= response.json()["durationMs"] <= 5_200

    def test_unsupported_extension(self, client: TestClient) -> None:
        response = upload(client, "audio", "tone.ogg", MP3.read_bytes())
        assert response.status_code == 415
        assert error_code(response) == "unsupported_media_type"

    def test_signature_mismatch(self, client: TestClient) -> None:
        response = upload(client, "audio", "tone.wav", MP3.read_bytes())
        assert response.status_code == 415

    def test_corrupt_audio(self, client: TestClient, settings: Settings) -> None:
        response = upload(client, "audio", "bad.mp3", b"ID3" + b"\x00garbage" * 200)
        assert response.status_code == 422
        assert error_code(response) == "invalid_audio"
        assert stored_assets(settings) == []

    def test_too_long(self, client: TestClient, settings: Settings) -> None:
        settings.max_audio_duration_s = 10
        response = upload(client, "audio", "tone.mp3", MP3.read_bytes())
        assert response.status_code == 422
        assert error_code(response) == "audio_too_long"
        assert stored_assets(settings) == []

    def test_ffprobe_missing(self, client: TestClient, settings: Settings) -> None:
        settings.ffprobe_path = "lyra-no-such-binary"
        response = upload(client, "audio", "tone.mp3", MP3.read_bytes())
        assert response.status_code == 503
        assert error_code(response) == "ffmpeg_unavailable"
        assert "lyra-no-such-binary" not in response.text

    def test_filename_is_display_only(self, client: TestClient, settings: Settings) -> None:
        response = upload(client, "audio", "../../evil.mp3", MP3.read_bytes())
        assert response.status_code == 201
        assert response.json()["filename"] == "evil.mp3"
        assert len(stored_assets(settings)) == 1
        assert not (settings.data_dir / "evil.mp3").exists()


class TestLyricsUpload:
    def test_fixture(self, client: TestClient) -> None:
        response = upload(client, "lyrics", "tone-20s.lrc", LRC.read_bytes())
        assert response.status_code == 201
        body = response.json()
        assert body["id"].startswith("lrc_")
        assert body["metadata"]["title"] == "Lyra Test Tone"
        events = body["events"]
        assert [e["text"] for e in events] == [
            "Lyra test tone begins",
            "Pitch step one",
            "Repeated line",
            "",
            "After a short break",
            "Repeated line",
            "Final line holds to the end",
        ]
        # Without audio, the final event uses the default 5 s hold.
        assert events[-1]["endMs"] == 23_000
        assert body["warnings"] == []

    def test_invalid_lrc(self, client: TestClient, settings: Settings) -> None:
        response = upload(client, "lyrics", "bad.lrc", b"[00:01.00]ok\n[00:99.00]bad")
        assert response.status_code == 422
        error = response.json()["error"]
        assert error["code"] == "invalid_lrc"
        assert error["details"] == {"line": 2}
        assert stored_assets(settings) == []

    def test_wrong_extension(self, client: TestClient) -> None:
        response = upload(client, "lyrics", "lyrics.txt", LRC.read_bytes())
        assert response.status_code == 415

    def test_too_large(self, client: TestClient, settings: Settings) -> None:
        settings.max_lyrics_kb = 1
        response = upload(client, "lyrics", "big.lrc", b"[00:01.00]" + b"a" * 2048)
        assert response.status_code == 413
        assert error_code(response) == "file_too_large"
        assert stored_assets(settings) == []


class TestGetLyrics:
    @requires_ffmpeg
    def test_final_event_ends_at_audio_end(self, client: TestClient) -> None:
        audio = upload(client, "audio", "tone.mp3", MP3.read_bytes()).json()
        lyrics = upload(client, "lyrics", "tone.lrc", LRC.read_bytes()).json()
        response = client.get(
            f"/api/v1/assets/lyrics/{lyrics['id']}", params={"audioId": audio["id"]}
        )
        assert response.status_code == 200
        assert response.json()["events"][-1]["endMs"] == audio["durationMs"]

    def test_without_audio(self, client: TestClient) -> None:
        lyrics = upload(client, "lyrics", "tone.lrc", LRC.read_bytes()).json()
        response = client.get(f"/api/v1/assets/lyrics/{lyrics['id']}")
        assert response.json()["events"] == lyrics["events"]

    @pytest.mark.parametrize(
        "lyrics_id", ["lrc_" + "0" * 32, "aud_" + "0" * 32, "not-an-id", "..%2F..%2Fetc"]
    )
    def test_unknown_or_malformed_id(self, client: TestClient, lyrics_id: str) -> None:
        response = client.get(f"/api/v1/assets/lyrics/{lyrics_id}")
        assert response.status_code == 404

    def test_unknown_audio_id(self, client: TestClient) -> None:
        lyrics = upload(client, "lyrics", "tone.lrc", LRC.read_bytes()).json()
        response = client.get(
            f"/api/v1/assets/lyrics/{lyrics['id']}", params={"audioId": "aud_" + "0" * 32}
        )
        assert response.status_code == 404
        assert error_code(response) == "asset_not_found"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("song.mp3", "song.mp3"),
        ("../../etc/passwd.lrc", "passwd.lrc"),
        ("C:\\Users\\me\\song.mp3", "song.mp3"),
        ("bad\x00\x07name.lrc", "badname.lrc"),
        ("", "upload"),
        (None, "upload"),
        ("a" * 300 + ".mp3", "a" * 251 + ".mp3"),
    ],
)
def test_display_name_sanitized(raw: str | None, expected: str) -> None:
    from app.services.assets import _display_name

    assert _display_name(raw) == expected
