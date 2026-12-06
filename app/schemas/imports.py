from pydantic import BaseModel


class ImportIssue(BaseModel):
    row: int | None = None
    field: str | None = None
    message: str


class ImportReport(BaseModel):
    sheet: str
    dry_run: bool
    applied: bool
    rows_read: int
    created: int
    updated: int
    skipped: int
    catalogs_created: int
    errors: list[ImportIssue]
    warnings: list[ImportIssue]
