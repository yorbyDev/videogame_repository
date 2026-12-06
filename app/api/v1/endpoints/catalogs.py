from fastapi import APIRouter

from app.api.deps import CatalogServiceDep
from app.schemas.catalog import CatalogItem, CatalogsResponse

router = APIRouter(prefix="/catalogs", tags=["catalogs"])


@router.get("", response_model=CatalogsResponse)
async def list_catalogs(service: CatalogServiceDep) -> CatalogsResponse:
    catalogs = await service.get_active()
    return CatalogsResponse(
        platforms=[CatalogItem.model_validate(item) for item in catalogs.platforms],
        genres=[CatalogItem.model_validate(item) for item in catalogs.genres],
        store_formats=[CatalogItem.model_validate(item) for item in catalogs.store_formats],
        nuances=[CatalogItem.model_validate(item) for item in catalogs.nuances],
    )
