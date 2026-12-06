from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import TypeVar

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.catalogs import CatalogMixin, Genre, Nuance, Platform, StoreFormat
from app.models.enums import InterestStatus
from app.models.game import Game
from app.repositories.catalog_repository import CatalogRepository, slugify
from app.repositories.game_repository import GameRepository
from app.schemas.imports import ImportIssue, ImportReport
from app.services.errors import ConflictError
from app.services.excel_parser import (
    COLUMN_GENRE,
    COLUMN_INSTALLATION,
    COLUMN_INTEREST_STATUS,
    COLUMN_NUANCE,
    COLUMN_PLATFORM,
    COLUMN_SIZE_GB,
    COLUMN_STORE_FORMAT,
    COLUMN_TITLE,
    RawGameRow,
    parse_excel,
)

MAX_TITLE_LENGTH = 255
MAX_CATALOG_NAME_LENGTH = 100
MAX_SIZE_GB = Decimal("999999.99")
SIZE_QUANTUM = Decimal("0.01")
DEFAULT_NUANCE = "No aplica"
ANOMALOUS_NUANCE = "arcade / casual"
TRUE_INSTALLATION = frozenset({"instalado", "sí", "si", "true", "1"})
FALSE_INSTALLATION = frozenset({"no instalado", "no", "false", "0"})

CatalogT = TypeVar("CatalogT", bound=CatalogMixin)


class RowValidationError(Exception):
    def __init__(self, field: str, message: str) -> None:
        self.field = field
        self.message = message
        super().__init__(message)


@dataclass(frozen=True)
class GameImportRow:
    row_number: int
    title: str
    platform: str
    genre: str
    store_format: str
    nuance: str
    interest_status: InterestStatus
    is_installed: bool
    size_gb: Decimal
    warning: ImportIssue | None = None


@dataclass(frozen=True)
class CatalogResolution:
    platforms: dict[str, Platform | None]
    genres: dict[str, Genre | None]
    store_formats: dict[str, StoreFormat | None]
    nuances: dict[str, Nuance | None]
    created: int


def _normalize_token(value: str) -> str:
    return " ".join(value.split()).casefold()


STATUS_BY_NORMALIZED: dict[str, InterestStatus] = {
    _normalize_token(status.value): status for status in InterestStatus
}


