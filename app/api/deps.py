from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.services.catalog_service import CatalogService
from app.services.game_service import GameService
from app.services.import_service import ImportService


async def get_game_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> GameService:
    return GameService(session)


async def get_catalog_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> CatalogService:
    return CatalogService(session)


async def get_import_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ImportService:
    return ImportService(session)


GameServiceDep = Annotated[GameService, Depends(get_game_service)]
CatalogServiceDep = Annotated[CatalogService, Depends(get_catalog_service)]
ImportServiceDep = Annotated[ImportService, Depends(get_import_service)]
