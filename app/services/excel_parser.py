from dataclasses import dataclass
from io import BytesIO
from typing import Any, cast
from zipfile import BadZipFile

import openpyxl  # type: ignore[import-untyped]
from openpyxl.utils.exceptions import InvalidFileException  # type: ignore[import-untyped]

from app.services.errors import InvalidWorkbookError

MAX_IMPORT_BYTES = 10 * 1024 * 1024
DEFAULT_SHEET_NAME = "Tabla_Videojuegos"

COLUMN_TITLE = "Título"
COLUMN_PLATFORM = "Plataforma"
COLUMN_GENRE = "Género"
COLUMN_STORE_FORMAT = "Tienda / Formato"
COLUMN_INTEREST_STATUS = "Estado de Juego"
COLUMN_INSTALLATION = "Instalación"
COLUMN_SIZE_GB = "Espacio (GB)"
COLUMN_NUANCE = "Matiz de Juego"

REQUIRED_HEADERS: tuple[str, ...] = (
    COLUMN_TITLE,
    COLUMN_PLATFORM,
    COLUMN_GENRE,
    COLUMN_STORE_FORMAT,
    COLUMN_INTEREST_STATUS,
    COLUMN_INSTALLATION,
    COLUMN_SIZE_GB,
    COLUMN_NUANCE,
)

type CellValue = str | int | float | bool | None


@dataclass(frozen=True)
class RawGameRow:
    row_number: int
    title: CellValue
    platform: CellValue
    genre: CellValue
    store_format: CellValue
    interest_status: CellValue
    installation: CellValue
    size_gb: CellValue
    nuance: CellValue


@dataclass(frozen=True)
class ParsedWorkbook:
    sheet_name: str
    rows: list[RawGameRow]


def parse_excel(data: bytes, *, sheet_name: str | None = None) -> ParsedWorkbook:
    if not data:
        raise InvalidWorkbookError("El archivo está vacío")
    if len(data) > MAX_IMPORT_BYTES:
        limit_mb = MAX_IMPORT_BYTES // (1024 * 1024)
        raise InvalidWorkbookError(f"El archivo supera el límite de {limit_mb} MB")

    try:
        workbook = openpyxl.load_workbook(BytesIO(data), read_only=True, data_only=True)
    except (InvalidFileException, BadZipFile, KeyError, OSError, TypeError, ValueError) as exc:
        raise InvalidWorkbookError("El archivo no es un .xlsx válido") from exc

    try:
        sheet = _select_sheet(workbook, sheet_name)
        rows_iter = sheet.iter_rows(values_only=True)
        try:
            header = next(rows_iter)
        except StopIteration as exc:
            raise InvalidWorkbookError("La hoja no contiene filas") from exc

        positions = _header_index(tuple(header))
        rows: list[RawGameRow] = []
        for row_number, values in enumerate(rows_iter, start=2):
            if _is_empty(values):
                continue
            rows.append(
                RawGameRow(
                    row_number=row_number,
                    title=_cell(values, positions[COLUMN_TITLE]),
                    platform=_cell(values, positions[COLUMN_PLATFORM]),
                    genre=_cell(values, positions[COLUMN_GENRE]),
                    store_format=_cell(values, positions[COLUMN_STORE_FORMAT]),
                    interest_status=_cell(values, positions[COLUMN_INTEREST_STATUS]),
                    installation=_cell(values, positions[COLUMN_INSTALLATION]),
                    size_gb=_cell(values, positions[COLUMN_SIZE_GB]),
                    nuance=_cell(values, positions[COLUMN_NUANCE]),
                )
            )
        return ParsedWorkbook(sheet_name=str(sheet.title), rows=rows)
    finally:
        workbook.close()


def _select_sheet(workbook: Any, sheet_name: str | None) -> Any:
    target = sheet_name or DEFAULT_SHEET_NAME
    if target not in workbook.sheetnames:
        available = ", ".join(str(name) for name in workbook.sheetnames)
        raise InvalidWorkbookError(f"La hoja {target!r} no existe. Hojas disponibles: {available}")
    return workbook[target]


def _header_index(header: tuple[Any, ...]) -> dict[str, int]:
    positions: dict[str, int] = {}
    for index, value in enumerate(header):
        name = _normalize_header(value)
        if name and name not in positions:
            positions[name] = index

    missing = [name for name in REQUIRED_HEADERS if name not in positions]
    if missing:
        raise InvalidWorkbookError("Faltan columnas obligatorias: " + ", ".join(missing))
    return positions


def _normalize_header(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _cell(values: tuple[Any, ...], index: int) -> CellValue:
    if index >= len(values):
        return None
    value = values[index]
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return cast(CellValue, value)
    return str(value)


def _is_empty(values: tuple[Any, ...]) -> bool:
    for value in values:
        if value is None:
            continue
        if isinstance(value, str) and not value.strip():
            continue
        return False
    return True
