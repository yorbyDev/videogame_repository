import asyncio

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import SessionFactory
from app.models.catalogs import Genre, Nuance, Platform, StoreFormat
from app.repositories.catalog_repository import CatalogRepository

PLATFORMS = ["PC", "Nintendo Switch", "Nintendo Switch 2"]
GENRES = [
    "Acción / Aventura",
    "Shooter",
    "JRPG",
    "Aventura Gráfica / Novela Visual",
    "Plataformas",
    "Survival Horror",
    "WRPG",
    "Metroidvania",
    "Deportes / Carreras",
    "Arcade / Casual",
    "Hack and Slash",
    "Puzles",
    "Lucha",
    "Roguelike",
    "Estrategia",
]
STORE_FORMATS = ["Epic Games", "eShop", "Steam", "GOG", "Físico"]
NUANCES = [
    "Nunca jugado",
    "Archivado",
    "No aplica",
    "Jugado poco",
    "Priorizar otra versión",
    "Jugado mucho",
    "Buscando el 100%",
    "Nueva Partida +",
]


async def seed_catalogs(session: AsyncSession) -> None:
    repo = CatalogRepository(session)
    for name in PLATFORMS:
        await repo.get_or_create(Platform, name)
    for name in GENRES:
        await repo.get_or_create(Genre, name)
    for name in STORE_FORMATS:
        await repo.get_or_create(StoreFormat, name)
    for name in NUANCES:
        await repo.get_or_create(Nuance, name)


async def main() -> None:
    async with SessionFactory() as session:
        await seed_catalogs(session)
        await session.commit()


if __name__ == "__main__":
    asyncio.run(main())
