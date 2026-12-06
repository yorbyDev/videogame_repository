import re
import unicodedata
from typing import TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.catalogs import CatalogMixin

CatalogT = TypeVar("CatalogT", bound=CatalogMixin)


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", normalized.lower()).strip("-")
    if not slug:
        raise ValueError(f"No se pudo generar un slug para {value!r}")
    return slug


class CatalogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, model: type[CatalogT], item_id: int) -> CatalogT | None:
        return await self._session.get(model, item_id)

    async def get_by_slug(self, model: type[CatalogT], slug: str) -> CatalogT | None:
        result = await self._session.execute(select(model).where(model.slug == slug))
        return result.scalar_one_or_none()

    async def list_active(self, model: type[CatalogT]) -> list[CatalogT]:
        result = await self._session.execute(
            select(model).where(model.is_active.is_(True)).order_by(model.sort_order, model.name)
        )
        return list(result.scalars().all())

    async def get_or_create(self, model: type[CatalogT], name: str) -> tuple[CatalogT, bool]:
        clean_name = name.strip()
        slug = slugify(clean_name)
        existing = await self.get_by_slug(model, slug)
        if existing is not None:
            return existing, False

        item = model()
        item.name = clean_name
        item.slug = slug
        self._session.add(item)
        await self._session.flush()
        return item, True
