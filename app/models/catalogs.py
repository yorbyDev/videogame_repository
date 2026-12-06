from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class CatalogMixin:
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )


class Platform(CatalogMixin, Base):
    __tablename__ = "platforms"


class Genre(CatalogMixin, Base):
    __tablename__ = "genres"


class StoreFormat(CatalogMixin, Base):
    __tablename__ = "store_formats"


class Nuance(CatalogMixin, Base):
    __tablename__ = "nuances"