class ImportService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._games = GameRepository(session)
        self._catalogs = CatalogRepository(session)

    async def import_excel(
        self,
        data: bytes,
        *,
        sheet_name: str | None = None,
        dry_run: bool = False,
    ) -> ImportReport:
        workbook = parse_excel(data, sheet_name=sheet_name)
        rows, errors, warnings, skipped = _parse_rows(workbook.rows)

        if errors:
            return ImportReport(
                sheet=workbook.sheet_name,
                dry_run=dry_run,
                applied=False,
                rows_read=len(workbook.rows),
                created=0,
                updated=0,
                skipped=skipped,
                catalogs_created=0,
                errors=errors,
                warnings=warnings,
            )

        try:
            resolution = await self._resolve_catalogs(rows, dry_run=dry_run)
            created, updated = await self._upsert_games(rows, resolution, dry_run=dry_run)
            if not dry_run:
                await self._session.commit()
        except IntegrityError as exc:
            await self._session.rollback()
            raise ConflictError("La importación viola una restricción de unicidad") from exc

        if dry_run:
            await self._session.rollback()
            applied = False
        else:
            applied = True

        return ImportReport(
            sheet=workbook.sheet_name,
            dry_run=dry_run,
            applied=applied,
            rows_read=len(workbook.rows),
            created=created,
            updated=updated,
            skipped=skipped,
            catalogs_created=resolution.created,
            errors=errors,
            warnings=warnings,
        )

    async def _resolve_catalogs(
        self,
        rows: list[GameImportRow],
        *,
        dry_run: bool,
    ) -> CatalogResolution:
        created_slugs: set[tuple[str, str]] = set()
        platforms, platforms_created = await self._resolve_catalog_type(
            Platform,
            {row.platform for row in rows},
            kind="platform",
            dry_run=dry_run,
            created_slugs=created_slugs,
        )
        genres, genres_created = await self._resolve_catalog_type(
            Genre,
            {row.genre for row in rows},
            kind="genre",
            dry_run=dry_run,
            created_slugs=created_slugs,
        )
        store_formats, stores_created = await self._resolve_catalog_type(
            StoreFormat,
            {row.store_format for row in rows},
            kind="store_format",
            dry_run=dry_run,
            created_slugs=created_slugs,
        )
        nuances, nuances_created = await self._resolve_catalog_type(
            Nuance,
            {row.nuance for row in rows},
            kind="nuance",
            dry_run=dry_run,
            created_slugs=created_slugs,
        )
        return CatalogResolution(
            platforms=platforms,
            genres=genres,
            store_formats=store_formats,
            nuances=nuances,
            created=(platforms_created + genres_created + stores_created + nuances_created),
        )

    async def _resolve_catalog_type(
        self,
        model: type[CatalogT],
        names: set[str],
        *,
        kind: str,
        dry_run: bool,
        created_slugs: set[tuple[str, str]],
    ) -> tuple[dict[str, CatalogT | None], int]:
        resolved: dict[str, CatalogT | None] = {}
        created = 0
        for name in names:
            if dry_run:
                item = await self._catalogs.get_by_slug(model, slugify(name))
                resolved[name] = item
                if item is None:
                    created += _mark_created(created_slugs, kind, name)
                continue

            item, was_created = await self._catalogs.get_or_create(model, name)
            resolved[name] = item
            if was_created:
                created += 1
        return resolved, created

    async def _upsert_games(
        self,
        rows: list[GameImportRow],
        resolution: CatalogResolution,
        *,
        dry_run: bool,
    ) -> tuple[int, int]:
        created = 0
        updated = 0
        for row in rows:
            platform = resolution.platforms[row.platform]
            genre = resolution.genres[row.genre]
            store_format = resolution.store_formats[row.store_format]
            nuance = resolution.nuances[row.nuance]

            existing: Game | None = None
            if platform is not None and store_format is not None:
                existing = await self._games.get_by_natural_key(
                    row.title, platform.id, store_format.id
                )

            if existing is not None:
                updated += 1
                if dry_run:
                    continue
                if genre is None or nuance is None:
                    raise RuntimeError("Catálogo no resuelto durante la importación")
                await self._games.update(
                    existing,
                    {
                        "genre_id": genre.id,
                        "nuance_id": nuance.id,
                        "interest_status": row.interest_status,
                        "is_installed": row.is_installed,
                        "size_gb": row.size_gb,
                    },
                )
                continue

            created += 1
            if dry_run:
                continue
            if platform is None or genre is None or store_format is None or nuance is None:
                raise RuntimeError("Catálogo no resuelto durante la importación")
            game = Game(
                title=row.title,
                platform_id=platform.id,
                genre_id=genre.id,
                store_format_id=store_format.id,
                nuance_id=nuance.id,
                interest_status=row.interest_status,
                is_installed=row.is_installed,
                size_gb=row.size_gb,
            )
            await self._games.add(game)
        return created, updated


def _parse_rows(
    raw_rows: list[RawGameRow],
) -> tuple[list[GameImportRow], list[ImportIssue], list[ImportIssue], int]:
    rows: list[GameImportRow] = []
    errors: list[ImportIssue] = []
    warnings: list[ImportIssue] = []
    seen: set[tuple[str, str, str]] = set()
    skipped = 0

    for raw in raw_rows:
        try:
            row = _parse_row(raw)
        except RowValidationError as exc:
            errors.append(ImportIssue(row=raw.row_number, field=exc.field, message=exc.message))
            continue

        key = (row.title, row.platform, row.store_format)
        if key in seen:
            skipped += 1
            errors.append(
                ImportIssue(
                    row=row.row_number,
                    field=COLUMN_TITLE,
                    message=("Fila duplicada por (título, plataforma, tienda) dentro del archivo"),
                )
            )
            continue

        seen.add(key)
        rows.append(row)
        if row.warning is not None:
            warnings.append(row.warning)

    return rows, errors, warnings, skipped


