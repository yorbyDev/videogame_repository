from fastapi import APIRouter

from app.api.v1.endpoints import catalogs, games

api_router = APIRouter()

api_router.include_router(games.router)
api_router.include_router(catalogs.router)
