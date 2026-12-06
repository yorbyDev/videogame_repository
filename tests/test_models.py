from decimal import Decimal

import pytest
from app.db.seed import seed_catalogs
from app.models import (
    ExternalSource,
    Game,
    GameExternalMetadata,
    Genre,
    InterestStatus,
    Nuance,
    Platform,
    StoreFormat,
)
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession


async def _create_game(
    session: AsyncSession,
    *,
    title: str = "Test Game",
    size_gb: Decimal = Decimal("10.50"),
) -> Game:
    platform = await session.scalar(select(Platform).where(Platform.slug == "pc"))
    genre = await session.scalar(select(Genre).where(Genre.slug == "shooter"))
    store = await session.scalar(select(StoreFormat).where(StoreFormat.slug == "steam"))
    nuance = await session.scalar(select(Nuance).where(Nuance.slug == "nunca-jugado"))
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
        interest_status=InterestStatus.PENDIENTE,
        size_gb=size_gb,
    )
    session.add(game)
    return game


async def test_game_persists_spanish_enum_value(session: AsyncSession) -> None:
    await seed_catalogs(session)
    game = await _create_game(session)
    await session.commit()

    stored = await session.scalar(
        text("SELECT interest_status FROM games WHERE id = :game_id"),
        {"game_id": game.id},
    )
    assert stored == "Pendiente"


async def test_game_defaults(session: AsyncSession) -> None:
    await seed_catalogs(session)
    game = await _create_game(session)
    await session.commit()
    await session.refresh(game)

    assert game.is_installed is False
    assert game.size_gb == Decimal("10.50")


async def test_unique_title_platform_store(session: AsyncSession) -> None:
    await seed_catalogs(session)
    await _create_game(session, title="Duplicado")
    await session.commit()

    await _create_game(session, title="Duplicado")
    with pytest.raises(IntegrityError):
        await session.commit()
    await session.rollback()


async def test_size_gb_must_be_non_negative(session: AsyncSession) -> None:
    await seed_catalogs(session)
    await _create_game(session, size_gb=Decimal("-1"))
    with pytest.raises(IntegrityError):
        await session.commit()
    await session.rollback()


async def test_external_metadata_cascade(session: AsyncSession) -> None:
    await seed_catalogs(session)
    game = await _create_game(session)
    await session.flush()

    metadata = GameExternalMetadata(
        game_id=game.id,
        source=ExternalSource.RAWG,
        external_id="rawg-1",
    )
    session.add(metadata)
    await session.commit()

    await session.delete(game)
    await session.commit()

    remaining = (await session.scalars(select(GameExternalMetadata))).all()
    assert remaining == []
