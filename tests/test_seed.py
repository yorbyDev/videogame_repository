from app.db.seed import GENRES, NUANCES, PLATFORMS, STORE_FORMATS, seed_catalogs
from app.models.catalogs import Genre, Nuance, Platform, StoreFormat
from app.repositories.catalog_repository import CatalogRepository
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def test_seed_is_idempotent(session: AsyncSession) -> None:
    await seed_catalogs(session)
    await seed_catalogs(session)
    await session.commit()

    platforms = (await session.scalars(select(Platform))).all()
    genres = (await session.scalars(select(Genre))).all()
    stores = (await session.scalars(select(StoreFormat))).all()
    nuances = (await session.scalars(select(Nuance))).all()

    assert len(platforms) == len(PLATFORMS)
    assert len(genres) == len(GENRES)
    assert len(stores) == len(STORE_FORMATS)
    assert len(nuances) == len(NUANCES)


async def test_seed_persists_exact_names(session: AsyncSession) -> None:
    await seed_catalogs(session)
    await session.commit()

    names = set((await session.scalars(select(Platform.name))).all())
    assert names == set(PLATFORMS)


async def test_get_or_create_extends_catalog(session: AsyncSession) -> None:
    repo = CatalogRepository(session)

    platform, created = await repo.get_or_create(Platform, "PlayStation 5")
    assert created is True
    assert platform.slug == "playstation-5"

    same_platform, created_again = await repo.get_or_create(Platform, "PlayStation 5")
    assert created_again is False
    assert same_platform.id == platform.id
