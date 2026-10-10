from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app import api


@asynccontextmanager
async def lifespan(app: FastAPI):
    """"""
    yield


app = FastAPI(
    title="Lyra",
    description="Lyric video generator",
    lifespan=lifespan,
    version="0.1.0",
    debug=True,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_headers=["*"],
    allow_credentials=True,
    allow_methods=["*"],
)
app.include_router(api.router)


@app.get("/", include_in_schema=False)
def index():
    """"""
    return (
        RedirectResponse("/docs")
        if app.debug
        else {"message": "You are not supposed to be here"}
    )
