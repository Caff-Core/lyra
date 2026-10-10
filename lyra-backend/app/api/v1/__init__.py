from fastapi import APIRouter

from . import example_route

router = APIRouter(prefix="/v1")
router.include_router(example_route.router)
