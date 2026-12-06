from decimal import Decimal

import pytest
from app.models import Game, Genre, InterestStatus, Nuance, Platform, StoreFormat
from app.services.errors import InvalidWorkbookError
from app.services.import_service import ImportService
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from tests.factories import create_game
from tests.xlsx_factory import build_xlsx, valid_row


async def _game_count(session: AsyncSession) -> int:
    return int(await session.scalar(select(func.count()).select_from(Game)) or 0)


async def test_import_creates_game(seeded_session: AsyncSession) -> None:
    report = await ImportService(seeded_session).import_excel(build_xlsx([valid_row()]))

    assert report.sheet == "Tabla_Videojuegos"
    assert report.dry_run is False
    assert report.applied is True
    assert report.rows_read == 1
    assert report.created == 1
    assert report.updated == 0
    assert report.skipped == 0
    assert report.catalogs_created == 0
    assert report.errors == []
    assert report.warnings == []

    game = await seeded_session.scalar(select(Game).where(Game.title == "Hades"))
    assert game is not None
    assert game.platform.slug == "pc"
    assert game.genre.slug == "shooter"
    assert game.store_format.slug == "steam"
    assert game.nuance.slug == "nunca-jugado"
    assert game.interest_status == InterestStatus.PENDIENTE
    assert game.is_installed is False
    assert game.size_gb == Decimal("10.50")


async def test_import_is_idempotent(seeded_session: AsyncSession) -> None:
    service = ImportService(seeded_session)
    data = build_xlsx([valid_row()])

    first = await service.import_excel(data)
    second = await service.import_excel(data)

    assert first.created == 1
    assert second.created == 0
    assert second.updated == 1
    assert await _game_count(seeded_session) == 1


async def test_import_updates_existing_game(seeded_session: AsyncSession) -> None:
    await create_game(
        seeded_session,
        title="Hades",
        genre_slug="shooter",
        nuance_slug="nunca-jugado",
        interest_status=InterestStatus.PENDIENTE,
        is_installed=False,
        size_gb=Decimal("10.50"),
    )
    data = build_xlsx(
        [
            valid_row(
                genre="JRPG",
                interest_status="Completado",
                installation="Instalado",
                size_gb=20.5,
                nuance="Archivado",
            )
        ]
    )

    report = await ImportService(seeded_session).import_excel(data)

    assert report.created == 0
    assert report.updated == 1
    game = await seeded_session.scalar(select(Game).where(Game.title == "Hades"))
    assert game is not None
    assert game.genre.slug == "jrpg"
    assert game.nuance.slug == "archivado"
    assert game.interest_status == InterestStatus.COMPLETADO
    assert game.is_installed is True
    assert game.size_gb == Decimal("20.50")


async def test_import_dry_run_does_not_write(seeded_session: AsyncSession) -> None:
    report = await ImportService(seeded_session).import_excel(
        build_xlsx([valid_row()]), dry_run=True
    )

    assert report.dry_run is True
    assert report.applied is False
    assert report.created == 1
    assert report.updated == 0
    assert await _game_count(seeded_session) == 0


async def test_import_maps_arcade_casual_nuance(seeded_session: AsyncSession) -> None:
    report = await ImportService(seeded_session).import_excel(
        build_xlsx([valid_row(nuance="Arcade / Casual")])
    )

    assert report.created == 1
    assert len(report.warnings) == 1
    warning = report.warnings[0]
    assert warning.row == 2
    assert warning.field == "Matiz de Juego"
    assert "No aplica" in warning.message

    game = await seeded_session.scalar(select(Game).where(Game.title == "Hades"))
    assert game is not None
    assert game.nuance.slug == "no-aplica"


