"""Item rules: every query is scoped to the owner; services flush, routers commit."""

from enum import Enum

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.wardrobe.constants import ItemCategory
from app.wardrobe.models import WardrobeItem, WardrobeOutfitItem
from app.wardrobe.schemas import ItemUpdate


class ItemNotFoundError(NotFoundError):
    def __init__(self):
        super().__init__("Вещь не найдена")


def _owned(db: Session, *, household_id: int, user_id: int):
    return db.query(WardrobeItem).filter(
        WardrobeItem.household_id == household_id, WardrobeItem.owner_user_id == user_id)


def list_items(db: Session, *, household_id: int, user_id: int, limit: int) -> list[WardrobeItem]:
    return (_owned(db, household_id=household_id, user_id=user_id)
            .order_by(WardrobeItem.created_at.desc(), WardrobeItem.id.desc())
            .limit(limit).all())


def get_item(db: Session, *, household_id: int, user_id: int, item_id: int) -> WardrobeItem:
    item = _owned(db, household_id=household_id, user_id=user_id).filter(WardrobeItem.id == item_id).first()
    if item is None:
        raise ItemNotFoundError()
    return item


def create_item(db: Session, *, household_id: int, user_id: int, photo_filename: str) -> WardrobeItem:
    item = WardrobeItem(household_id=household_id, owner_user_id=user_id, photo_filename=photo_filename,
                        category=ItemCategory.OTHER.value, seasons=[])
    db.add(item)
    db.flush()
    return item


def update_item(db: Session, *, household_id: int, user_id: int, item_id: int, data: ItemUpdate) -> WardrobeItem:
    item = get_item(db, household_id=household_id, user_id=user_id, item_id=item_id)
    for field in data.model_fields_set:
        value = getattr(data, field)
        if field == "seasons":
            value = [s.value for s in value or []]
        elif isinstance(value, Enum):
            value = value.value
        setattr(item, field, value)
    db.flush()
    return item


def replace_photo(db: Session, *, household_id: int, user_id: int, item_id: int,
                  photo_filename: str) -> tuple[WardrobeItem, str]:
    """Point the item at a new photo; return it with the old filename to remove after commit."""
    item = get_item(db, household_id=household_id, user_id=user_id, item_id=item_id)
    old_filename = item.photo_filename
    item.photo_filename = photo_filename
    db.flush()
    return item, old_filename


def delete_item(db: Session, *, household_id: int, user_id: int, item_id: int) -> str:
    """Delete the item and its outfit links; return the photo filename to remove after commit."""
    item = get_item(db, household_id=household_id, user_id=user_id, item_id=item_id)
    filename = item.photo_filename
    db.query(WardrobeOutfitItem).filter(WardrobeOutfitItem.item_id == item.id).delete()
    db.delete(item)
    db.flush()
    return filename
