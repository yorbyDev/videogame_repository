from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.services.errors import (
    ConflictError,
    InvalidReferenceError,
    InvalidWorkbookError,
    NotFoundError,
)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(NotFoundError)
    async def handle_not_found(_request: Request, exc: NotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(ConflictError)
    async def handle_conflict(_request: Request, exc: ConflictError) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(InvalidReferenceError)
    async def handle_invalid_reference(
        _request: Request, exc: InvalidReferenceError
    ) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @app.exception_handler(InvalidWorkbookError)
    async def handle_invalid_workbook(_request: Request, exc: InvalidWorkbookError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(exc)})
