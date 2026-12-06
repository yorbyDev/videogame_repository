from httpx import AsyncClient, Response
from sqlalchemy.ext.asyncio import AsyncSession
from tests.xlsx_factory import build_xlsx, valid_row

XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


async def _upload(client: AsyncClient, content: bytes, **form: str) -> Response:
    return await client.post(
        "/api/v1/imports/excel",
        files={"file": ("games.xlsx", content, XLSX_MIME)},
        data=form,
    )


async def test_import_excel_endpoint(client: AsyncClient, seeded_session: AsyncSession) -> None:
    response = await _upload(client, build_xlsx([valid_row()]))

    assert response.status_code == 200
    body = response.json()
    assert body["sheet"] == "Tabla_Videojuegos"
    assert body["dry_run"] is False
    assert body["applied"] is True
    assert body["created"] == 1
    assert body["updated"] == 0
    assert body["errors"] == []


async def test_import_excel_is_idempotent(
    client: AsyncClient, seeded_session: AsyncSession
) -> None:
    data = build_xlsx([valid_row()])

    first = await _upload(client, data)
    second = await _upload(client, data)

    assert first.json()["created"] == 1
    assert second.status_code == 200
    assert second.json()["created"] == 0
    assert second.json()["updated"] == 1

    games = await client.get("/api/v1/games")
    assert games.json()["total"] == 1


async def test_import_excel_dry_run(client: AsyncClient, seeded_session: AsyncSession) -> None:
    response = await _upload(client, build_xlsx([valid_row()]), dry_run="true")

    assert response.status_code == 200
    body = response.json()
    assert body["dry_run"] is True
    assert body["applied"] is False
    assert body["created"] == 1

    games = await client.get("/api/v1/games")
    assert games.json()["total"] == 0


async def test_import_excel_dry_run_does_not_create_catalogs(
    client: AsyncClient, seeded_session: AsyncSession
) -> None:
    response = await _upload(
        client,
        build_xlsx([valid_row(platform="Nueva Plataforma")]),
        dry_run="true",
    )

    assert response.status_code == 200
    assert response.json()["catalogs_created"] == 1

    catalogs = await client.get("/api/v1/catalogs")
    slugs = [item["slug"] for item in catalogs.json()["platforms"]]
    assert "nueva-plataforma" not in slugs


async def test_import_excel_invalid_extension(
    client: AsyncClient, seeded_session: AsyncSession
) -> None:
    response = await client.post(
        "/api/v1/imports/excel",
        files={"file": ("games.csv", build_xlsx([valid_row()]), "text/csv")},
    )

    assert response.status_code == 422
    assert ".xlsx" in response.json()["detail"]


async def test_import_excel_invalid_content(
    client: AsyncClient, seeded_session: AsyncSession
) -> None:
    response = await _upload(client, b"not an xlsx")

    assert response.status_code == 422
    assert "válido" in response.json()["detail"]


async def test_import_excel_empty_file(client: AsyncClient, seeded_session: AsyncSession) -> None:
    response = await _upload(client, b"")

    assert response.status_code == 422
    assert "vacío" in response.json()["detail"]


async def test_import_excel_missing_headers(
    client: AsyncClient, seeded_session: AsyncSession
) -> None:
    data = build_xlsx([valid_row()], headers=["Título", "Plataforma"])

    response = await _upload(client, data)

    assert response.status_code == 422
    assert "Faltan columnas" in response.json()["detail"]


async def test_import_excel_missing_sheet(
    client: AsyncClient, seeded_session: AsyncSession
) -> None:
    data = build_xlsx([valid_row()], sheet_name="Otra")

    response = await _upload(client, data)

    assert response.status_code == 422
    assert "no existe" in response.json()["detail"]


async def test_import_excel_row_errors_return_report(
    client: AsyncClient, seeded_session: AsyncSession
) -> None:
    rows = [valid_row(), valid_row(title="Bad", interest_status="Invalido")]

    response = await _upload(client, build_xlsx(rows))

    assert response.status_code == 200
    body = response.json()
    assert body["applied"] is False
    assert body["created"] == 0
    assert len(body["errors"]) == 1
    assert body["errors"][0]["row"] == 3

    games = await client.get("/api/v1/games")
    assert games.json()["total"] == 0


async def test_import_excel_arcade_warning(
    client: AsyncClient, seeded_session: AsyncSession
) -> None:
    response = await _upload(client, build_xlsx([valid_row(nuance="Arcade / Casual")]))

    assert response.status_code == 200
    body = response.json()
    assert len(body["warnings"]) == 1
    assert body["warnings"][0]["field"] == "Matiz de Juego"

    games = await client.get("/api/v1/games")
    item = games.json()["items"][0]
    assert item["nuance"]["slug"] == "no-aplica"


async def test_import_excel_custom_sheet(client: AsyncClient, seeded_session: AsyncSession) -> None:
    data = build_xlsx([valid_row()], sheet_name="Otra")

    response = await _upload(client, data, sheet_name="Otra")

    assert response.status_code == 200
    body = response.json()
    assert body["sheet"] == "Otra"
    assert body["created"] == 1
