"""This file is to show how to use the factory router function. It's not mearnt to be used anywhere"""

from app.utils.helpers import create_router

router = create_router("example-route")


@router.post("/")
async def example_post_router() -> dict[str, str]:
    """"""
    return {"hello": "world"}
