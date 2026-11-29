from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.wardrobe.constants import MAX_OUTFIT_ITEMS
from app.wardrobe.schemas.item import ItemResponse


def _unique_ids(value: list[int] | None) -> list[int] | None:
    if value is not None and len(set(value)) != len(value):
        raise ValueError("item_ids must be unique")
    return value


class OutfitCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    item_ids: list[int] = Field(min_length=1, max_length=MAX_OUTFIT_ITEMS)

    _ids = field_validator("item_ids")(_unique_ids)


class OutfitUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    item_ids: list[int] | None = Field(None, min_length=1, max_length=MAX_OUTFIT_ITEMS)

    _ids = field_validator("item_ids")(_unique_ids)


class OutfitResponse(BaseModel):
    id: int
    name: str
    items: list[ItemResponse]
    created_at: datetime
    updated_at: datetime
