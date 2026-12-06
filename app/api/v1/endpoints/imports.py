from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.api.deps import ImportServiceDep
from app.schemas.imports import ImportReport

router = APIRouter(prefix="/imports", tags=["imports"])


@router.post("/excel", response_model=ImportReport)
async def import_excel(
    service: ImportServiceDep,
    file: Annotated[UploadFile, File(description="Archivo Excel (.xlsx)")],
    sheet_name: Annotated[str | None, Form()] = None,
    dry_run: Annotated[bool, Form()] = False,
) -> ImportReport:
    filename = file.filename or ""
    if not filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="El archivo debe tener extensión .xlsx",
        )

    data = await file.read()
    return await service.import_excel(data, sheet_name=sheet_name, dry_run=dry_run)
