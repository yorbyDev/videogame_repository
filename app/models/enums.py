from enum import Enum, StrEnum


class InterestStatus(StrEnum):
    PENDIENTE = "Pendiente"
    NO_ME_INTERESA = "No me interesa"
    PAUSADO = "Pausado"
    COMPLETADO = "Completado"
    ABANDONADO = "Abandonado"
    JUGANDO = "Jugando"
    DEMO = "Demo"


class ExternalSource(StrEnum):
    RAWG = "rawg"
    IGDB = "igdb"
    MANUAL = "manual"


def enum_values(enum_cls: type[Enum]) -> list[str]:
    return [str(member.value) for member in enum_cls]
