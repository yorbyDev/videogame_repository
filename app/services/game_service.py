import uuid
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.catalogs import Genre, Nuance, Platform, StoreFormat
from app.models.enums import InterestStatus
from app.models.game import Game
from app.repositories.catalog_repository import CatalogRepository
from app.repositories.game_repository import GameRepository, SortField, SortOrder
from app.schemas.game import GameCreate, GameUpdate
from app.services.errors import ConflictError, InvalidReferenceError, NotFoundError


class GameService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._games = GameRepository(session)
        self._catalogs = CatalogRepository(session)

    async def get(self, game_id: uuid.UUID) -> Game:
        game = await self._games.get_by_id(game_id)
        if game is None:
            raise NotFoundError("juego", game_id)
        return game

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
        return await self._games.list(
            q=q,
            platform_id=platform_id,
            genre_id=genre_id,
            store_format_id=store_format_id,
            nuance_id=nuance_id,
            interest_status=interest_status,
            is_installed=is_installed,
            min_size_gb=min_size_gb,
            max_size_gb=max_size_gb,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )

    async def create(self, payload: GameCreate) -> Game:
        await self._validate_catalogs(
            platform_id=payload.platform_id,
            genre_id=payload.genre_id,
            store_format_id=payload.store_format_id,
            nuance_id=payload.nuance_id,
        )
        existing = await self._games.get_by_natural_key(
            payload.title, payload.platform_id, payload.store_format_id
        )
        if existing is not None:
            raise ConflictError(
                f"Ya existe un juego con título {payload.title!r} en esa plataforma y tienda"
            )
        game = Game(
            title=payload.title,
            platform_id=payload.platform_id,
            genre_id=payload.genre_id,
            store_format_id=payload.store_format_id,
            nuance_id=payload.nuance_id,
            interest_status=payload.interest_status,
            is_installed=payload.is_installed,
            size_gb=payload.size_gb,
        )
        await self._games.add(game)
        await self._commit()
        return await self.get(game.id)

    async def update(self, game_id: uuid.UUID, payload: GameUpdate) -> Game:
        game = await self.get(game_id)
        values = payload.model_dump(exclude_unset=True)
        if not values:
            return game
        platform_id = values.get("platform_id", game.platform_id)
        genre_id = values.get("genre_id", game.genre_id)
        store_format_id = values.get("store_format_id", game.store_format_id)
        nuance_id = values.get("nuance_id", game.nuance_id)
        await self._validate_catalogs(
            platform_id=platform_id,
            genre_id=genre_id,
            store_format_id=store_format_id,
            nuance_id=nuance_id,
        )
        title = values.get("title", game.title)
        existing = await self._games.get_by_natural_key(
            title, platform_id, store_format_id, exclude_id=game.id
        )
        if existing is not None:
            raise ConflictError(
                f"Ya existe un juego con título {title!r} en esa plataforma y tienda"
            )
        await self._games.update(game, values)
        await self._commit()
        return await self.get(game.id)

    async def delete(self, game_id: uuid.UUID) -> None:
        game = await self.get(game_id)
        await self._games.delete(game)
        await self._commit()

    async def _validate_catalogs(
        self,
        *,
        platform_id: int,
        genre_id: int,
        store_format_id: int,
        nuance_id: int,
    ) -> None:
        if await self._catalogs.get_by_id(Platform, platform_id) is None:
            raise InvalidReferenceError("platform_id", platform_id)
        if await self._catalogs.get_by_id(Genre, genre_id) is None:
            raise InvalidReferenceError("genre_id", genre_id)
        if await self._catalogs.get_by_id(StoreFormat, store_format_id) is None:
            raise InvalidReferenceError("store_format_id", store_format_id)
        if await self._catalogs.get_by_id(Nuance, nuance_id) is None:
            raise InvalidReferenceError("nuance_id", nuance_id)

    async def _commit(self) -> None:
        try:
            await self._session.commit()
        except IntegrityError as exc:
            await self._session.rollback()
            raise ConflictError("La operación viola una restricción de unicidad") from exc
