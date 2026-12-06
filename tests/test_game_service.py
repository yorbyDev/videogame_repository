import uuid
from decimal import Decimal

import pytest
from app.models import Genre, Nuance, Platform, StoreFormat
from app.schemas.game import GameCreate, GameUpdate
from app.services.errors import ConflictError, InvalidReferenceError, NotFoundError
from app.services.game_service import GameService
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def _catalog_ids(session: AsyncSession) -> dict[str, int]:
    platform = await session.scalar(select(Platform).where(Platform.slug == "pc"))
    genre = await session.scalar(select(Genre).where(Genre.slug == "shooter"))
    store = await session.scalar(select(StoreFormat).where(StoreFormat.slug == "steam"))
    nuance = await session.scalar(select(Nuance).where(Nuance.slug == "nunca-jugado"))
    assert platform is not None
    assert genre is not None
    assert store is not None
    assert nuance is not None
    return {
        "platform_id": platform.id,
        "genre_id": genre.id,
        "store_format_id": store.id,
        "nuance_id": nuance.id,
    }


def _payload(ids: dict[str, int], **overrides: object) -> GameCreate:
    data: dict[str, object] = {
        "title": "Hades",
        **ids,
        "interest_status": "Pendiente",
        "is_installed": False,
        "size_gb": Decimal("10.50"),
    }
    data.update(overrides)
    return GameCreate(**data)


async def test_create_game(seeded_session: AsyncSession) -> None:
    ids = await _catalog_ids(seeded_session)
    service = GameService(seeded_session)

    game = await service.create(_payload(ids))

    assert game.title == "Hades"
    assert game.platform.slug == "pc"
    assert game.size_gb == Decimal("10.50")


async def test_create_duplicate_raises_conflict(seeded_session: AsyncSession) -> None:
    ids = await _catalog_ids(seeded_session)
    service = GameService(seeded_session)
    await service.create(_payload(ids))

    with pytest.raises(ConflictError):
        await service.create(_payload(ids))


async def test_create_invalid_catalog_raises_invalid_reference(
    seeded_session: AsyncSession,
) -> None:
    ids = await _catalog_ids(seeded_session)
    service = GameService(seeded_session)

    with pytest.raises(InvalidReferenceError):
        await service.create(_payload(ids, platform_id=9999))


async def test_get_missing_raises_not_found(seeded_session: AsyncSession) -> None:
    service = GameService(seeded_session)

    with pytest.raises(NotFoundError):
        await service.get(uuid.uuid4())


async def test_update_partial(seeded_session: AsyncSession) -> None:
    ids = await _catalog_ids(seeded_session)
    service = GameService(seeded_session)
    game = await service.create(_payload(ids))

    updated = await service.update(game.id, GameUpdate(title="New title"))

    assert updated.title == "New title"
    assert updated.platform.slug == "pc"
    assert updated.size_gb == Decimal("10.50")


async def test_update_duplicate_raises_conflict(seeded_session: AsyncSession) -> None:
    ids = await _catalog_ids(seeded_session)
    service = GameService(seeded_session)
    await service.create(_payload(ids, title="One"))
    second = await service.create(_payload(ids, title="Two"))

    with pytest.raises(ConflictError):
        await service.update(second.id, GameUpdate(title="One"))


async def test_update_empty_returns_same(seeded_session: AsyncSession) -> None:
    ids = await _catalog_ids(seeded_session)
    service = GameService(seeded_session)
    game = await service.create(_payload(ids))

    updated = await service.update(game.id, GameUpdate())

    assert updated.id == game.id


async def test_delete_removes_game(seeded_session: AsyncSession) -> None:
    ids = await _catalog_ids(seeded_session)
    service = GameService(seeded_session)
    game = await service.create(_payload(ids))

    await service.delete(game.id)

    with pytest.raises(NotFoundError):
        await service.get(game.id)
