import uuid
from uuid import UUID

import pytest
from app.models import (
    ExternalSource,
    GameExternalMetadata,
    Genre,
    InterestStatus,
    Nuance,
    Platform,
    StoreFormat,
)
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession


async def _catalog_id(
    session: AsyncSession,
    model: type[Platform] | type[Genre] | type[StoreFormat] | type[Nuance],
    slug: str,
) -> int:
    item = await session.scalar(select(model).where(model.slug == slug))
    assert item is not None
    return item.id


async def _ids(session: AsyncSession) -> dict[str, int]:
    return {
        "platform_id": await _catalog_id(session, Platform, "pc"),
        "genre_id": await _catalog_id(session, Genre, "shooter"),
        "store_format_id": await _catalog_id(session, StoreFormat, "steam"),
        "nuance_id": await _catalog_id(session, Nuance, "nunca-jugado"),
    }


def _payload(ids: dict[str, int], **overrides: object) -> dict[str, object]:
    data: dict[str, object] = {
        "title": "Hades",
        **ids,
        "interest_status": InterestStatus.PENDIENTE.value,
        "is_installed": False,
        "size_gb": 10.5,
    }
    data.update(overrides)
    return data


async def _create(client: AsyncClient, payload: dict[str, object]) -> dict[str, object]:
    response = await client.post("/api/v1/games", json=payload)
    assert response.status_code == 201
    return response.json()


