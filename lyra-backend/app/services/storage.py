"""Local asset storage. Layout and retention: ADR 0008."""

import logging
import re
import shutil
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import BinaryIO

from app.models.assets import AssetMeta

logger = logging.getLogger(__name__)

CHUNK_SIZE = 1024 * 1024
META_FILE = "meta.json"
_ASSET_ID = re.compile(r"^(aud|lrc)_[0-9a-f]{32}$")
_PREFIX = {"audio": "aud", "lyrics": "lrc"}


class FileTooLargeError(Exception):
    pass


def is_valid_asset_id(asset_id: str) -> bool:
    return _ASSET_ID.fullmatch(asset_id) is not None


class AssetStore:
    """Assets live in `<root>/<id>/` with the upload and a meta.json."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def new_id(self, kind: str) -> str:
        return f"{_PREFIX[kind]}_{uuid.uuid4().hex}"

    def asset_dir(self, asset_id: str) -> Path:
        # The id check is what keeps user input out of filesystem paths.
        if not is_valid_asset_id(asset_id):
            raise ValueError("Invalid asset id")
        return self.root / asset_id

    def write_upload(
        self, asset_id: str, stored_name: str, source: BinaryIO, max_bytes: int
    ) -> Path:
        """Copy `source` in chunks, enforcing `max_bytes`. Returns the final path."""
        directory = self.asset_dir(asset_id)
        directory.mkdir(parents=True, exist_ok=False)
        partial = directory / f"{stored_name}.partial"
        written = 0
        try:
            with partial.open("wb") as out:
                while chunk := source.read(CHUNK_SIZE):
                    written += len(chunk)
                    if written > max_bytes:
                        raise FileTooLargeError
                    out.write(chunk)
            final = directory / stored_name
            partial.rename(final)
            return final
        except BaseException:
            self.delete(asset_id)
            raise

    def save_meta(self, meta: AssetMeta) -> None:
        directory = self.asset_dir(meta.id)
        tmp = directory / f"{META_FILE}.tmp"
        tmp.write_text(meta.model_dump_json(), encoding="utf-8")
        tmp.rename(directory / META_FILE)

    def load_meta(self, asset_id: str) -> AssetMeta | None:
        if not is_valid_asset_id(asset_id):
            return None
        path = self.root / asset_id / META_FILE
        try:
            return AssetMeta.model_validate_json(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def file_path(self, meta: AssetMeta) -> Path:
        return self.asset_dir(meta.id) / meta.stored_name

    def delete(self, asset_id: str) -> None:
        shutil.rmtree(self.asset_dir(asset_id), ignore_errors=True)

    def sweep_expired(self, retention: timedelta, now: datetime | None = None) -> int:
        """Delete assets older than `retention`. Returns how many were removed."""
        if not self.root.is_dir():
            return 0
        now = now or datetime.now(timezone.utc)
        removed = 0
        for directory in self.root.iterdir():
            if not directory.is_dir():
                continue
            meta = self.load_meta(directory.name)
            if meta is not None:
                created = meta.created_at
            else:
                # Partial or foreign directory: fall back to mtime.
                created = datetime.fromtimestamp(directory.stat().st_mtime, timezone.utc)
            if now - created > retention:
                shutil.rmtree(directory, ignore_errors=True)
                removed += 1
        if removed:
            logger.info("Swept %d expired asset(s)", removed)
        return removed
