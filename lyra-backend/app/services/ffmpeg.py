"""Thin wrappers around the system ffmpeg/ffprobe binaries."""

import shutil
import subprocess

from app.models.health import BinaryStatus

VERSION_TIMEOUT_S = 5


def check_binary(path: str) -> BinaryStatus:
    """Report whether a binary is runnable and its version (first line of `-version`)."""
    resolved = shutil.which(path)
    if resolved is None:
        return BinaryStatus(available=False)
    try:
        result = subprocess.run(
            [resolved, "-version"],
            capture_output=True,
            text=True,
            timeout=VERSION_TIMEOUT_S,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return BinaryStatus(available=False)
    # e.g. "ffmpeg version 7.1.1 Copyright (c) ..." -> "7.1.1"
    parts = result.stdout.split(maxsplit=3)
    version = parts[2] if len(parts) >= 3 and parts[1] == "version" else None
    return BinaryStatus(available=True, version=version)
