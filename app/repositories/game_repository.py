import uuid
from collections.abc import Mapping
from decimal import Decimal
from typing import Any, Literal

from sqlalchemy import Select, func, select
from sqlalchemy.orm import selectinload
from sqlalchemy.sql.elements import ColumnElement

from app.models.enums import InterestStatus
from app.models.game import Game
from app.repositories.base import BaseRepository

SortField = Literal["title", "created_at", "updated_at", "size_gb", "interest_status"]
SortOrder = Literal["asc", "desc"]
ConditionList = list[ColumnElement[bool]]

SORT_COLUMNS: dict[str, Any] = {
    "title": Game.title,
    "created_at": Game.created_at,
    "updated_at": Game.updated_at,
    "size_gb": Game.size_gb,
    "interest_status": Game.interest_status,
}


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class GameRepository(BaseRepository[Game]):
    def _base_select(self) -> Select[Game]:
        return select(Game).options(
            selectinload(Game.platform),
            selectinload(Game.genre),
            selectinload(Game.store_format),
            selectinload(Game.nuance),
        )

    async def get_by_id(self, game_id: uuid.UUID) -> Game | None:
        result = await self._session.execute(self._base_select().where(Game.id == game_id))
        return result.scalar_one_or_none()

    async def get_by_natural_key(
        self,
        title: str,
        platform_id: int,
        store_format_id: int,
        *,
        exclude_id: uuid.UUID | None = None,
    ) -> Game | None:
        stmt = self._base_select().where(
            Game.title == title,
            Game.platform_id == platform_id,
            Game.store_format_id == store_format_id,
        )
        if exclude_id is not None:
            stmt = stmt.where(Game.id != exclude_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list(
        self,
        *,
        q: str | None = None,
        platform_id: int | None = None,
        genre_id: int | None = None,
        store_format_id: int | None = None,
        nuance_id: int | None = None,
        interest_status: InterestStatus | None = None,
        is_installed: bool | None = None,
        min_size_gb: Decimal | None = None,
        max_size_gb: Decimal | None = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: SortField = "title",
        sort_order: SortOrder = "asc",
    ) -> tuple[list[Game], int]:
        conditions = self._build_conditions(
            q=q,
            platform_id=platform_id,
            genre_id=genre_id,
            store_format_id=store_format_id,
            nuance_id=nuance_id,
            interest_status=interest_status,
            is_installed=is_installed,
            min_size_gb=min_size_gb,
            max_size_gb=max_size_gb,
        )
        total = await self._count(conditions)
        column = SORT_COLUMNS[sort_by]
        order = column.asc() if sort_order == "asc" else column.desc()
        stmt = (
            self._base_select()
            .where(*conditions)
            .order_by(order, Game.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, game: Game, values: Mapping[str, Any]) -> Game:
        for field, value in values.items():
            setattr(game, field, value)
        await self._session.flush()
        return game

    async def delete(self, game: Game) -> None:
        await self._session.delete(game)
        await self._session.flush()

    def _build_conditions(
        self,
        *,
        q: str | None,
        platform_id: int | None,
        genre_id: int | None,
        store_format_id: int | None,
        nuance_id: int | None,
        interest_status: InterestStatus | None,
        is_installed: bool | None,
        min_size_gb: Decimal | None,
        max_size_gb: Decimal | None,
    ) -> ConditionList:
        conditions: ConditionList = []
        if q:
            clean_q = q.strip()
            if clean_q:
                conditions.append(Game.title.ilike(f"%{_escape_like(clean_q)}%", escape="\\"))
        if platform_id is not None:
            conditions.append(Game.platform_id == platform_id)
        if genre_id is not None:
            conditions.append(Game.genre_id == genre_id)
        if store_format_id is not None:
            conditions.append(Game.store_format_id == store_format_id)
        if nuance_id is not None:
            conditions.append(Game.nuance_id == nuance_id)
        if interest_status is not None:
            conditions.append(Game.interest_status == interest_status)
        if is_installed is not None:
            conditions.append(Game.is_installed.is_(is_installed))
        if min_size_gb is not None:
            conditions.append(Game.size_gb >= min_size_gb)
        if max_size_gb is not None:
            conditions.append(Game.size_gb <= max_size_gb)
        return conditions

    async def _count(self, conditions: ConditionList) -> int:
        result = await self._session.scalar(
            select(func.count()).select_from(Game).where(*conditions)
        )
        return int(result or 0)
