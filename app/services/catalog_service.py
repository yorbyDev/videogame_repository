from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.catalogs import Genre, Nuance, Platform, StoreFormat
from app.repositories.catalog_repository import CatalogRepository


@dataclass(frozen=True)
class Catalogs:
    platforms: list[Platform]
    genres: list[Genre]
    store_formats: list[StoreFormat]
    nuances: list[Nuance]


class CatalogService:
    def __init__(self, session: AsyncSession) -> None:
        self._catalogs = CatalogRepository(session)

    async def get_active(self) -> Catalogs:
        return Catalogs(
            platforms=await self._catalogs.list_active(Platform),
            genres=await self._catalogs.list_active(Genre),
            store_formats=await self._catalogs.list_active(StoreFormat),
            nuances=await self._catalogs.list_active(Nuance),
        )
