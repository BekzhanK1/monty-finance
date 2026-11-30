"""Item rules: every query is scoped to the owner; services flush, routers commit."""

from enum import Enum

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.wardrobe.constants import CutoutState, ItemCategory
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


def create_item(db: Session, *, household_id: int, user_id: int, photo_filename: str,
                cutout: bool) -> WardrobeItem:
    """A new item shows its original photo; with `cutout` it also joins the cutout queue."""
    item = WardrobeItem(household_id=household_id, owner_user_id=user_id, photo_filename=photo_filename,
                        original_filename=photo_filename, category=ItemCategory.OTHER.value, seasons=[],
                        cutout_state=(CutoutState.PENDING if cutout else CutoutState.OFF).value)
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


def photo_files(item: WardrobeItem) -> list[str]:
    """Every file the item owns (the cut-out and the original may be the same file)."""
    return list(dict.fromkeys([item.photo_filename, item.original_filename]))


def set_cutout(db: Session, *, household_id: int, user_id: int, item_id: int,
               enabled: bool) -> tuple[WardrobeItem, list[str]]:
    """Queue background removal, or go back to the original. Returns files to delete after commit."""
    item = get_item(db, household_id=household_id, user_id=user_id, item_id=item_id)
    unused: list[str] = []
    if enabled:
        item.cutout_state = CutoutState.PENDING.value
    else:
        if item.photo_filename != item.original_filename:
            unused.append(item.photo_filename)
        item.photo_filename = item.original_filename
        item.cutout_state = CutoutState.OFF.value
    db.flush()
    return item, unused


def swap_photos(db: Session, item: WardrobeItem, *, original: str, photo: str) -> list[str]:
    """Point the item at new files (e.g. rotated); returns the old ones to delete after commit."""
    old = photo_files(item)
    item.original_filename = original
    item.photo_filename = photo
    db.flush()
    return [f for f in old if f not in (original, photo)]


def delete_item(db: Session, *, household_id: int, user_id: int, item_id: int) -> list[str]:
    """Delete the item and its outfit links; return its files to remove after commit."""
    item = get_item(db, household_id=household_id, user_id=user_id, item_id=item_id)
    files = photo_files(item)
    db.query(WardrobeOutfitItem).filter(WardrobeOutfitItem.item_id == item.id).delete()
    db.delete(item)
    db.flush()
    return files
