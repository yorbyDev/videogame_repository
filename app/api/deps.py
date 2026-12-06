from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.services.catalog_service import CatalogService
from app.services.game_service import GameService


async def get_game_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> GameService:
    return GameService(session)


async def get_catalog_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> CatalogService:
    return CatalogService(session)


GameServiceDep = Annotated[GameService, Depends(get_game_service)]
CatalogServiceDep = Annotated[CatalogService, Depends(get_catalog_service)]
