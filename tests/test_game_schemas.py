import pytest
from app.schemas.game import GameCreate, GameListQuery, GameUpdate
from pydantic import ValidationError


def test_game_update_rejects_explicit_null() -> None:
    with pytest.raises(ValidationError):
        GameUpdate(title=None)


def test_game_create_rejects_blank_title() -> None:
    with pytest.raises(ValidationError):
        GameCreate(
            title="   ",
            platform_id=1,
            genre_id=1,
            store_format_id=1,
            nuance_id=1,
        )


def test_game_create_rejects_negative_size() -> None:
    with pytest.raises(ValidationError):
        GameCreate(
            title="Game",
            platform_id=1,
            genre_id=1,
            store_format_id=1,
            nuance_id=1,
            size_gb=-1,
        )


def test_game_create_rejects_unknown_field() -> None:
    with pytest.raises(ValidationError):
        GameCreate(
            title="Game",
            platform_id=1,
            genre_id=1,
            store_format_id=1,
            nuance_id=1,
            unknown="x",
        )


def test_game_list_query_rejects_invalid_size_range() -> None:
    with pytest.raises(ValidationError):
        GameListQuery(min_size_gb=10, max_size_gb=1)


def test_game_list_query_rejects_page_size_over_limit() -> None:
    with pytest.raises(ValidationError):
        GameListQuery(page_size=101)
