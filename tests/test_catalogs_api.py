from app.models import Platform
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def test_list_catalogs(client: AsyncClient, seeded_session: AsyncSession) -> None:
    response = await client.get("/api/v1/catalogs")

    assert response.status_code == 200
    body = response.json()
    assert len(body["platforms"]) == 3
    assert len(body["genres"]) == 15
    assert len(body["store_formats"]) == 5
    assert len(body["nuances"]) == 8
    assert [item["slug"] for item in body["platforms"]] == [
        "nintendo-switch",
        "nintendo-switch-2",
        "pc",
    ]


async def test_list_catalogs_excludes_inactive(
    client: AsyncClient, seeded_session: AsyncSession
) -> None:
    platform = await seeded_session.scalar(select(Platform).where(Platform.slug == "pc"))
    assert platform is not None
    platform.is_active = False
    await seeded_session.commit()

    response = await client.get("/api/v1/catalogs")

    assert response.status_code == 200
    slugs = [item["slug"] for item in response.json()["platforms"]]
    assert "pc" not in slugs
    assert len(slugs) == 2
