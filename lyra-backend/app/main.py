import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager
from datetime import timedelta

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app import __version__, api
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.services.jobs import JobManager
from app.services.storage import AssetStore

logger = logging.getLogger(__name__)
settings = get_settings()

SWEEP_INTERVAL_S = 3600


async def sweep_periodically(app: FastAPI, store: AssetStore, retention: timedelta) -> None:
    """Delete expired assets and renders now, then every SWEEP_INTERVAL_S (ADR 0008)."""
    while True:
        try:
            await asyncio.to_thread(store.sweep_expired, retention)
            manager: JobManager | None = getattr(app.state, "job_manager", None)
            if manager is not None:
                manager.sweep_expired(retention)
        except Exception:
            logger.exception("Retention sweep failed")
        await asyncio.sleep(SWEEP_INTERVAL_S)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run the retention sweep; stop renders on shutdown."""
    store = AssetStore(settings.data_dir / "assets")
    sweeper = asyncio.create_task(
        sweep_periodically(app, store, timedelta(hours=settings.retention_hours))
    )
    yield
    sweeper.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await sweeper
    # Kill any running render (worker + ffmpeg) so nothing outlives the API.
    manager: JobManager | None = getattr(app.state, "job_manager", None)
    if manager is not None:
        await manager.shutdown()
        del app.state.job_manager


app = FastAPI(
    title="Lyra",
    description="Lyric video generator",
    lifespan=lifespan,
    version=__version__,
    debug=settings.debug,
)
# TODO(deploy): restrict origins and drop credentials; see docs/known-issues.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_headers=["*"],
    allow_credentials=True,
    allow_methods=["*"],
)
register_error_handlers(app)
app.include_router(api.router)


@app.get("/", include_in_schema=False)
def index():
    """"""
    return (
        RedirectResponse("/docs")
        if app.debug
        else {"message": "You are not supposed to be here"}
    )
