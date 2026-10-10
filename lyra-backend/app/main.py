from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app import __version__, api
from app.core.config import get_settings
from app.core.errors import register_error_handlers

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """"""
    yield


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