def _parse_row(raw: RawGameRow) -> GameImportRow:
    title = _text(raw.title, COLUMN_TITLE, max_length=MAX_TITLE_LENGTH)
    platform = _catalog_name(raw.platform, COLUMN_PLATFORM)
    genre = _catalog_name(raw.genre, COLUMN_GENRE)
    store_format = _catalog_name(raw.store_format, COLUMN_STORE_FORMAT)
    nuance = _catalog_name(raw.nuance, COLUMN_NUANCE)

    warning: ImportIssue | None = None
    if _normalize_token(nuance) == ANOMALOUS_NUANCE:
        warning = ImportIssue(
            row=raw.row_number,
            field=COLUMN_NUANCE,
            message=(
                f"El valor {nuance!r} no es un matiz válido; se importa como {DEFAULT_NUANCE!r}"
            ),
        )
        nuance = DEFAULT_NUANCE

    return GameImportRow(
        row_number=raw.row_number,
        title=title,
        platform=platform,
        genre=genre,
        store_format=store_format,
        nuance=nuance,
        interest_status=_parse_interest_status(raw.interest_status),
        is_installed=_parse_installation(raw.installation),
        size_gb=_parse_size_gb(raw.size_gb),
        warning=warning,
    )


def _text(value: object, field: str, *, max_length: int) -> str:
    if value is None:
        raise RowValidationError(field, f"{field} no puede estar vacío")
    clean = str(value).strip()
    if not clean:
        raise RowValidationError(field, f"{field} no puede estar vacío")
    if len(clean) > max_length:
        raise RowValidationError(field, f"{field} supera {max_length} caracteres")
    return clean


def _catalog_name(value: object, field: str) -> str:
    name = _text(value, field, max_length=MAX_CATALOG_NAME_LENGTH)
    try:
        slugify(name)
    except ValueError as exc:
        raise RowValidationError(field, f"{field} no es válido: {name!r}") from exc
    return name


def _parse_interest_status(value: object) -> InterestStatus:
    text = _text(value, COLUMN_INTEREST_STATUS, max_length=50)
    status = STATUS_BY_NORMALIZED.get(_normalize_token(text))
    if status is None:
        allowed = ", ".join(member.value for member in InterestStatus)
        raise RowValidationError(
            COLUMN_INTEREST_STATUS,
            f"Estado no válido: {text!r}. Valores permitidos: {allowed}",
        )
    return status


def _parse_installation(value: object) -> bool:
    text = _text(value, COLUMN_INSTALLATION, max_length=50)
    token = _normalize_token(text)
    if token in TRUE_INSTALLATION:
        return True
    if token in FALSE_INSTALLATION:
        return False
    raise RowValidationError(
        COLUMN_INSTALLATION,
        f"Valor de instalación no válido: {text!r}. Use 'Instalado' o 'No instalado'",
    )


def _parse_size_gb(value: object) -> Decimal:
    if value is None:
        raise RowValidationError(COLUMN_SIZE_GB, f"{COLUMN_SIZE_GB} no puede estar vacío")
    if isinstance(value, bool):
        raise RowValidationError(COLUMN_SIZE_GB, f"{COLUMN_SIZE_GB} debe ser numérico")

    if isinstance(value, (int, float)):
        raw = str(value)
    else:
        raw = str(value).strip()
        if not raw:
            raise RowValidationError(COLUMN_SIZE_GB, f"{COLUMN_SIZE_GB} no puede estar vacío")

    raw = raw.replace(" ", "")
    if "," in raw and "." in raw:
        if raw.rfind(",") > raw.rfind("."):
            raw = raw.replace(".", "").replace(",", ".")
        else:
            raw = raw.replace(",", "")
    elif "," in raw:
        raw = raw.replace(",", ".")
    elif raw.count(".") > 1:
        raw = raw.replace(".", "")

    try:
        size = Decimal(raw)
    except InvalidOperation as exc:
        raise RowValidationError(
            COLUMN_SIZE_GB, f"{COLUMN_SIZE_GB} no es un número válido: {value!r}"
        ) from exc

    if not size.is_finite():
        raise RowValidationError(COLUMN_SIZE_GB, f"{COLUMN_SIZE_GB} debe ser finito")
    if size < 0:
        raise RowValidationError(COLUMN_SIZE_GB, f"{COLUMN_SIZE_GB} no puede ser negativo")
    if size > MAX_SIZE_GB:
        raise RowValidationError(COLUMN_SIZE_GB, f"{COLUMN_SIZE_GB} no puede superar {MAX_SIZE_GB}")
    return size.quantize(SIZE_QUANTUM, rounding=ROUND_HALF_UP)


def _mark_created(created_slugs: set[tuple[str, str]], kind: str, name: str) -> int:
    key = (kind, slugify(name))
    if key in created_slugs:
        return 0
    created_slugs.add(key)
    return 1
