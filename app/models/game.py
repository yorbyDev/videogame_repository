import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy import (
    Enum as SAEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.catalogs import Genre, Nuance, Platform, StoreFormat
from app.models.enums import InterestStatus, enum_values

if TYPE_CHECKING:
    from app.models.external_metadata import GameExternalMetadata


class Game(TimestampMixin, Base):
    __tablename__ = "games"
    __table_args__ = (
        UniqueConstraint(
            "title", "platform_id", "store_format_id", name="uq_games_title_platform_store"
        ),
        CheckConstraint("size_gb >= 0", name="ck_games_size_gb_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    platform_id: Mapped[int] = mapped_column(
        ForeignKey("platforms.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    genre_id: Mapped[int] = mapped_column(
        ForeignKey("genres.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    store_format_id: Mapped[int] = mapped_column(
        ForeignKey("store_formats.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    nuance_id: Mapped[int] = mapped_column(
        ForeignKey("nuances.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    interest_status: Mapped[InterestStatus] = mapped_column(
        SAEnum(
            InterestStatus,
            name="interest_status",
            native_enum=False,
            values_callable=enum_values,
            validate_strings=True,
            length=50,
        ),
        nullable=False,
        index=True,
    )
    is_installed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false", index=True
    )
    size_gb: Mapped[Decimal] = mapped_column(
        Numeric(8, 2), nullable=False, default=Decimal("0"), server_default="0"
    )

    platform: Mapped[Platform] = relationship(lazy="selectin")
    genre: Mapped[Genre] = relationship(lazy="selectin")
    store_format: Mapped[StoreFormat] = relationship(lazy="selectin")
    nuance: Mapped[Nuance] = relationship(lazy="selectin")
    external_metadata: Mapped[list["GameExternalMetadata"]] = relationship(
        back_populates="game", cascade="all, delete-orphan", passive_deletes=True
    )
