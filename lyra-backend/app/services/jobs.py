"""In-memory render job manager (ADR 0005).

Jobs run as `python -m app.render <job_dir>` in their own process group,
at most `max_concurrent_renders` at a time, FIFO. State is lost on restart;
leftover job directories are removed on startup.
"""

import asyncio
import json
import logging
import os
import re
import shutil
import signal
import subprocess
import sys
import uuid
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.core.config import BACKEND_ROOT, Settings
from app.models.render import JobStatus, RenderErrorInfo
from app.services.renderer import ERROR_FILE, OUTPUT_FILE, PROGRESS_FILE, SPEC_FILE, RenderSpec

logger = logging.getLogger(__name__)

POLL_INTERVAL_S = 0.2
KILL_GRACE_S = 3.0
_JOB_ID = re.compile(r"^job_[0-9a-f]{32}$")
ACTIVE: set[JobStatus] = {"queued", "processing"}


def is_valid_job_id(job_id: str) -> bool:
    return _JOB_ID.fullmatch(job_id) is not None


@dataclass
class Job:
    id: str
    directory: Path
    download_name: str
    created_at: datetime
    status: JobStatus = "queued"
    progress: int = 0
    error: RenderErrorInfo | None = None
    finished_at: datetime | None = None
    process: subprocess.Popen[bytes] | None = field(default=None, repr=False)

    @property
    def output_path(self) -> Path:
        return self.directory / OUTPUT_FILE


class JobManager:
    def __init__(self, settings: Settings) -> None:
        self.root = settings.data_dir / "renders"
        self.max_concurrent = settings.max_concurrent_renders
        self.jobs: dict[str, Job] = {}
        self._queue: deque[str] = deque()
        self._monitor: asyncio.Task[None] | None = None
        # Jobs from a previous run can't be resumed (state is in memory).
        shutil.rmtree(self.root, ignore_errors=True)
        self.root.mkdir(parents=True, exist_ok=True)

    # ---- Public API ----

    def submit(self, spec_for: Callable[[str], RenderSpec], download_name: str) -> Job:
        job_id = f"job_{uuid.uuid4().hex}"
        directory = self.root / job_id
        directory.mkdir()
        spec = spec_for(job_id)
        (directory / SPEC_FILE).write_text(spec.model_dump_json(), encoding="utf-8")
        job = Job(id=job_id, directory=directory, download_name=download_name, created_at=_now())
        self.jobs[job_id] = job
        self._queue.append(job_id)
        self._ensure_monitor()
        logger.info("Queued render %s", job_id)
        return job

    def get(self, job_id: str) -> Job | None:
        return self.jobs.get(job_id) if is_valid_job_id(job_id) else None

    async def cancel(self, job: Job) -> None:
        """Active jobs become `cancelled`; finished jobs are forgotten. Files are always removed."""
        if job.status in ACTIVE:
            if job.id in self._queue:
                self._queue.remove(job.id)
            await self._kill(job)
            self._finish(job, "cancelled")
            logger.info("Cancelled render %s", job.id)
        else:
            self.jobs.pop(job.id, None)
        shutil.rmtree(job.directory, ignore_errors=True)

    async def shutdown(self) -> None:
        if self._monitor:
            self._monitor.cancel()
        for job in list(self.jobs.values()):
            if job.status in ACTIVE:
                await self.cancel(job)

    def sweep_expired(self, retention: timedelta) -> int:
        now = _now()
        expired = [
            job
            for job in self.jobs.values()
            if job.finished_at is not None and now - job.finished_at > retention
        ]
        for job in expired:
            shutil.rmtree(job.directory, ignore_errors=True)
            del self.jobs[job.id]
        return len(expired)

    # ---- Monitor loop ----

    def _ensure_monitor(self) -> None:
        if self._monitor is None or self._monitor.done():
            self._monitor = asyncio.get_running_loop().create_task(self._run_monitor())

    async def _run_monitor(self) -> None:
        while True:
            running = [job for job in self.jobs.values() if job.status == "processing"]
            while self._queue and len(running) < self.max_concurrent:
                job = self.jobs[self._queue.popleft()]
                self._start(job)
                running.append(job)
            for job in running:
                self._poll(job)
            if not self._queue and not any(j.status == "processing" for j in self.jobs.values()):
                return
            await asyncio.sleep(POLL_INTERVAL_S)

    def _start(self, job: Job) -> None:
        log = (job.directory / "worker.log").open("wb")
        try:
            job.process = subprocess.Popen(
                [sys.executable, "-m", "app.render", str(job.directory)],
                cwd=BACKEND_ROOT,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,  # own process group: kill worker + ffmpeg together
            )
        except OSError:
            logger.exception("Could not start render worker for %s", job.id)
            self._fail(job, RenderErrorInfo(code="internal_error", message="The render could not be started."))
            return
        finally:
            log.close()
        job.status = "processing"
        logger.info("Started render %s (pid %s)", job.id, job.process.pid)

    def _poll(self, job: Job) -> None:
        assert job.process is not None
        job.progress = min(99, self._read_progress(job))
        code = job.process.poll()
        if code is None:
            return
        if code == 0 and job.output_path.is_file():
            job.progress = 100
            self._finish(job, "completed")
            logger.info("Completed render %s", job.id)
        else:
            self._fail(job, self._read_error(job))

    def _read_progress(self, job: Job) -> int:
        try:
            data = json.loads((job.directory / PROGRESS_FILE).read_text(encoding="utf-8"))
            return int(100 * data["framesWritten"] / max(1, data["totalFrames"]))
        except (OSError, ValueError, KeyError, TypeError):
            return job.progress

    def _read_error(self, job: Job) -> RenderErrorInfo:
        try:
            data = json.loads((job.directory / ERROR_FILE).read_text(encoding="utf-8"))
            return RenderErrorInfo(code=str(data["code"]), message=str(data["message"]))
        except (OSError, ValueError, KeyError, TypeError):
            return RenderErrorInfo(code="internal_error", message="The render failed unexpectedly.")

    def _fail(self, job: Job, error: RenderErrorInfo) -> None:
        job.error = error
        self._finish(job, "failed")
        logger.warning("Render %s failed: %s", job.id, error.code)

    def _finish(self, job: Job, status: JobStatus) -> None:
        job.status = status
        job.finished_at = _now()
        job.process = None

    async def _kill(self, job: Job) -> None:
        process = job.process
        if process is None or process.poll() is not None:
            return
        _signal_group(process.pid, signal.SIGTERM)
        for _ in range(int(KILL_GRACE_S / POLL_INTERVAL_S)):
            if process.poll() is not None:
                return
            await asyncio.sleep(POLL_INTERVAL_S)
        _signal_group(process.pid, signal.SIGKILL)
        await asyncio.to_thread(process.wait)


def _signal_group(pid: int, sig: signal.Signals) -> None:
    try:
        os.killpg(pid, sig)
    except ProcessLookupError:
        pass


def _now() -> datetime:
    return datetime.now(timezone.utc)
