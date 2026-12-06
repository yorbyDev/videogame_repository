from collections.abc import Sequence
from io import BytesIO

from openpyxl import Workbook  # type: ignore[import-untyped]

HEADERS: tuple[str, ...] = (
    "Título",
    "Plataforma",
    "Género",
    "Tienda / Formato",
    "Estado de Juego",
    "Instalación",
    "Espacio (GB)",
    "Matiz de Juego",
)


def valid_row(
    *,
    title: object = "Hades",
    platform: object = "PC",
    genre: object = "Shooter",
    store_format: object = "Steam",
    interest_status: object = "Pendiente",
    installation: object = "No instalado",
    size_gb: object = 10.5,
    nuance: object = "Nunca jugado",
) -> list[object]:
    return [
        title,
        platform,
        genre,
        store_format,
        interest_status,
        installation,
        size_gb,
        nuance,
    ]


def build_xlsx(
    rows: Sequence[Sequence[object]],
    *,
    sheet_name: str = "Tabla_Videojuegos",
    headers: Sequence[object] = HEADERS,
) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = sheet_name
    sheet.append(list(headers))
    for row in rows:
        sheet.append(list(row))
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
