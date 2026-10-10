import io
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.models.assets import AssetMeta
from app.services.storage import AssetStore, FileTooLargeError, is_valid_asset_id


@pytest.fixture
def store(tmp_path: Path) -> AssetStore:
    return AssetStore(tmp_path / "assets")


def make_asset(store: AssetStore, created_at: datetime) -> str:
    asset_id = store.new_id("lyrics")
    store.write_upload(asset_id, "source.lrc", io.BytesIO(b"x"), max_bytes=10)
    store.save_meta(
        AssetMeta(
            id=asset_id,
            kind="lyrics",
            filename="a.lrc",
            stored_name="source.lrc",
            size_bytes=1,
            created_at=created_at,
        )
    )
    return asset_id


@pytest.mark.parametrize(
    ("asset_id", "valid"),
    [
        ("aud_" + "a" * 32, True),
        ("lrc_" + "0" * 32, True),
        ("job_" + "0" * 32, False),
        ("aud_" + "A" * 32, False),
        ("aud_../../etc", False),
        ("", False),
    ],
)
def test_asset_id_validation(asset_id: str, valid: bool) -> None:
    assert is_valid_asset_id(asset_id) is valid


def test_asset_dir_rejects_invalid_id(store: AssetStore) -> None:
    with pytest.raises(ValueError):
        store.asset_dir("../outside")


def test_write_upload_enforces_limit_and_cleans_up(store: AssetStore) -> None:
    asset_id = store.new_id("audio")
    with pytest.raises(FileTooLargeError):
        store.write_upload(asset_id, "source.mp3", io.BytesIO(b"x" * 11), max_bytes=10)
    assert not (store.root / asset_id).exists()


def test_sweep_removes_only_expired(store: AssetStore) -> None:
    now = datetime.now(timezone.utc)
    old = make_asset(store, now - timedelta(hours=25))
    fresh = make_asset(store, now - timedelta(hours=1))
    assert store.sweep_expired(timedelta(hours=24), now=now) == 1
    assert store.load_meta(old) is None
    assert store.load_meta(fresh) is not None


def test_sweep_removes_old_partial_dirs(store: AssetStore) -> None:
    partial = store.root / ("aud_" + "f" * 32)
    partial.mkdir(parents=True)
    two_days_ago = (datetime.now(timezone.utc) - timedelta(days=2)).timestamp()
    os.utime(partial, (two_days_ago, two_days_ago))
    assert store.sweep_expired(timedelta(hours=24)) == 1
    assert not partial.exists()


def test_sweep_without_root_is_noop(store: AssetStore) -> None:
    assert store.sweep_expired(timedelta(hours=24)) == 0
