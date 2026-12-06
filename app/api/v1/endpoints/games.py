import math
import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import GameServiceDep
from app.schemas.game import GameCreate, GameListQuery, GamePage, GameRead, GameUpdate

router = APIRouter(prefix="/games", tags=["games"])


@router.get("", response_model=GamePage)
async def list_games(
    service: GameServiceDep,
    filters: Annotated[GameListQuery, Query()],
) -> GamePage:
    items, total = await service.list(**filters.model_dump())
    pages = math.ceil(total / filters.page_size) if total else 0
    return GamePage(
        items=[GameRead.model_validate(game) for game in items],
        total=total,
        page=filters.page,
        page_size=filters.page_size,
        pages=pages,
    )


@router.post("", response_model=GameRead, status_code=status.HTTP_201_CREATED)
async def create_game(payload: GameCreate, service: GameServiceDep) -> GameRead:
    game = await service.create(payload)
    return GameRead.model_validate(game)


@router.get("/{game_id}", response_model=GameRead)
async def get_game(game_id: uuid.UUID, service: GameServiceDep) -> GameRead:
    game = await service.get(game_id)
    return GameRead.model_validate(game)


@router.patch("/{game_id}", response_model=GameRead)
async def update_game(
    game_id: uuid.UUID,
    payload: GameUpdate,
    service: GameServiceDep,
) -> GameRead:
    game = await service.update(game_id, payload)
    return GameRead.model_validate(game)


@router.delete("/{game_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_game(
    game_id: uuid.UUID,
    service: GameServiceDep,
    confirm: Annotated[
        bool,
        Query(description="Confirma el borrado permanente e irreversible del juego"),
    ] = False,
) -> None:
    if not confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "La eliminación es permanente e irreversible. "
                "Repite la petición con confirm=true para confirmar."
            ),
        )
    await service.delete(game_id)
