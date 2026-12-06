from decimal import Decimal

from app.models import (
    Game,
    Genre,
    InterestStatus,
    Nuance,
    Platform,
    StoreFormat,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def create_game(
    session: AsyncSession,
    *,
    title: str = "Test Game",
    platform_slug: str = "pc",
    genre_slug: str = "shooter",
    store_slug: str = "steam",
    nuance_slug: str = "nunca-jugado",
    interest_status: InterestStatus = InterestStatus.PENDIENTE,
    is_installed: bool = False,
    size_gb: Decimal = Decimal("10.50"),
) -> Game:
    platform = await session.scalar(select(Platform).where(Platform.slug == platform_slug))
    genre = await session.scalar(select(Genre).where(Genre.slug == genre_slug))
    store = await session.scalar(select(StoreFormat).where(StoreFormat.slug == store_slug))
    nuance = await session.scalar(select(Nuance).where(Nuance.slug == nuance_slug))
    assert platform is not None
    assert genre is not None
    assert store is not None
    assert nuance is not None

    game = Game(
        title=title,
        platform_id=platform.id,
        genre_id=genre.id,
        store_format_id=store.id,
        nuance_id=nuance.id,
        interest_status=interest_status,
        is_installed=is_installed,
        size_gb=size_gb,
    )
    session.add(game)
    await session.flush()
    return game