async def test_create_and_get_game(client: AsyncClient, seeded_session: AsyncSession) -> None:
    ids = await _ids(seeded_session)
    data = await _create(client, _payload(ids))

    assert data["title"] == "Hades"
    assert data["platform"]["slug"] == "pc"
    assert data["size_gb"] == 10.5

    response = await client.get(f"/api/v1/games/{data['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == data["id"]


async def test_create_duplicate_returns_409(
    client: AsyncClient, seeded_session: AsyncSession
) -> None:
    ids = await _ids(seeded_session)
    payload = _payload(ids)
    await _create(client, payload)

    response = await client.post("/api/v1/games", json=payload)

    assert response.status_code == 409


async def test_create_invalid_catalog_returns_422(
    client: AsyncClient, seeded_session: AsyncSession
) -> None:
    ids = await _ids(seeded_session)

    response = await client.post("/api/v1/games", json=_payload(ids, platform_id=9999))

    assert response.status_code == 422
    assert "platform_id" in response.json()["detail"]


@pytest.mark.parametrize(
    "override",
    [
        {"title": "   "},
        {"size_gb": -1},
        {"interest_status": "Invalido"},
        {"unknown": "x"},
    ],
)
async def test_create_validation_errors(
    client: AsyncClient, seeded_session: AsyncSession, override: dict[str, object]
) -> None:
    ids = await _ids(seeded_session)

    response = await client.post("/api/v1/games", json=_payload(ids, **override))

    assert response.status_code == 422


async def test_list_filters_and_pagination(
    client: AsyncClient, seeded_session: AsyncSession
) -> None:
    ids = await _ids(seeded_session)
    switch_id = await _catalog_id(seeded_session, Platform, "nintendo-switch")
    eshop_id = await _catalog_id(seeded_session, StoreFormat, "eshop")
    jrpg_id = await _catalog_id(seeded_session, Genre, "jrpg")
    archived_id = await _catalog_id(seeded_session, Nuance, "archivado")

    await _create(client, _payload(ids, title="Alpha", size_gb=1))
    await _create(
        client,
        _payload(
            ids,
            title="Beta",
            platform_id=switch_id,
            genre_id=jrpg_id,
            store_format_id=eshop_id,
            nuance_id=archived_id,
            interest_status=InterestStatus.COMPLETADO.value,
            is_installed=True,
            size_gb=5,
        ),
    )
    await _create(client, _payload(ids, title="Gamma", size_gb=10))

    response = await client.get("/api/v1/games", params={"is_installed": True})
    body = response.json()
    assert response.status_code == 200
    assert body["total"] == 1
    assert body["items"][0]["title"] == "Beta"

    response = await client.get(
        "/api/v1/games", params={"interest_status": InterestStatus.COMPLETADO.value}
    )
    assert response.json()["total"] == 1

    response = await client.get("/api/v1/games", params={"q": "alpha"})
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["title"] == "Alpha"

    response = await client.get("/api/v1/games", params={"min_size_gb": 5, "max_size_gb": 10})
    assert response.json()["total"] == 2

    response = await client.get("/api/v1/games", params={"page": 1, "page_size": 2})
    body = response.json()
    assert body["total"] == 3
    assert body["pages"] == 2
    assert len(body["items"]) == 2


async def test_list_sort(client: AsyncClient, seeded_session: AsyncSession) -> None:
    ids = await _ids(seeded_session)
    await _create(client, _payload(ids, title="A", size_gb=1))
    await _create(client, _payload(ids, title="C", size_gb=3))
    await _create(client, _payload(ids, title="B", size_gb=2))

    response = await client.get(
        "/api/v1/games", params={"sort_by": "size_gb", "sort_order": "desc"}
    )

    assert response.status_code == 200
    titles = [item["title"] for item in response.json()["items"]]
    assert titles == ["C", "B", "A"]


async def test_get_missing_returns_404(client: AsyncClient) -> None:
    response = await client.get(f"/api/v1/games/{uuid.uuid4()}")

    assert response.status_code == 404


async def test_patch_partial(client: AsyncClient, seeded_session: AsyncSession) -> None:
    ids = await _ids(seeded_session)
    data = await _create(client, _payload(ids))

    response = await client.patch(f"/api/v1/games/{data['id']}", json={"title": "New"})

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "New"
    assert body["size_gb"] == 10.5


async def test_patch_null_returns_422(client: AsyncClient, seeded_session: AsyncSession) -> None:
    ids = await _ids(seeded_session)
    data = await _create(client, _payload(ids))

    response = await client.patch(f"/api/v1/games/{data['id']}", json={"title": None})

    assert response.status_code == 422


async def test_patch_duplicate_returns_409(
    client: AsyncClient, seeded_session: AsyncSession
) -> None:
    ids = await _ids(seeded_session)
    await _create(client, _payload(ids, title="One"))
    second = await _create(client, _payload(ids, title="Two"))

    response = await client.patch(f"/api/v1/games/{second['id']}", json={"title": "One"})

    assert response.status_code == 409


async def test_delete_requires_confirmation(
    client: AsyncClient, seeded_session: AsyncSession
) -> None:
    ids = await _ids(seeded_session)
    data = await _create(client, _payload(ids))

    response = await client.delete(f"/api/v1/games/{data['id']}")

    assert response.status_code == 400
    assert "confirm=true" in response.json()["detail"]

    response = await client.get(f"/api/v1/games/{data['id']}")
    assert response.status_code == 200


async def test_delete_with_confirmation(client: AsyncClient, seeded_session: AsyncSession) -> None:
    ids = await _ids(seeded_session)
    data = await _create(client, _payload(ids))

    response = await client.delete(f"/api/v1/games/{data['id']}", params={"confirm": "true"})

    assert response.status_code == 204
    response = await client.get(f"/api/v1/games/{data['id']}")
    assert response.status_code == 404


async def test_delete_cascades_metadata(client: AsyncClient, seeded_session: AsyncSession) -> None:
    ids = await _ids(seeded_session)
    data = await _create(client, _payload(ids))
    game_id = UUID(str(data["id"]))
    seeded_session.add(
        GameExternalMetadata(
            game_id=game_id,
            source=ExternalSource.RAWG,
            external_id="rawg-1",
        )
    )
    await seeded_session.commit()

    response = await client.delete(f"/api/v1/games/{game_id}", params={"confirm": "true"})

    assert response.status_code == 204
    remaining = await seeded_session.scalar(select(func.count()).select_from(GameExternalMetadata))
    assert remaining == 0


async def test_invalid_uuid_returns_422(client: AsyncClient) -> None:
    response = await client.get("/api/v1/games/not-a-uuid")

    assert response.status_code == 422


async def test_page_size_limit_returns_422(client: AsyncClient) -> None:
    response = await client.get("/api/v1/games", params={"page_size": 101})

    assert response.status_code == 422


async def test_invalid_sort_returns_422(client: AsyncClient) -> None:
    response = await client.get("/api/v1/games", params={"sort_by": "unknown"})

    assert response.status_code == 422
