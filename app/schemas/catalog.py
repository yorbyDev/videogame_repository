from pydantic import BaseModel, ConfigDict


class CatalogItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    sort_order: int


class CatalogsResponse(BaseModel):
    platforms: list[CatalogItem]
    genres: list[CatalogItem]
    store_formats: list[CatalogItem]
    nuances: list[CatalogItem]
