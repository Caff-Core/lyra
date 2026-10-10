from datetime import datetime, timezone

from fastapi import APIRouter


def utcnow() -> datetime:
    """"""
    return datetime.now(timezone.utc)


def create_router(name: str) -> APIRouter:
    """"""
    return APIRouter(prefix=f"/{name}", tags=[name.replace("-", " ").title()])
