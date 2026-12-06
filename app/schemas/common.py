from pydantic import BaseModel, ConfigDict


class CatalogRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
