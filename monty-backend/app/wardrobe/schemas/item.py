from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.wardrobe.constants import CutoutState, ItemCategory, ItemColor, Season


def _unique_seasons(value: list[Season] | None) -> list[Season] | None:
    return None if value is None else list(dict.fromkeys(value))


class ItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str | None
    category: ItemCategory
    color: ItemColor | None
    seasons: list[Season]
    brand: str | None
    photo_version: str
    cutout: CutoutState = Field(validation_alias="cutout_state")
    created_at: datetime
    updated_at: datetime


class ItemUpdate(BaseModel):
    """Only fields present in the body change; `null` clears optional fields."""

    name: str | None = Field(None, max_length=100)
    category: ItemCategory | None = None
    color: ItemColor | None = None
    seasons: list[Season] | None = Field(None, max_length=4)
    brand: str | None = Field(None, max_length=60)

    _seasons = field_validator("seasons")(_unique_seasons)

    @field_validator("category")
    @classmethod
    def _category_not_null(cls, value: ItemCategory | None) -> ItemCategory:
        if value is None:
            raise ValueError("category cannot be null")
        return value

    @field_validator("name", "brand")
    @classmethod
    def _blank_to_none(cls, value: str | None) -> str | None:
        return (value.strip() or None) if value is not None else None


class CutoutUpdate(BaseModel):
    """`true` queues background removal (again); `false` goes back to the original photo."""

    enabled: bool


class TagSuggestion(BaseModel):
    """What the vision model guessed. Never saved directly — the user confirms via PATCH."""

    name: str | None = None
    category: ItemCategory | None = None
    color: ItemColor | None = None
    seasons: list[Season] = []