async def test_import_creates_missing_catalogs(seeded_session: AsyncSession) -> None:
    data = build_xlsx(
        [
            valid_row(
                platform="Nueva Plataforma",
                genre="Nuevo Género",
                store_format="Nueva Tienda",
                nuance="Nuevo Matiz",
            )
        ]
    )

    report = await ImportService(seeded_session).import_excel(data)

    assert report.created == 1
    assert report.catalogs_created == 4
    assert (
        await seeded_session.scalar(select(Platform).where(Platform.slug == "nueva-plataforma"))
        is not None
    )
    assert (
        await seeded_session.scalar(select(Genre).where(Genre.slug == "nuevo-genero")) is not None
    )
    assert (
        await seeded_session.scalar(select(StoreFormat).where(StoreFormat.slug == "nueva-tienda"))
        is not None
    )
    assert (
        await seeded_session.scalar(select(Nuance).where(Nuance.slug == "nuevo-matiz")) is not None
    )


async def test_import_validation_errors_are_all_or_nothing(
    seeded_session: AsyncSession,
) -> None:
    rows = [
        valid_row(platform="Nueva Plataforma"),
        valid_row(title="Bad", interest_status="Invalido"),
    ]

    report = await ImportService(seeded_session).import_excel(build_xlsx(rows))

    assert report.applied is False
    assert report.created == 0
    assert report.updated == 0
    assert report.catalogs_created == 0
    assert len(report.errors) == 1
    assert report.errors[0].row == 3
    assert report.errors[0].field == "Estado de Juego"
    assert await _game_count(seeded_session) == 0
    assert (
        await seeded_session.scalar(select(Platform).where(Platform.slug == "nueva-plataforma"))
        is None
    )


async def test_import_duplicate_rows_in_file(seeded_session: AsyncSession) -> None:
    report = await ImportService(seeded_session).import_excel(
        build_xlsx([valid_row(), valid_row()])
    )

    assert report.applied is False
    assert report.created == 0
    assert report.updated == 0
    assert report.skipped == 1
    assert len(report.errors) == 1
    assert report.errors[0].row == 3
    assert "duplicada" in report.errors[0].message
    assert await _game_count(seeded_session) == 0


async def test_import_rejects_invalid_size(seeded_session: AsyncSession) -> None:
    report = await ImportService(seeded_session).import_excel(build_xlsx([valid_row(size_gb=-1)]))

    assert report.applied is False
    assert len(report.errors) == 1
    assert report.errors[0].field == "Espacio (GB)"
    assert "negativo" in report.errors[0].message
    assert await _game_count(seeded_session) == 0


async def test_import_rejects_invalid_installation(seeded_session: AsyncSession) -> None:
    report = await ImportService(seeded_session).import_excel(
        build_xlsx([valid_row(installation="Quizás")])
    )

    assert report.applied is False
    assert len(report.errors) == 1
    assert report.errors[0].field == "Instalación"
    assert await _game_count(seeded_session) == 0


async def test_import_accepts_comma_decimal(seeded_session: AsyncSession) -> None:
    report = await ImportService(seeded_session).import_excel(
        build_xlsx([valid_row(size_gb="10,5")])
    )

    assert report.created == 1
    game = await seeded_session.scalar(select(Game).where(Game.title == "Hades"))
    assert game is not None
    assert game.size_gb == Decimal("10.50")


async def test_import_rejects_invalid_catalog_name(seeded_session: AsyncSession) -> None:
    report = await ImportService(seeded_session).import_excel(
        build_xlsx([valid_row(platform="!!!")])
    )

    assert report.applied is False
    assert len(report.errors) == 1
    assert report.errors[0].field == "Plataforma"
    assert await _game_count(seeded_session) == 0


async def test_import_rejects_missing_sheet(seeded_session: AsyncSession) -> None:
    data = build_xlsx([valid_row()], sheet_name="Otra")

    with pytest.raises(InvalidWorkbookError):
        await ImportService(seeded_session).import_excel(data)


async def test_import_uses_requested_sheet(seeded_session: AsyncSession) -> None:
    data = build_xlsx([valid_row()], sheet_name="Otra")

    report = await ImportService(seeded_session).import_excel(data, sheet_name="Otra")

    assert report.sheet == "Otra"
    assert report.created == 1
