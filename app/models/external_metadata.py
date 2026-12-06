import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    JSON,
    DateTime,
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
from app.models.enums import ExternalSource, enum_values

if TYPE_CHECKING:
    from app.models.game import Game


class GameExternalMetadata(TimestampMixin, Base):
    __tablename__ = "game_external_metadata"
    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uq_external_source_id"),
        UniqueConstraint("game_id", "source", name="uq_external_game_source"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    game_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("games.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source: Mapped[ExternalSource] = mapped_column(
        SAEnum(
            ExternalSource,
            name="external_source",
            native_enum=False,
            values_callable=enum_values,
            validate_strings=True,
            length=20,
        ),
        nullable=False,
    )
    external_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    full_title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    publisher: Mapped[str | None] = mapped_column(String(255), nullable=True)
    average_rating: Mapped[Decimal | None] = mapped_column(Numeric(4, 2), nullable=True)
    estimated_hours: Mapped[Decimal | None] = mapped_column(Numeric(6, 1), nullable=True)
    genres: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    raw_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    game: Mapped["Game"] = relationship(back_populates="external_metadata")
