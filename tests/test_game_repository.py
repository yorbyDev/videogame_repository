from decimal import Decimal

from app.models import InterestStatus
from app.repositories.game_repository import GameRepository
from sqlalchemy.ext.asyncio import AsyncSession
from tests.factories import create_game


async def test_get_by_id_loads_catalogs(seeded_session: AsyncSession) -> None:
    game = await create_game(seeded_session, title="Hades")
    await seeded_session.commit()

    repo = GameRepository(seeded_session)
    loaded = await repo.get_by_id(game.id)

    assert loaded is not None
    assert loaded.platform.slug == "pc"
    assert loaded.genre.slug == "shooter"
    assert loaded.store_format.slug == "steam"
    assert loaded.nuance.slug == "nunca-jugado"


async def test_list_filters(seeded_session: AsyncSession) -> None:
    await create_game(seeded_session, title="Alpha", size_gb=Decimal("1.00"))
    await create_game(
        seeded_session,
        title="Beta",
        platform_slug="nintendo-switch",
        genre_slug="jrpg",
        store_slug="eshop",
        nuance_slug="archivado",
        interest_status=InterestStatus.COMPLETADO,
        is_installed=True,
        size_gb=Decimal("5.00"),
    )
    await create_game(seeded_session, title="Gamma", size_gb=Decimal("10.00"))
    await seeded_session.commit()

    repo = GameRepository(seeded_session)

    items, total = await repo.list(q="a")
    assert total == 3
    assert {game.title for game in items} == {"Alpha", "Beta", "Gamma"}

    items, total = await repo.list(is_installed=True)
    assert total == 1
    assert items[0].title == "Beta"

    items, total = await repo.list(min_size_gb=Decimal("5"), max_size_gb=Decimal("10"))
    assert total == 2
    assert {game.title for game in items} == {"Beta", "Gamma"}

    items, total = await repo.list(interest_status=InterestStatus.COMPLETADO)
    assert total == 1
    assert items[0].title == "Beta"


async def test_list_pagination_and_sort(seeded_session: AsyncSession) -> None:
    await create_game(seeded_session, title="C", size_gb=Decimal("3"))
    await create_game(seeded_session, title="A", size_gb=Decimal("1"))
    await create_game(seeded_session, title="B", size_gb=Decimal("2"))
    await seeded_session.commit()

    repo = GameRepository(seeded_session)

    items, total = await repo.list(page=1, page_size=2, sort_by="title", sort_order="asc")
    assert total == 3
    assert [game.title for game in items] == ["A", "B"]

    items, _ = await repo.list(page=2, page_size=2, sort_by="title", sort_order="asc")
    assert [game.title for game in items] == ["C"]

    items, _ = await repo.list(sort_by="size_gb", sort_order="desc")
    assert [game.title for game in items] == ["C", "B", "A"]


async def test_get_by_natural_key_excludes_current(seeded_session: AsyncSession) -> None:
    game = await create_game(seeded_session, title="Solo")
    await seeded_session.commit()

    repo = GameRepository(seeded_session)
    found = await repo.get_by_natural_key("Solo", game.platform_id, game.store_format_id)
    assert found is not None
    excluded = await repo.get_by_natural_key(
        "Solo", game.platform_id, game.store_format_id, exclude_id=game.id
    )
    assert excluded is None


async def test_update_and_delete(seeded_session: AsyncSession) -> None:
    game = await create_game(seeded_session, title="Old")
    await seeded_session.commit()

    repo = GameRepository(seeded_session)
    updated = await repo.update(game, {"title": "New"})
    await seeded_session.commit()
    assert updated.title == "New"

    await repo.delete(updated)
    await seeded_session.commit()
    assert await repo.get_by_id(game.id) is None
