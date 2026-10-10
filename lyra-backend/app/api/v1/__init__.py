from fastapi import APIRouter

from . import assets, health, renders

router = APIRouter(prefix="/v1")
router.include_router(health.router)
router.include_router(assets.router)
router.include_router(renders.router)
