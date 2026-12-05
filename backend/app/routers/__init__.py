from app.routers.核心 import api  # noqa: F401
from app.routers.力矩闩 import api as 闩api

api.include_router(闩api)
