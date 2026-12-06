class ServiceError(Exception):
    """Base class for domain/service errors."""


class NotFoundError(ServiceError):
    def __init__(self, resource: str, identifier: object) -> None:
        self.resource = resource
        self.identifier = identifier
        super().__init__(f"{resource} {identifier!r} no existe")


class ConflictError(ServiceError):
    pass


class InvalidReferenceError(ServiceError):
    def __init__(self, field: str, value: object) -> None:
        self.field = field
        self.value = value
        super().__init__(f"{field}={value!r} no existe")


class InvalidWorkbookError(ServiceError):
    """El archivo Excel no es válido o no tiene la estructura esperada."""
