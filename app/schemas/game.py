from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from app.models.enums import InterestStatus
from app.schemas.common import CatalogRef

TitleStr = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=255),
]
SizeGb = Annotated[Decimal, Field(ge=0, le=Decimal("999999.99"))]


class GameCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: TitleStr
    platform_id: int
    genre_id: int
    store_format_id: int
    nuance_id: int
    interest_status: InterestStatus = InterestStatus.PENDIENTE
    is_installed: bool = False
    size_gb: SizeGb = Decimal("0")


class GameUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: TitleStr | None = None
    platform_id: int | None = None
    genre_id: int | None = None
    store_format_id: int | None = None
    nuance_id: int | None = None
    interest_status: InterestStatus | None = None
    is_installed: bool | None = None
    size_gb: SizeGb | None = None

    @model_validator(mode="after")
    def reject_explicit_nulls(self) -> Self:
        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} no puede ser null")
        return self


class GameRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    platform: CatalogRef
    genre: CatalogRef
    store_format: CatalogRef
    nuance: CatalogRef
    interest_status: InterestStatus
    is_installed: bool
    size_gb: float
    created_at: datetime
    updated_at: datetime


class GamePage(BaseModel):
    items: list[GameRead]
    total: int
    page: int
    page_size: int
    pages: int


class GameListQuery(BaseModel):
    q: str | None = Field(default=None, max_length=255)
    platform_id: int | None = None
    genre_id: int | None = None
    store_format_id: int | None = None
    nuance_id: int | None = None
    interest_status: InterestStatus | None = None
    is_installed: bool | None = None
    min_size_gb: Decimal | None = Field(default=None, ge=0)
    max_size_gb: Decimal | None = Field(default=None, ge=0)
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    sort_by: Literal["title", "created_at", "updated_at", "size_gb", "interest_status"] = "title"
    sort_order: Literal["asc", "desc"] = "asc"

    @model_validator(mode="after")
    def validate_size_range(self) -> Self:
        if (
            self.min_size_gb is not None
            and self.max_size_gb is not None
            and self.min_size_gb > self.max_size_gb
        ):
            raise ValueError("min_size_gb no puede ser mayor que max_size_gb")
        return self
