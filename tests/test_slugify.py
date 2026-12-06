import pytest
from app.repositories.catalog_repository import slugify


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("Acción / Aventura", "accion-aventura"),
        ("Nintendo Switch 2", "nintendo-switch-2"),
        ("Físico", "fisico"),
        ("Buscando el 100%", "buscando-el-100"),
        ("  PC  ", "pc"),
    ],
)
def test_slugify(value: str, expected: str) -> None:
    assert slugify(value) == expected


@pytest.mark.parametrize("value", ["", "!!!", "   "])
def test_slugify_rejects_empty(value: str) -> None:
    with pytest.raises(ValueError, match="slug"):
        slugify(value)
