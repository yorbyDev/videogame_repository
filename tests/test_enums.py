from app.models.enums import ExternalSource, InterestStatus, enum_values


def test_interest_status_values() -> None:
    assert [status.value for status in InterestStatus] == [
        "Pendiente",
        "No me interesa",
        "Pausado",
        "Completado",
        "Abandonado",
        "Jugando",
        "Demo",
    ]


def test_external_source_values() -> None:
    assert [source.value for source in ExternalSource] == ["rawg", "igdb", "manual"]


def test_enum_values_helper() -> None:
    assert enum_values(InterestStatus)[0] == "Pendiente"
    assert enum_values(ExternalSource) == ["rawg", "igdb", "manual"]
