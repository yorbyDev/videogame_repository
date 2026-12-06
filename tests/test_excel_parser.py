import pytest
from app.services import excel_parser
from app.services.errors import InvalidWorkbookError
from app.services.excel_parser import parse_excel
from tests.xlsx_factory import build_xlsx, valid_row


def test_parse_excel_reads_rows() -> None:
    data = build_xlsx([valid_row(), valid_row(title="Celeste")])

    parsed = parse_excel(data)

    assert parsed.sheet_name == "Tabla_Videojuegos"
    assert len(parsed.rows) == 2
    assert parsed.rows[0].title == "Hades"
    assert parsed.rows[0].row_number == 2
    assert parsed.rows[1].title == "Celeste"
    assert parsed.rows[1].row_number == 3


def test_parse_excel_skips_empty_rows() -> None:
    data = build_xlsx([valid_row(), [None] * 8, valid_row(title="Celeste")])

    parsed = parse_excel(data)

    assert len(parsed.rows) == 2
    assert [row.row_number for row in parsed.rows] == [2, 4]


def test_parse_excel_uses_requested_sheet() -> None:
    data = build_xlsx([valid_row()], sheet_name="Otra")

    parsed = parse_excel(data, sheet_name="Otra")

    assert parsed.sheet_name == "Otra"
    assert len(parsed.rows) == 1


def test_parse_excel_rejects_missing_sheet() -> None:
    data = build_xlsx([valid_row()], sheet_name="Otra")

    with pytest.raises(InvalidWorkbookError, match="no existe"):
        parse_excel(data)


def test_parse_excel_rejects_missing_headers() -> None:
    data = build_xlsx([valid_row()], headers=["Título", "Plataforma"])

    with pytest.raises(InvalidWorkbookError, match="Faltan columnas"):
        parse_excel(data)


def test_parse_excel_rejects_empty_file() -> None:
    with pytest.raises(InvalidWorkbookError, match="vacío"):
        parse_excel(b"")


def test_parse_excel_rejects_invalid_content() -> None:
    with pytest.raises(InvalidWorkbookError, match="válido"):
        parse_excel(b"not an xlsx")


def test_parse_excel_rejects_oversized_file(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(excel_parser, "MAX_IMPORT_BYTES", 4)

    with pytest.raises(InvalidWorkbookError, match="límite"):
        parse_excel(b"12345")
